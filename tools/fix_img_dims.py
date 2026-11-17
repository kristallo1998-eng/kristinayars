#!/usr/bin/env python3
"""Проставляет картинкам width/height (по реальным размерам файла) и loading/decoding.

Зачем: атрибуты width/height позволяют браузеру зарезервировать место под фото
до загрузки — меньше «прыжков» вёрстки (CLS) и быстрее первая отрисовка.
Изображения, которые тянутся с JS (data-src), не трогаем.

    python3 tools/fix_img_dims.py
"""

from pathlib import Path
import re

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SIZE_CACHE = {}


def image_size(rel: str):
    """Размер изображения по относительному пути от корня сайта."""
    if rel in SIZE_CACHE:
        return SIZE_CACHE[rel]
    path = ROOT / rel
    size = None
    if path.exists():
        try:
            with Image.open(path) as im:
                size = (im.width, im.height)
        except Exception:
            size = None
    SIZE_CACHE[rel] = size
    return size


def resolve(page: Path, src: str):
    """Путь к файлу изображения относительно корня сайта (или None)."""
    if not src or src.startswith(("http://", "https://", "data:", "//")):
        return None
    src = src.split("?")[0].split("#")[0]
    if src.startswith("/"):
        rel = src.lstrip("/")
    else:
        try:
            rel = str((page.parent / src).resolve().relative_to(ROOT.resolve()))
        except Exception:
            return None
    if not (ROOT / rel).exists():
        return None
    return rel


def process(page: Path):
    text = page.read_text(encoding="utf-8")
    changed = False

    def repl(m):
        nonlocal changed
        tag = m.group(0)
        if "width=" in tag and "height=" in tag:
            return tag
        src_m = re.search(r'\ssrc="([^"]+)"', tag)
        if not src_m:
            return tag
        rel = resolve(page, src_m.group(1))
        if not rel:
            return tag
        size = image_size(rel)
        if not size:
            return tag
        w, h = size
        # вставляем атрибуты перед закрывающим ">"
        attrs = []
        if "width=" not in tag:
            attrs.append(f'width="{w}"')
        if "height=" not in tag:
            attrs.append(f'height="{h}"')
        if "loading=" not in tag:
            attrs.append('loading="lazy"')
        if "decoding=" not in tag:
            attrs.append('decoding="async"')
        if not attrs:
            return tag
        cut = tag.rfind(">")
        if cut == -1:
            return tag
        new = tag[:cut].rstrip() + " " + " ".join(attrs) + tag[cut:]
        if new != tag:
            changed = True
        return new

    out = IMG_RE.sub(repl, text)
    if changed:
        page.write_text(out, encoding="utf-8")
    return changed


def main():
    pages = sorted(
        list(ROOT.glob("*.html"))
        + list(ROOT.glob("offer/*.html"))
        + list(ROOT.glob("product/*.html"))
        + list(ROOT.glob("category/*.html"))
        + list(ROOT.glob("blog/*.html"))
        + list(ROOT.glob("order/*.html"))
        + list(ROOT.glob("privacy/*.html"))
        + list(ROOT.glob("personal-data/*.html"))
    )
    n = 0
    for page in pages:
        if process(page):
            n += 1
    print(f"Размеры изображений проставлены в {n} страницах")


if __name__ == "__main__":
    main()
