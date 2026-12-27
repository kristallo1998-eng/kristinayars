#!/usr/bin/env python3
"""Публикация/отложка постов VK + TG по плану data/social_plan.json.

Секреты берутся ТОЛЬКО из локальных файлов (не печатаются):
  tools/.secrets/vk.env  (VK_ACCESS_TOKEN, VK_GROUP_ID)
  tools/.secrets/tg.env  (TG_BOT_TOKEN, TG_CHANNEL_ID)

Примеры:
  python3 tools/post_social.py --dry-run                 # показать, что будет отправлено
  python3 tools/post_social.py --platform vk --dry-run
  python3 tools/post_social.py --platform tg --publish   # реально отправить в TG сейчас
  python3 tools/post_social.py --platform vk --publish   # реально создать отложенные посты VK

Важно:
- VK: при --publish создаёт ОТЛОЖЕННЫЕ посты (publish_date из плана). Это действие в аккаунте.
- TG: у Bot API нет нативной отложки в канал; при --publish посты отправляются СРАЗУ.
  Для отложки TG запускайте скрипт по cron/таймеру в нужное время (см. --due).
- Без --publish ничего не публикуется (безопасный режим).
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "data" / "social_plan.json"
VK_ENV = ROOT / "tools" / ".secrets" / "vk.env"
TG_ENV = ROOT / "tools" / ".secrets" / "tg.env"
UA = "kristinayars-site/1.0"


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    return env


def load_plan() -> list[dict]:
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    return data.get("posts", [])


def render_text(post: dict, platform: str) -> str:
    link = post["link_vk"] if platform == "vk" else post["link_tg"]
    catalog = "https://www.kristinayars.ru/?utm_source={}&utm_medium=social&utm_campaign={}".format(
        "vk" if platform == "vk" else "telegram",
        "dec_week1" if "week1" in post["id"] else "dec_week2",
    )
    if "catalog" in post["id"] or "{catalog_link}" in post.get("text", ""):
        # explicit catalog links for specific posts
        pass
    # per-post catalog links used in plan
    catalog_sizes = "https://www.kristinayars.ru/?utm_source={}&utm_medium=social&utm_campaign={}#catalog".format(
        "vk" if platform == "vk" else "telegram",
        "dec_week1" if "week1" in post["id"] else "dec_week2",
    )
    catalog_hoodies = "https://www.kristinayars.ru/category/hoodies?utm_source={}&utm_medium=social&utm_campaign={}".format(
        "vk" if platform == "vk" else "telegram",
        "dec_week1" if "week1" in post["id"] else "dec_week2",
    )
    text = post["text"].format(link=link, catalog_link=catalog_sizes)
    # post w2-2 uses hoodies catalog link textually after colon in template; keep as-is
    if post["id"] == "w2-2":
        text = post["text"].format(link=link, catalog_link=catalog_hoodies)
    return text


def parse_dt(value: str) -> datetime:
    # ISO with tz, e.g. 2026-12-22T11:00:00+03:00
    return datetime.fromisoformat(value)


def due_posts(posts: list[dict], window_min: int) -> list[dict]:
    now = datetime.now().astimezone()
    out = []
    for p in posts:
        dt = parse_dt(p["date"]).astimezone()
        delta = (dt - now).total_seconds() / 60.0
        # due if scheduled time is within [ -window_min, +window_min ] around now
        if -window_min <= delta <= window_min:
            out.append(p)
    return out


# ---------------- VK ----------------


def vk_call(token: str, method: str, params: dict) -> dict:
    data = dict(params)
    data["access_token"] = token
    data["v"] = "5.199"
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        "https://api.vk.com/method/" + method,
        data=body,
        headers={"User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.loads(r.read().decode("utf-8"))
    if "error" in res:
        err = res["error"]
        raise RuntimeError(
            f"VK {method} error {err.get('error_code')}: {err.get('error_msg')}"
        )
    return res.get("response")


def vk_upload_wall_photo(token: str, group_id: int, image_path: Path) -> str:
    upload = vk_call(token, "photos.getWallUploadServer", {"group_id": group_id})
    upload_url = upload["upload_url"]
    # multipart upload
    boundary = "----kristinayarsboundary"
    mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
    img = image_path.read_bytes()
    parts = []
    parts.append(f"--{boundary}\r\n".encode())
    parts.append(
        f'Content-Disposition: form-data; name="photo"; filename="{image_path.name}"\r\n'.encode()
    )
    parts.append(f"Content-Type: {mime}\r\n\r\n".encode())
    parts.append(img)
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    payload = b"".join(parts)
    req = urllib.request.Request(
        upload_url,
        data=payload,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": UA,
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        uploaded = json.loads(r.read().decode("utf-8"))
    if "photo" not in uploaded or uploaded.get("photo") in ("", "[]"):
        raise RuntimeError(f"VK upload failed: {uploaded}")
    saved = vk_call(
        token,
        "photos.saveWallPhoto",
        {
            "group_id": group_id,
            "photo": uploaded["photo"],
            "server": uploaded["server"],
            "hash": uploaded["hash"],
        },
    )
    # saved is list
    item = saved[0] if isinstance(saved, list) else saved
    return f"photo{item['owner_id']}_{item['id']}"


def vk_publish(post: dict, token: str, group_id: int, dry_run: bool) -> None:
    text = render_text(post, "vk")
    dt = parse_dt(post["date"])
    image = ROOT / post["image"]
    print(f"[VK] {post['id']} | {dt.isoformat()} | {post['title']}")
    print(f"     image: {image}")
    print(f"     text: {text[:120].replace(chr(10), ' ')}...")
    if dry_run:
        print("     DRY-RUN: не публикуется")
        return
    attach = None
    try:
        attach = vk_upload_wall_photo(token, group_id, image)
    except Exception as e:
        # Токен сообщества часто не даёт photos.getWallUploadServer (VK error 27).
        print(f"     WARN: фото не загружено ({e}). Публикую без фото-вложения.")
    params = {
        "owner_id": -int(group_id),
        "from_group": 1,
        "message": text,
        "publish_date": int(dt.timestamp()),
    }
    if attach:
        params["attachments"] = attach
    resp = vk_call(token, "wall.post", params)
    print(f"     OK: post_id={resp.get('post_id')}")


# ---------------- TG ----------------


def tg_call(token: str, method: str, params: dict) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    body = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        try:
            res = json.loads(raw)
        except Exception:
            raise RuntimeError(f"TG {method} HTTP {e.code}: {raw[:200]}")
    if not res.get("ok"):
        raise RuntimeError(f"TG {method} error: {res}")
    return res.get("result")


def tg_send_photo(token: str, chat_id: str, image_path: Path, caption: str) -> dict:
    boundary = "----kristinayarstg"
    mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
    img = image_path.read_bytes()

    def field(name: str, value: str) -> list[bytes]:
        return [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            str(value).encode("utf-8"),
            b"\r\n",
        ]

    parts: list[bytes] = []
    parts += field("chat_id", chat_id)
    parts += field("caption", caption)
    parts.append(f"--{boundary}\r\n".encode())
    parts.append(
        f'Content-Disposition: form-data; name="photo"; filename="{image_path.name}"\r\n'.encode()
    )
    parts.append(f"Content-Type: {mime}\r\n\r\n".encode())
    parts.append(img)
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    payload = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=payload,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": UA,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        raise RuntimeError(f"TG sendPhoto HTTP {e.code}: {raw[:300]}")
    if not res.get("ok"):
        raise RuntimeError(f"TG sendPhoto error: {res}")
    return res.get("result")


def tg_publish(post: dict, token: str, chat_id: str, dry_run: bool) -> None:
    text = render_text(post, "tg")
    dt = parse_dt(post["date"])
    image = ROOT / post["image"]
    print(f"[TG] {post['id']} | {dt.isoformat()} | {post['title']}")
    print(f"     image: {image}")
    print(f"     text: {text[:120].replace(chr(10), ' ')}...")
    if dry_run:
        print("     DRY-RUN: не публикуется")
        return
    res = tg_send_photo(token, chat_id, image, text)
    msg_id = res.get("message_id") if isinstance(res, dict) else None
    print(f"     OK: message_id={msg_id}")


STATE = ROOT / "data" / ".social_posted.json"


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_posted(state: dict, platform: str, post_id: str) -> bool:
    return bool(((state.get(platform) or {}).get(post_id)))


def mark_posted(state: dict, platform: str, post_id: str, info: dict) -> None:
    state.setdefault(platform, {})[post_id] = {"at": datetime.now().astimezone().isoformat(), **info}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", choices=["vk", "tg", "all"], default="all")
    ap.add_argument("--publish", action="store_true", help="реально публиковать (без этого — dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="только показать (по умолчанию так и есть)")
    ap.add_argument("--post", action="append", help="id поста из плана (можно несколько), напр. w1-1")
    ap.add_argument(
        "--due",
        type=int,
        default=0,
        metavar="MIN",
        help="для TG: публиковать только посты, чьё время в окне +-MIN минут от сейчас (для cron)",
    )
    ap.add_argument("--force", action="store_true", help="игнорировать отметку о уже опубликованном посте")
    args = ap.parse_args()

    dry_run = not args.publish or args.dry_run
    posts = load_plan()
    if args.post:
        wanted = set(args.post)
        posts = [p for p in posts if p["id"] in wanted]
        missing = wanted - {p["id"] for p in posts}
        if missing:
            print("Не найдены post id:", ", ".join(sorted(missing)), file=sys.stderr)
            return 2

    if args.platform in ("tg", "all") and args.publish and not args.dry_run and args.due > 0:
        posts_tg_due = {p["id"] for p in due_posts(posts, args.due)}
    else:
        posts_tg_due = None

    state = load_state()
    vk_env = load_env(VK_ENV)
    tg_env = load_env(TG_ENV)

    if args.platform in ("vk", "all"):
        token = vk_env.get("VK_ACCESS_TOKEN", "")
        group = vk_env.get("VK_GROUP_ID", "").lstrip("-")
        if not token or not group:
            print("VK: пропуск (нет VK_ACCESS_TOKEN/VK_GROUP_ID в tools/.secrets/vk.env)", file=sys.stderr)
        else:
            for p in posts:
                if not args.force and is_posted(state, "vk", p["id"]):
                    print(f"[VK] {p['id']} пропуск: уже опубликован (state)")
                    continue
                before = is_posted(state, "vk", p["id"])
                vk_publish(p, token, int(group), dry_run=dry_run)
                if not dry_run and not before:
                    mark_posted(state, "vk", p["id"], {"scheduled": p["date"]})
                    save_state(state)

    if args.platform in ("tg", "all"):
        token = tg_env.get("TG_BOT_TOKEN", "")
        chat = tg_env.get("TG_CHANNEL_ID", "")
        if not token or not chat:
            print("TG: пропуск (нет TG_BOT_TOKEN/TG_CHANNEL_ID в tools/.secrets/tg.env)", file=sys.stderr)
        else:
            for p in posts:
                if not args.force and is_posted(state, "tg", p["id"]):
                    print(f"[TG] {p['id']} пропуск: уже опубликован (state)")
                    continue
                if posts_tg_due is not None and p["id"] not in posts_tg_due:
                    continue
                tg_publish(p, token, chat, dry_run=dry_run)
                if not dry_run:
                    mark_posted(state, "tg", p["id"], {"scheduled": p["date"]})
                    save_state(state)

    if dry_run:
        print("\nРежим dry-run: ничего не опубликовано. Для реальной публикации добавьте --publish (после подтверждения).")
    else:
        print("\nГотово.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
