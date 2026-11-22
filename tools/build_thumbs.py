#!/usr/bin/env python3
"""Уменьшенные копии фото для плиток каталога.

    python3 tools/build_thumbs.py

На выходе:
    images/<id>_<n>_t.jpg   — JPEG 400 px по ширине (fallback)
    images/<id>_<n>_t.webp  — WebP 400 px по ширине

Плитка каталога показывает фото ~225x270 px, поэтомуfullsize 2000x2400
в плитке — лишние 2,3 МБ на странице. Скрипт создаёт только недостающие
файлы и не трогает оригиналы.
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
WIDTH = 400
JPEG_QUALITY = 78
WEBP_QUALITY = 76


def main():
    made = 0
    for src in sorted(IMG.glob("[0-9]*_*.jpg")):
        if src.stem.endswith("_t"):
            continue
        jpg = src.with_name(src.stem + "_t.jpg")
        webp = src.with_name(src.stem + "_t.webp")
        if jpg.exists() and webp.exists():
            continue
        with Image.open(src) as im:
            if im.mode != "RGB":
                im = im.convert("RGB")
            h = round(im.height * WIDTH / im.width)
            im = im.resize((WIDTH, h), Image.LANCZOS)
            im.save(jpg, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
            im.save(webp, "WEBP", quality=WEBP_QUALITY, method=6)
        made += 1
    print(f"Миниатюр создано: {made}")


if __name__ == "__main__":
    main()
