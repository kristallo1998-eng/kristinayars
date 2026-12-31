#!/usr/bin/env python3
"""Надёжная выкладка site/ на Cloudflare Pages через Direct Upload API.

Обходит проблему wrangler 3: /pages/assets/check-missing зависает на большом
списке хэшей (~2000 файлов), а /pages/assets/upload падает по headers timeout.
Здесь запросы разбиваются на небольшие пачки, прокси игнорируются, а
глобальный API-ключ (cfk_...) авторизуется через X-Auth-Key + X-Auth-Email.

    python3 tools/deploy_cf_api.py [--out site] [--project kristinayars]
"""

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.cloudflare.com/client/v4"
DEFAULT_EMAIL = "Kristallo1998@gmail.com"
CHUNK_HASHES = 100
CHUNK_UPLOAD_FILES = 1  # по одному файлу: большие POST-тела к CF сейчас режутся до ~3 КБ/с
CHUNK_UPLOAD_BYTES = 1_500_000


def make_session():
    s = requests.Session()
    s.trust_env = False  # не ходим через локальный прокси
    return s


def cf_key():
    key = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not key:
        p = ROOT / "tools" / ".cf-token"
        key = p.read_text(encoding="utf-8").strip() if p.exists() else ""
    if not key:
        sys.exit("Нет ключа Cloudflare (tools/.cf-token или CLOUDFLARE_API_TOKEN).")
    return key


def auth_headers(key):
    if key.startswith("cfk_"):
        return {
            "X-Auth-Key": key,
            "X-Auth-Email": os.environ.get("CLOUDFLARE_EMAIL", DEFAULT_EMAIL),
        }
    return {"Authorization": "Bearer " + key}


def api(session, path, *, data=None, method="GET", headers=None, timeout=15):
    # Cloudflare иногда «зависает» на переиспользованном keep-alive соединении —
    # закрываем соединение после каждого запроса и быстро повторяем при таймауте.
    h = {"Connection": "close", **(headers or {})}
    if data is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/json"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    last = None
    for attempt in range(8):
        try:
            r = session.request(method, API + path, data=body, headers=h, timeout=timeout)
            if r.status_code >= 500:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            d = r.json()
            if not d.get("success"):
                raise RuntimeError(f"Cloudflare: {d.get('errors')}")
            return d["result"]
        except Exception as e:
            last = e
            if attempt < 7:
                time.sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"Запрос {path} не удался: {last}")


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def cf_hashes(directory: Path):
    """Хэши в формате wrangler 3 (blake3(base64 + ext)), чтобы совпадать с кешем CF."""
    helper = ROOT / "tools" / "cf_hash.mjs"
    if not helper.exists():
        return {}
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("proxy")}
    try:
        r = subprocess.run(
            ["node", str(helper), str(directory)],
            env=env, capture_output=True, text=True, timeout=180,
        )
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
    except Exception as e:
        print(f"  предупреждение cf_hash.mjs: {e}", file=sys.stderr)
    return {}


def file_map(directory: Path):
    hashes = cf_hashes(directory)
    out = {}
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(directory).as_posix()
        raw = path.read_bytes()
        out[rel] = {
            "rel": rel,
            "hash": hashes.get(rel) or hashlib.sha256(raw).hexdigest(),
            "size": len(raw),
            "data": raw,
            "contentType": mimetypes.guess_type(rel)[0] or "application/octet-stream",
        }
    return out


def get_jwt(session, account_id, project, headers):
    return api(
        session,
        f"/accounts/{account_id}/pages/projects/{project}/upload-token",
        headers=headers,
    )["jwt"]


def check_missing(session, files, jwt):
    hashes = list(dict.fromkeys(f["hash"] for f in files.values()))
    missing = set()
    batches = list(chunks(hashes, CHUNK_HASHES))
    for i, batch in enumerate(batches, 1):
        res = api(
            session,
            "/pages/assets/check-missing",
            method="POST",
            data={"hashes": batch},
            headers={"Authorization": "Bearer " + jwt},
        )
        missing.update(res)
        print(f"  проверка хэшей {i}/{len(batches)}", flush=True)
    return missing


