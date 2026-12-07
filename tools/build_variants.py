#!/usr/bin/env python3
"""Адаптивные варианты фото товаров для srcset.

    python3 tools/build_variants.py

Для каждого фото создаёт WebP-копии по ширине:

    images/<id>_<n>_640.webp    — телефоны, обычная плотность
    images/<id>_<n>_960.webp    — телефоны Retina, планшеты
    images/<id>_<n>_1280.webp   — ноутбуки Retina

Оригинал 2000 px остаётся самым крупным вариантом в srcset: на больших
Retina-экранах браузер берёт его, поэтому качество не меняется — меньший
файл скачивается только тогда, когда он физически нужен экрану.
Скрипт создаёт только недостающие файлы и не трогает оригиналы.
"""

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "vk-items.json"

WIDTHS = (640, 960, 1280)
WEBP_QUALITY = 80


def main():
    items = json.loads(DATA.read_text(encoding="utf-8"))
    photos = sorted(
        {p.split("?")[0] for item in items for p in (item.get("photos") or [])}
    )
    made = 0
    for rel in photos:
        src = ROOT / rel
        if not src.exists() or src.suffix.lower() != ".jpg":
            continue
        with Image.open(src) as im:
            sw, sh = im.size
            if im.mode != "RGB":
                im = im.convert("RGB")
            for w in WIDTHS:
                if w >= sw:
                    continue
                out = src.with_name(f"{src.stem}_{w}.webp")
                if out.exists():
                    continue
                h = round(sh * w / sw)
                im.resize((w, h), Image.LANCZOS).save(
                    out, "WEBP", quality=WEBP_QUALITY, method=6
                )
                made += 1
            # Полноразмерный WebP: srcset ссылается на <id>_<n>.webp как на
            # самый крупный кандидат. Если файла нет (например, JPEG заменили),
            # создаём его, чтобы браузер не получал 404.
            full = src.with_suffix(".webp")
            if not full.exists():
                im.save(full, "WEBP", quality=WEBP_QUALITY, method=6)
                made += 1
    print(f"Вариантов создано: {made} (всего фото: {len(photos)})")


if __name__ == "__main__":
    main()
