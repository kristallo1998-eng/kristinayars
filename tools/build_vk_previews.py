#!/usr/bin/env python3
"""Превью ссылок для ВКонтакте — 1200×630, отдельная картинка на страницу.

    python3 tools/build_vk_previews.py

VK берёт картинку из тега vk:image (если его нет — из og:image). Обычное
фото товара вертикальное, и в ленте ВК оно мелкое или обрезается. Здесь
делается горизонтальная открытка: фото справа, название и цена слева.

Результат:
    images/vk/default.jpg          — главная, категории, FAQ, Legal, оплата
    images/vk/<id товара>.jpg      — карточки товаров
    images/vk/blog/<slug>.jpg      — статьи блога
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

from build_blog import RSS_COVERS  # noqa: E402
from build_data import CATS, build_products, load_items  # noqa: E402

OUT = ROOT / "images" / "vk"
W, H = 1200, 630
LEFT = 620

BG = (46, 45, 43)
CREAM = (255, 250, 244)
BEIGE = (216, 208, 189)
MUTED = (186, 181, 173)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def wrap(draw, text, fnt, max_width, max_lines):
    """Перенос по словам с обрезкой многострочного заголовка."""
    words = str(text).split()
    lines = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if cur and draw.textlength(trial, font=fnt) > max_width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textlength(last + "…", font=fnt) > max_width:
            last = last[:-1].rstrip()
        lines[-1] = last.rstrip(" ,.;:-") + "…"
    return lines


def paste_photo(canvas, rel_path):
    """Фото справа: вписываем по 크оту без полей и искажения пропорций."""
    path = ROOT / str(rel_path).split("?")[0]
    if not path.exists():
        return
    im = Image.open(path).convert("RGB")
    scale = max((W - LEFT) / im.width, H / im.height)
    im = im.resize(
        (max(1, round(im.width * scale)), max(1, round(im.height * scale))),
        Image.LANCZOS,
    )
    x = (im.width - (W - LEFT)) // 2
    y = (im.height - H) // 2
    canvas.paste(im.crop((x, y, x + (W - LEFT), y + H)), (LEFT, 0))


def card(out_path, headline, subline, photo):
    canvas = Image.new("RGB", (W, H), BG)
    paste_photo(canvas, photo)

    d = ImageDraw.Draw(canvas)
    d.rectangle([LEFT - 5, 0, LEFT, H], fill=BEIGE)

    f_brand = font(FONT_BOLD, 50)
    f_kicker = font(FONT_REG, 21)
    f_head = font(FONT_BOLD, 42)
    f_sub = font(FONT_REG, 26)
    f_url = font(FONT_BOLD, 24)

    d.text((56, 70), "KRISTINAYARS", font=f_brand, fill=BEIGE)
    d.text(
        (58, 137),
        "АВТОРСКИЙ ПОШИВ · САНКТ-ПЕТЕРБУРГ",
        font=f_kicker,
        fill=MUTED,
    )

    y = 218
    for line in wrap(d, headline, f_head, LEFT - 110, 3):
        d.text((56, y), line, font=f_head, fill=CREAM)
        y += 55

    y = max(y + 22, 420)
    for line in wrap(d, subline, f_sub, LEFT - 110, 2):
        d.text((56, y), line, font=f_sub, fill=MUTED)
        y += 36

    d.text((56, 556), "kristinayars.ru", font=f_url, fill=BEIGE)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=87, optimize=True, progressive=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    card(
        OUT / "default.jpg",
        "Одежда на заказ",
        "Спортивные костюмы, худи, верхняя одежда. Размеры 38–58.",
        "images/cover.jpg",
    )

    products = build_products(load_items())
    for p in products:
        photos = [x.split("?")[0] for x in p["photos"]]
        photo = photos[0] if photos else "images/cover.jpg"
        card(
            OUT / f"{p['id']}.jpg",
            p["name"],
            f"{CATS.get(p['cat'], '')} · {p['price']:,} ₽",
            photo,
        )

    articles = json.loads((ROOT / "data" / "articles.json").read_text(encoding="utf-8"))
    by_id = {str(p["id"]): p for p in products}
    for a in articles["articles"]:
        pid = RSS_COVERS.get(a["slug"])
        p = by_id.get(str(pid))
        photo = ""
        if p and p["photos"]:
            photo = p["photos"][0].split("?")[0]
        card(
            OUT / "blog" / f"{a['slug']}.jpg",
            a["title"],
            "Блог KRISTINAYARS — советы по выбору и уходу",
            photo or "images/cover.jpg",
        )

    count = sum(1 for _ in OUT.rglob("*.jpg"))
    print(f"Превью ВК: {count} картинок в {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