def upload_assets(session, files, missing, jwt):
    todo = [f for f in files.values() if f["hash"] in missing]
    todo.sort(key=lambda f: f["size"], reverse=True)
    sent = 0
    i = 0
    while i < len(todo):
        batch, size = [], 0
        while i < len(todo) and len(batch) < CHUNK_UPLOAD_FILES:
            f = todo[i]
            if batch and size + f["size"] > CHUNK_UPLOAD_BYTES:
                break
            batch.append(f)
            size += f["size"]
            i += 1
        payload = [
            {
                "key": f["hash"],
                "value": base64.b64encode(f["data"]).decode("ascii"),
                "metadata": {"contentType": f["contentType"]},
                "base64": True,
            }
            for f in batch
        ]
        for attempt in range(5):
            try:
                api(
                    session,
                    "/pages/assets/upload",
                    method="POST",
                    data=payload,
                    headers={"Authorization": "Bearer " + jwt},
                    timeout=(600, 600),
                )
                break
            except Exception as e:
                if attempt == 4:
                    raise RuntimeError(f"Не удалось загрузить {batch[0]['rel']}: {e}")
                time.sleep(2 ** attempt)
        sent += len(batch)
        print(f"  загружено {sent}/{len(todo)}: {batch[0]['rel']}", flush=True)
    if todo:
        hashes = list(dict.fromkeys(f["hash"] for f in todo))
        for batch in chunks(hashes, CHUNK_HASHES):
            try:
                api(
                    session,
                    "/pages/assets/upsert-hashes",
                    method="POST",
                    data={"hashes": batch},
                    headers={"Authorization": "Bearer " + jwt},
                    timeout=60,
                )
            except Exception as e:
                print(f"  предупреждение upsert-hashes: {e}", file=sys.stderr)


def build_functions(directory: Path):
    wrangler = Path.home() / ".cache/cf-deploy/node_modules/.bin/wrangler"
    if not (directory / "functions").exists():
        return None
    if not wrangler.exists():
        sys.exit("Нет wrangler для сборки functions/: " + str(wrangler))
    tmp = Path(tempfile.mkdtemp(prefix="cf-fn-"))
    worker, routes = tmp / "_worker.bundle", tmp / "_routes.json"
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("proxy")}
    r = subprocess.run(
        [
            str(wrangler), "pages", "functions", "build", "functions",
            "--outfile", str(worker),
            "--output-routes-path", str(routes),
            "--project-directory", str(directory),
        ],
        cwd=directory, env=env, capture_output=True, text=True,
    )
    if r.returncode or not worker.exists():
        sys.exit("Ошибка сборки functions/: " + (r.stderr or r.stdout)[-1000:])
    return worker, routes


def multipart(fields, files):
    import uuid
    boundary = "----kycf" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )
    for name, (filename, data, ctype) in files.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
            + data + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="site")
    ap.add_argument("--project", default=os.environ.get("CF_PROJECT", "kristinayars"))
    args = ap.parse_args()

    directory = ROOT / args.out
    if not directory.is_dir():
        sys.exit(f"Нет каталога сборки: {directory}")

    session = make_session()
    key = cf_key()
    headers = auth_headers(key)
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID") or api(session, "/accounts", headers=headers)[0]["id"]
    project = args.project

    print(f"→ Аккаунт: {account_id}, проект: {project}", flush=True)
    api(session, f"/accounts/{account_id}/pages/projects/{project}", headers=headers)

    files = file_map(directory)
    print(f"→ Файлов в сборке: {len(files)}", flush=True)
    jwt = get_jwt(session, account_id, project, headers)
    missing = check_missing(session, files, jwt)
    print(f"→ Требуется загрузить: {len(missing)} новых/изменённых", flush=True)
    upload_assets(session, files, missing, jwt)

    fields = {
        "manifest": json.dumps({"/" + rel: f["hash"] for rel, f in files.items()}),
        "branch": "main",
        "commit_dirty": "true",
    }
    upfiles = {}
    for name in ("_headers", "_redirects"):
        p = directory / name
        if p.exists():
            upfiles[name] = (name, p.read_bytes(), "text/plain")
    fn = build_functions(directory)
    if fn:
        worker, routes = fn
        upfiles["_worker.bundle"] = ("_worker.bundle", worker.read_bytes(), "application/javascript")
        if routes.exists():
            upfiles["_routes.json"] = ("_routes.json", routes.read_bytes(), "application/json")

    body, ctype = multipart(fields, upfiles)
    print("→ Создание деплоя", flush=True)
    dep = api(
        session,
        f"/accounts/{account_id}/pages/projects/{project}/deployments",
        method="POST",
        data=body,
        headers={**headers, "Content-Type": ctype},
        timeout=60,
    )
    dep_id = dep["id"]
    for _ in range(60):
        info = api(
            session,
            f"/accounts/{account_id}/pages/projects/{project}/deployments/{dep_id}",
            headers=headers,
        )
        stage = (info.get("deployment_stages") or {})
        latest = None
        for k in ("queued", "manifest_uploaded", "asset_uploaded", "deploying"):
            if k in stage:
                latest = stage[k]
        cur = (latest or {}).get("name", "?")
        status = (latest or {}).get("status", "?")
        if status == "success" or cur == "deploy" and status == "success":
            print(f"✓ Деплой готов: https://{project}.pages.dev ({dep_id})", flush=True)
            return
        if status == "failure":
            sys.exit(f"Деплой провалился: {info.get('failure_reason') or latest}")
        time.sleep(3)
    print(f"⚠ Деплой отправлен ({dep_id}), статус проверьте в панели Cloudflare", flush=True)


if __name__ == "__main__":
    main()
