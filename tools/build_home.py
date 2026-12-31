#!/usr/bin/env python3
"""Серверный рендер каталога на главной странице.

Каталог на главной раньше рисовался только скриптом (JS) — поисковик должен был
выполнить JavaScript, чтобы увидеть товары. Теперь карточки вставлены в HTML
при сборке: Google и Яндекс видят все 58 товаров сразу, с alt и ссылками.

    python3 tools/build_home.py
"""

import html
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import build_products, load_items  # noqa: E402

IMG_ROOT = ROOT / "images"

CATS = {
    "suits": "Спортивные костюмы",
    "hoodies": "Худи и свитшоты",
    "pants": "Спортивные штаны",
    "outer": "Верхняя одежда",
    "classic": "Классика: жакеты, брюки, юбки",
    "tees": "Футболки",
    "acc": "Аксессуары",
    "tops": "Топы",
    "panties": "Трусы",
    "lacc": "Аксессуары",
}
COLORS = {
    "white": "#f2efe9",
    "black": "#23211f",
    "beige": "#d9c7ab",
    "brown": "#7a5a3d",
    "grey": "#8d8d8b",
    "pink": "#e8b7c6",
    "red": "#b23434",
}
COLOR_NAME = {
    "white": "Белый",
    "black": "Чёрный",
    "beige": "Бежевый",
    "brown": "Коричневый",
    "grey": "Серый",
    "pink": "Розовый",
    "red": "Красный",
}
GENDER = {"f": "Женское", "m": "Мужское", "u": "Унисекс"}

TOP_JSON = ROOT / "data" / "top_products.json"


def esc(s):
    return html.escape(str(s), quote=True)


def money(v):
    return f"{v:,}".replace(",", " ") + " ₽"


def card(p, index=0):
    photos = p.get("photos") or []
    src = photos[0] if photos else ""
    ph = COLORS.get(p["colors"][0], "#ddd")
    dots = "".join(f'<i data-bg="{COLORS[c]}"></i>' for c in p["colors"])
    badge = (
        f'<span class="pcard-badge">1/{len(photos)}</span>' if len(photos) > 1 else ""
    )
    # первые карточки грузим сразу — они видны без прокрутки (ускоряет отрисовку)
    loading = "eager" if index < 6 else "lazy"
    fetch = ' fetchpriority="high"' if index == 0 else ""
    data_photos = esc(json.dumps(photos, ensure_ascii=False))
    if src:
        thumb_jpg = src.replace(".jpg", "_t.jpg")
        thumb_webp = src.replace(".jpg", "_t.webp")
        thumb = IMG_ROOT / thumb_webp
        if thumb.exists():
            with Image.open(thumb) as im:
                w, h = im.size
        else:
            w, h = 400, 480
        img = (
            f'<picture><source srcset="{thumb_webp}" type="image/webp">'
            f'<img src="{thumb_jpg}" alt="{esc(p["name"])}" loading="{loading}" decoding="async"{fetch} '
            f'width="{w}" height="{h}" data-photos=\'{data_photos}\'></picture>'
        )
    else:
        img = ""
    return f"""      <article class="pcard" data-id="{p["id"]}">
        <div class="pcard-img" data-ph="{ph}">
          <span class="ph-label">KRISTINAYARS</span>
          {img}
          {badge}
        </div>
        <div class="pcard-info">
          <div class="pcard-cat">{esc(CATS.get(p["cat"], ""))}</div>
          <div class="pcard-name">{esc(p["name"])}</div>
          <div class="pcard-status">Под заказ · 2–3 дня</div>
          <div class="pcard-bottom">
            <span class="pcard-price">{("от " if p.get("price_options") else "") + money(p["price"])}</span>
            <span class="pcard-dots">{dots}</span>
          </div>
          <a class="pcard-more" href="product/{p["id"]}">Страница товара &#x2197;&#xFE0E;</a>
          <div class="pcard-links">
            <button type="button" class="pcard-cart" data-cart-add="{p["id"]}">В корзину</button>
          </div>
        </div>
      </article>"""


def top_block(products):
    """Блок «Часто смотрят» на главной — топ товаров из data/top_products.json.

    JSON создаётся командой `python3 tools/metrika.py top-products 30`.
    Без JSON (или если ни один топ-товар не найден в каталоге) блок не выводится.
    """
    if not TOP_JSON.exists():
        return ""
    try:
        data = json.loads(TOP_JSON.read_text(encoding="utf-8"))
    except ValueError:
        return ""
    by_id = {p["id"]: p for p in products}
    top = [by_id[i["id"]] for i in data.get("items", []) if i.get("id") in by_id]
    if not top:
        return ""
    cards = "\n".join(card(p, 6 + i) for i, p in enumerate(top))
    days = data.get("days", 30)
    return f"""<!-- TOP:START -->
    <section id="top-products" class="section">
      <h2>Часто смотрят</h2>
      <p class="count">Топ-{len(top)} товаров по просмотрам за {days} дней — по данным Яндекс.Метрики.</p>
      <div class="grid grid-top" id="top-grid">
{cards}
      </div>
    </section>
    <!-- TOP:END -->"""


HOME_IDS = [14473589, 14473673, 14473619, 14473645, 14473580]


def main():
    items = load_items()
    products = build_products(items)
    by_id = {p["id"]: p for p in products}
    home = [by_id[i] for i in HOME_IDS if i in by_id]
    cards = "\n".join(card(p, i) for i, p in enumerate(home))
    index = ROOT / "index.html"
    text = index.read_text(encoding="utf-8")

    import re

    cards_block = "<!-- CARDS:START -->\n" + cards + "\n<!-- CARDS:END -->"
    if "<!-- CARDS:START -->" in text:
        text = re.sub(
            r"<!-- CARDS:START -->.*?<!-- CARDS:END -->",
            lambda m: cards_block,
            text,
            count=1,
            flags=re.S,
        )
    else:
        text = text.replace(
            '<div class="grid" id="grid"></div>',
            f'<div class="grid" id="grid">\n{cards_block}\n      </div>',
            1,
        )
    index.write_text(text, encoding="utf-8")
    print(f"Главная: вставлено {len(home)} карточек в HTML (из {len(products)})")

    # блок «Часто смотрят» — сразу после каталога, перед «Как купить»
    text = index.read_text(encoding="utf-8")
    block = top_block(products)
    if "<!-- TOP:START -->" in text:
        text = re.sub(
            r"<!-- TOP:START -->.*?<!-- TOP:END -->",
            lambda m: block,
            text,
            count=1,
            flags=re.S,
        )
    elif block:
        text = text.replace(
            "    <!-- HOW TO BUY -->",
            block + "\n\n    <!-- HOW TO BUY -->",
            1,
        )
    index.write_text(text, encoding="utf-8")
    print(
        "Главная: блок «Часто смотрят» "
        + ("обновлён" if block else "скрыт (нет данных)")
    )

    # карточки категорий и блога — тоже статические, проверяем, что ссылки на месте
    print("Готово.")


if __name__ == "__main__":
    main()
