#!/usr/bin/env python3
"""Импорт товаров из HAR-архива VK (запись DevTools → Network → Save all as HAR).

    python3 tools/import_har.py "путь/к/файлу.har"

Результат:
    images/<id>_1.jpg …   — фото товаров (первое — главное)
    data/vk-items.json    — товары: название, цена, описание, категория, фото
"""

import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
}


def cat_path(c):
    parts = []
    while c:
        parts.append(c.get("name", ""))
        c = c.get("parent")
    return " / ".join(reversed(parts))


def best_photo(item):
    """Возвращает список URL — по одному лучшему размеру из каждой группы фото."""
    out = []
    for group in item.get("thumbs") or []:
        if not group:
            continue
        best = max(group, key=lambda s: (s.get("width") or 0) * (s.get("height") or 0))
        if best.get("url"):
            out.append(best["url"])
    if not out and item.get("thumb_photo"):
        out = [item["thumb_photo"]]
    return out


def parse_har(path: Path):
    items = {}
    har = json.loads(path.read_text(encoding="utf-8"))
    for e in har["log"]["entries"]:
        if "market.get" not in e["request"]["url"]:
            continue
        raw = e["response"]["content"].get("text") or ""
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for it in data.get("response", data).get("items", []):
            items[it["id"]] = it
    return items


def download(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 1000:
        return True
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            dest.write_bytes(r.read())
        return True
    except Exception as exc:
        print(f"  ! {dest.name}: {exc}")
        return False


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not src:
        cands = sorted(Path.home().glob("Загрузки/vk.ru_Archive*.har"))
        if not cands:
            sys.exit("Укажи путь к .har файлу")
        src = cands[-1]
    print(f"Читаю {src}")

    raw = parse_har(src)
    print(f"Товаров в HAR: {len(raw)}")

    (ROOT / "images").mkdir(exist_ok=True)
    (ROOT / "data").mkdir(exist_ok=True)

    jobs, products = [], []
    for pid, it in raw.items():
        price = it.get("price") or {}
        amount = price.get("amount")
        try:
            amount = int(amount)
        except (TypeError, ValueError):
            amount = 0
        photos = best_photo(it)
        files = []
        for n, url in enumerate(photos, 1):
            rel = f"images/{pid}_{n}.jpg"
            jobs.append((url, ROOT / rel))
            files.append(rel)
        products.append(
            {
                "id": pid,
                "title": it.get("title", ""),
                "price": amount // 100,
                "price_text": price.get("text", ""),
                "description": (it.get("description") or "").strip(),
                "category_path": cat_path(it.get("category") or {}),
                "market_url": it.get("market_url", ""),
                "photos": files,
            }
        )

    print(f"Скачиваю {len(jobs)} фото …")
    ok = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for res in pool.map(lambda j: download(*j), jobs):
            ok += bool(res)
    print(f"Скачано: {ok}/{len(jobs)}")

    dest = ROOT / "data" / "vk-items.json"
    dest.write_text(
        json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Данные: {dest}")


if __name__ == "__main__":
    main()
