#!/usr/bin/env python3
"""Выгрузка товаров из VK-маркета сообщества.

Запуск:
    VK_TOKEN=токен python3 tools/fetch_vk_market.py
или положить токен в файл tools/.vk_token (одна строка) и:
    python3 tools/fetch_vk_market.py

Результат:
    images/vk_<id>.jpg      — фото товаров
    data/vk-products.json   — сырые данные (название, цена, описание, категория)
"""

import json
import os
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER_ID = os.environ.get("VK_OWNER", "-174985872")
API = "https://api.vk.com/method"
V = "5.199"
CTX = ssl.create_default_context()


def token() -> str:
    t = os.environ.get("VK_TOKEN", "").strip()
    if not t:
        f = Path(__file__).resolve().parent / ".vk_token"
        if f.exists():
            t = f.read_text(encoding="utf-8").strip()
    if not t:
        sys.exit("Нет токена: задай VK_TOKEN или создай tools/.vk_token")
    return t


def api(method: str, **params) -> dict:
    params.update({"access_token": token(), "v": V})
    url = f"{API}/{method}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, context=CTX, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8"))
    if "error" in data:
        e = data["error"]
        sys.exit(f"Ошибка VK {e.get('error_code')}: {e.get('error_msg')}")
    return data["response"]


def all_products() -> list:
    items, offset = [], 0
    while True:
        # market.get — список товаров сообщества (market.getProducts удалён в API 5.199)
        part = api("market.get", owner_id=OWNER_ID, count=100, offset=offset)
        got = part.get("items", [])
        items += got
        if len(got) < 100:
            break
        offset += 100
    return items


def full_items(ids: list) -> list:
    out = []
    for i in range(0, len(ids), 100):
        chunk = ids[i : i + 100]
        res = api("market.getById", owner_id=OWNER_ID, ids=",".join(map(str, chunk)))
        out += res.get("items", [])
    return out


def photo_url(item: dict):
    photos = item.get("photo") or []
    if not photos:
        return None
    sizes = photos[0].get("sizes", [])
    if not sizes:
        return None
    best = max(sizes, key=lambda s: s.get("width", 0) * s.get("height", 0))
    return best.get("url")


def download(url: str, dest: Path):
    if dest.exists():
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, context=CTX, timeout=90) as r:
            dest.write_bytes(r.read())
        return True
    except Exception as e:
        print(f"  ! не скачалось: {e}")
        return False


def main():
    print(f"Запрашиваю товары сообщества {OWNER_ID} …")
    listing = all_products()
    print(f"В маркете найдено: {len(listing)}")
    if not listing:
        sys.exit(
            "Товары не вернулись — проверь, что маркет привязан к сообществу и токен рабочий."
        )

    items = full_items([i["id"] for i in listing])
    print(f"Полных карточек получено: {len(items)}")

    (ROOT / "images").mkdir(exist_ok=True)
    (ROOT / "data").mkdir(exist_ok=True)

    out, photos = [], 0
    for it in items:
        uid = it["id"]
        price = it.get("price")
        if isinstance(price, str):
            digits = "".join(ch for ch in price if ch.isdigit())
            price = int(digits) if digits else 0
        url = photo_url(it)
        local = None
        if url:
            dest = ROOT / "images" / f"vk_{uid}.jpg"
            if download(url, dest):
                local = f"images/vk_{uid}.jpg"
                photos += 1
        out.append(
            {
                "vk_id": uid,
                "title": it.get("title", ""),
                "price": price,
                "price_str": it.get("price_str"),
                "description": (it.get("description") or "").strip(),
                "category_id": it.get("category_id"),
                "photo": local,
                "photo_url": url,
            }
        )

    dest = ROOT / "data" / "vk-products.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Фото скачано: {photos}/{len(out)}")
    print(f"Данные: {dest}")
    for p in out[:5]:
        print(
            f"  • {p['vk_id']}: {p['title']} — {p['price']} ₽ ({p['photo'] or 'без фото'})"
        )


if __name__ == "__main__":
    main()
