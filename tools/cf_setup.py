#!/usr/bin/env python3
"""Полная настройка Cloudflare для KRISTINAYARS — одной командой.

    python3 tools/cf_setup.py

Делает:
  1. DNS: удаляет A/AAAA-записи kristinayars.ru и www.kristinayars.ru,
     создаёт CNAME www → kristinayars.pages.dev и CNAME @ → www.kristinayars.ru;
  2. правило редиректа: kristinayars.ru → https://www.kristinayars.ru (301);
  3. проверяет, что сайт отвечает по обоим адресам.

Нужны права токена: Zone → DNS → Edit и Zone → Transform Rules → Edit.
"""

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".cf-token"
API = "https://api.cloudflare.com/client/v4"
PAGES = "kristinayars.pages.dev"
MAIN = "www.kristinayars.ru"
APEX = "kristinayars.ru"


def token():
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    import os

    return os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()


def api(path, method="GET", body=None):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {
            "success": False,
            "errors": [{"message": e.read().decode("utf-8", "replace")[:160]}],
        }
    except Exception as exc:
        return {"success": False, "errors": [{"message": str(exc)}]}


def step_dns(zid):
    recs = api(f"/zones/{zid}/dns_records")
    if not recs.get("success"):
        print("  ❌ нет доступа к DNS:", recs["errors"][0]["message"][:90])
        print("     нужно право: Zone → DNS → Edit")
        return False
    want = {MAIN: PAGES, APEX: MAIN}
    for r in recs["result"]:
        if r["name"] in want and r["type"] in ("A", "AAAA"):
            api(f"/zones/{zid}/dns_records/{r['id']}", method="DELETE")
            print(f"  удалено {r['type']} {r['name']} → {r['content'][:30]}")
    for r in recs["result"]:
        if r["name"] in want and r["type"] == "CNAME":
            if r["content"] == want[r["name"]] and r.get("proxied"):
                print(f"  CNAME {r['name']} → {r['content']} — уже верно")
                continue
            api(f"/zones/{zid}/dns_records/{r['id']}", method="DELETE")
            print(f"  удалён неверный CNAME {r['name']} → {r['content'][:30]}")
    for host, target in ((MAIN, PAGES), (APEX, MAIN)):
        if any(r["name"] == host and r["type"] == "CNAME"
               and r["content"] == target and r.get("proxied")
               for r in recs["result"]):
            continue
        c = api(f"/zones/{zid}/dns_records", method="POST", body={
            "type": "CNAME", "name": host, "content": target,
            "ttl": 1, "proxied": True})
        print(f"  CNAME {host} → {target}: "
              f"{'ок' if c.get('success') else c.get('errors')}")
    return True
    return True


def step_redirect(zid):
    rules = api(f"/zones/{zid}/rulesets")
    if not rules.get("success"):
        print("  ❌ нет доступа к правилам:", rules["errors"][0]["message"][:90])
        print("     нужно право: Zone → Transform Rules → Edit")
        return False
    for rs in rules["result"]:
        if rs.get("phase") == "http_request_dynamic_redirect":
            print("  правило уже есть:", rs.get("name"), f"({rs.get('id')})")
            return True
    body = {
        "name": f"{APEX} → {MAIN} (301)",
        "kind": "zone",
        "phase": "http_request_dynamic_redirect",
        "rules": [{
            "action": "redirect",
            "action_parameters": {
                "from_value": {
                    "target_url": {
                        "expression": f'concat("https://{MAIN}", http.request.uri.path)'
                    },
                    "preserve_query_string": True,
                    "status_code": 301,
                }
            },
            "expression": f'(http.host eq "{APEX}")',
            "description": "Основной адрес — с www",
        }],
    }
    r = api(f"/zones/{zid}/rulesets", method="POST", body=body)
    if r.get("success"):
        print(f"  правило создано: {APEX} → {MAIN} (301)")
        return True
    print("  ❌ ошибка:", r.get("errors"))
    return False


def step_check():
    print("\nПроверка ответа сайта:")
    ok = True
    for host in (MAIN, APEX):
        ip = subprocess.run(
            ["dig", "@1.1.1.1", "+short", host, "A"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.split()
        ip = [x for x in ip if x.count(".") == 3]
        if not ip:
            print(f"  {host}: не найден IP")
            ok = False
            continue
        code = "000"
        for addr in ip[:2]:
            out = subprocess.run(
                [
                    "curl",
                    "-s",
                    "-o",
                    "/dev/null",
                    "-w",
                    "%{http_code}",
                    "--resolve",
                    f"{host}:443:{addr}",
                    "--max-time",
                    "20",
                    f"https://{host}/",
                ],
                capture_output=True,
                text=True,
                timeout=40,
            ).stdout.strip()
            if out and out != "000":
                code = out
                break
        print(f"  {host:22s} → {code}")
        ok = ok and code in ("200", "301")
    return ok


def main():
    if not token():
        sys.exit("Нет токена (tools/.cf-token)")
    z = api(f"/zones?name={APEX}")
    zones = z.get("result") or []
    if not zones:
        sys.exit(f"Зона не найдена: {z.get('errors')}")
    zid = zones[0]["id"]
    print(f"Зона: {APEX} ({zid})")

    print("\n1. DNS")
    step_dns(zid)
    print("\n2. Редирект")
    step_redirect(zid)
    time.sleep(5)
    step_check()


if __name__ == "__main__":
    main()
