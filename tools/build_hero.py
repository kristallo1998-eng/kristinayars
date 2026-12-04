#!/usr/bin/env python3
"""Адаптивные варианты обложки hero: AVIF + WebP.

    python3 tools/build_hero.py            # создать недостающие варианты
    python3 tools/build_hero.py --force    # пересоздать все варианты

Оригиналы cover.jpg / cover-mobile.jpg не изменяются. Для каждой ширины
создаются AVIF (лучшее сжатие) и WebP (запасной современный формат).
Браузер сам выбирает вариант под ширину экрана и плотность пикселей,
поэтому на Retina загружается достаточное разрешение без «мыла».
"""

import argparse
from pathlib import Path

from PIL import Image

try:  # AVIF не обязателен: без плагина останутся только WebP-варианты
    import pillow_avif  # noqa: F401
except ImportError:  # pragma: no cover
    pillow_avif = None

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"

# (исходник, префикс, ширины)
JOBS = (
    ("cover-mobile.jpg", "cover-mobile", (480, 600, 720, 800, 1080, 1440)),
    ("cover.jpg", "cover", (1280, 1440, 1920, 2560, 3840)),
)

AVIF_QUALITY = 70
WEBP_QUALITY = 90


def make(src: Path, prefix: str, width: int, force: bool) -> int:
    out_base = IMG / f"{prefix}-{width}"
    avif = out_base.with_suffix(".avif")
    webp = out_base.with_suffix(".webp")
    need_avif = pillow_avif is not None and (force or not avif.exists())
    need_webp = force or not webp.exists()
    if not need_avif and not need_webp:
        return 0
    with Image.open(src) as im:
        if im.mode != "RGB":
            im = im.convert("RGB")
        sw, sh = im.size
        if width > sw:
            return 0
        h = round(sh * width / sw)
        resized = im.resize((width, h), Image.LANCZOS)
        made = 0
        if need_avif:
            resized.save(avif, "AVIF", quality=AVIF_QUALITY, speed=6)
            made += 1
        if need_webp:
            resized.save(webp, "WEBP", quality=WEBP_QUALITY, method=6)
            made += 1
        return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    total = 0
    for name, prefix, widths in JOBS:
        src = IMG / name
        if not src.exists():
            print(f"нет исходника: {name}")
            continue
        for width in widths:
            total += make(src, prefix, width, args.force)
    print(f"Вариантов обложки создано: {total}")
    if pillow_avif is None:
        print("AVIF-плагин не найден — созданы только WebP-варианты")


if __name__ == "__main__":
    main()
