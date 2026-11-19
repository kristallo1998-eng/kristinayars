#!/usr/bin/env python3
"""Оптимизация картинок: WebP + пережатие JPEG.

    python3 tools/build_images.py            # все фото
    python3 tools/build_images.py --force    # пересжать заново

Результат:
    images/<id>_1.jpg   — пережатый JPEG (fallback, progressive)
    images/<id>_1.webp  — WebP (современные браузеры)
"""

import argparse
import os
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
JPEG_QUALITY = 82
WEBP_QUALITY = 80


def convert(path: Path, force=False):
    webp = path.with_suffix(".webp")
    if not force and webp.exists() and webp.stat().st_mtime >= path.stat().st_mtime:
        return 0
    im = Image.open(path)
    if im.mode != "RGB":
        im = im.convert("RGB")
    before = path.stat().st_size
    im.save(path, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    im.save(webp, "WEBP", quality=WEBP_QUALITY, method=6)
    after = path.stat().st_size + webp.stat().st_size
    return before - after


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    # обложки готовятся отдельно в высоком качестве — их не пережимаем
    files = [f for f in sorted(IMG.glob("*.jpg")) if not f.name.startswith("cover")]
    if not files:
        print("Нет картинок в images/")
        return
    before = sum(f.stat().st_size for f in files)
    saved = 0
    for i, f in enumerate(files, 1):
        saved += convert(f, args.force)
        if i % 40 == 0:
            print(f"  {i}/{len(files)}")
    after = sum(f.stat().st_size for f in files)
    after += sum(
        f.with_suffix(".webp").stat().st_size
        for f in files
        if f.with_suffix(".webp").exists()
    )
    print(f"Файлов: {len(files)}")
    print(f"Было:  {before / 1048576:.1f} МБ (JPEG)")
    print(f"Стало: {after / 1048576:.1f} МБ (JPEG + WebP)")
    print(
        f"Вес страницы с WebP: {(before - saved) / 1048576:.1f} МБ против {before / 1048576:.1f} МБ"
    )


if __name__ == "__main__":
    main()
