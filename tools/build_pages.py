#!/usr/bin/env python3
"""Генерация статических страниц товара, sitemap.xml, robots.txt и js/schema.js.

    python3 tools/build_pages.py

На входе — data/vk-items.json (как и для build_data.py).
На выходе:
    product/<id>.html   — страница товара с разметкой Product (schema.org)
    js/schema.js        — ItemList для главной страницы
    sitemap.xml         — карта сайта
    robots.txt          — правила для роботов
"""

import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import CATS, COLORS, ROOT, build_products, load_items  # noqa: E402


def read_site_url():
    """Домен берём из js/brand.js — чтобы он не расходился с SITE.url."""
    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    return m.group(1) if m else "https://kristinayars.ru"


SITE_URL = read_site_url()  # синхронизировано с SITE.url в js/brand.js
BRAND_NAME = "KRISTINAYARS"
GENDER_LABEL = {"f": "Женское", "m": "Мужское", "u": "Унисекс"}
BULLET = "\u2022"


def site(path=""):
    return SITE_URL.rstrip("/") + "/" + str(path).lstrip("/")


def esc(s):
    return html.escape(str(s), quote=True)


def desc_html(desc):
    """Описание товара → HTML (как в модальном окне)."""
    lines = [l.strip() for l in (desc or "").split("\n") if l.strip()]
    if not lines:
        return ""
    parts = [
        (
            f"<li>{esc(l.lstrip(BULLET).strip())}</li>"
            if l.startswith(BULLET)
            else f"<b>{esc(l)}</b>"
        )
        for l in lines
    ]
    bullets = "".join(p for p in parts if p.startswith("<li>"))
    rest = "<br>".join(p for p in parts if not p.startswith("<li>"))
    out = f'<ul class="desc-list">{bullets}</ul>' if bullets else ""
    if rest:
        out += f'<p class="modal-desc">{rest}</p>'
    return out


def product_jsonld(p, page_url):
    images = [site(x) for x in p["photos"][:5]]
    graph = [
        {
            "@type": "Product",
            "@id": page_url + "#product",
            "name": p["name"],
            "description": (p["desc"].split("\n")[0] if p["desc"] else p["name"])[:300],
            "image": images,
            "sku": str(p["id"]),
            "category": CATS[p["cat"]],
            "brand": {"@type": "Brand", "name": BRAND_NAME},
            "offers": {
                "@type": "Offer",
                "url": page_url,
                "price": str(p["price"]),
                "priceCurrency": "RUB",
                "availability": "https://schema.org/InStock",
                "seller": {"@type": "Organization", "name": BRAND_NAME},
            },
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Каталог",
                    "item": site(""),
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": CATS[p["cat"]],
                    "item": site("#catalog"),
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": p["name"],
                    "item": page_url,
                },
            ],
        },
    ]
    return json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False
    )


def _variant(p):
    return COLORS.get(p["colors"][0], {}).get("name", "").lower()


def product_meta(products):
    """Уникальные title и description для каждого товара.

    В VK много одинаковых названий (разные цвета) — для поисковиков это
    дубли, поэтому добавляем цвет, цену и, если нужно, артикул.
    Длины: title 30–70 символов, description 70–160.
    """
    SUFFIX = " — " + BRAND_NAME
    titles, descs, used_t, used_d = {}, {}, set(), set()
    for p in products:
        color = _variant(p)
        cat = CATS[p["cat"]]
        name = p["name"]
        price = f"{p['price']:,}".replace(",", " ")
        base = f"{name}, {color}" if color else name

        # --- title
        t = base + SUFFIX
        if len(t) > 70:
            t = base[: 70 - len(SUFFIX)].rstrip(" ,—-") + SUFFIX
        if len(t) < 30:
            t = f"{base} — купить в Санкт-Петербурге"
        if t in used_t:
            t = f"{base}, {price} ₽" + SUFFIX
            if len(t) > 70:
                t = base[: 70 - len(SUFFIX) - len(f", {price} ₽")].rstrip(" ,—-") + f", {price} ₽" + SUFFIX
            if t in used_t:
                art = f", арт. {p['id']}"
                t = base[: 70 - len(SUFFIX) - len(art)].rstrip(" ,—-") + art + SUFFIX
        used_t.add(t)

        # --- description
        tail = "Авторский пошив KRISTINAYARS в Санкт-Петербурге."
        d = f"{base} — {price} ₽. {cat}. {tail}"
        if len(d) > 160:
            d = f"{base} — {price} ₽. {tail}"
        if len(d) > 160:
            d = f"{base} — {price} ₽. Авторский пошив KRISTINAYARS."
        if len(d) > 160:
            d = base[:150].rstrip(" ,—-") + f". {price} ₽."
        if d in used_d:
            d = f"{base}, арт. {p['id']} — {price} ₽. {tail}"
            if len(d) > 160:
                d = f"{base}, арт. {p['id']} — {price} ₽. KRISTINAYARS."
        used_d.add(d)

        titles[p["id"]] = t
        descs[p["id"]] = d
    return titles, descs


def product_page(p, title=None, meta_desc=None):
    page_url = site(f"product/{p['id']}.html")
    title = title or f"{p['name']} — {BRAND_NAME}"
    meta_desc = meta_desc or f"{p['name']} — {p['price']:,} ₽. {CATS[p['cat']]}."
    photos = p["photos"]
    img = photos[0] if photos else ""
    og_image = site(img) if img else site("images/cover.jpg")
    color_names = ", ".join(COLORS[c]["name"] for c in p["colors"] if c in COLORS)

    thumbs = ""
    if len(photos) > 1:
        thumbs = (
            '<div class="thumbs">'
            + "".join(
                f'<img src="../{src}" alt="" data-src="../{src}" class="{"active" if i == 0 else ""}">'
                for i, src in enumerate(photos)
            )
            + "</div>"
        )

    chart = ""
    if p["chart"]:
        chart = f"""
        <div class="chart-box">
          <button class="chart-tile" type="button" data-chart="../{p["chart"][0]}">
            <img src="../{p["chart"][0]}" alt="Таблица размеров">
            <span class="chart-hint">Таблица размеров — открыть полностью</span>
          </button>
        </div>"""

    vk_card = ""
    if p["url"]:
        vk_card = f'<a class="btn btn-outline" target="_blank" rel="noopener" href="{esc(p["url"])}">Карточка в VK</a>'

    cat_links = " · ".join(
        f'<a href="../category/{c}.html">{esc(CATS[c])}</a>' for c in CATS
    )

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(meta_desc)}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{esc(page_url)}">

  <meta property="og:type" content="product">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:locale" content="ru_RU">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(meta_desc)}">
  <meta property="og:url" content="{esc(page_url)}">
  <meta property="og:image" content="{esc(og_image)}">
  <meta property="og:image:alt" content="{esc(p["name"])}">
  <meta property="product:price:amount" content="{p["price"]}">
  <meta property="product:price:currency" content="RUB">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(meta_desc)}">
  <meta name="twitter:image" content="{esc(og_image)}">

  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="stylesheet" href="../css/style.css?v=11">
  <script type="application/ld+json">{product_jsonld(p, page_url)}</script>
</head>
<body class="pdp">

  <header class="nav">
    <a class="nav-logo" href="../index.html">{BRAND_NAME}</a>
    <nav class="nav-links">
      <a href="../index.html#catalog">Каталог</a>
      <a href="../index.html#how">Как купить</a>
      <a href="../index.html#delivery">Доставка</a>
      <a href="../index.html#returns">Возврат</a>
      <a href="../index.html#bonus">Бонусы</a>
      <a href="../faq.html">Вопросы</a>
      <a href="../index.html#about">О бренде</a>
      <a href="../index.html#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main">
    <nav class="crumbs">
      <a href="../index.html#catalog">Каталог</a>
      <span>/</span>
      <a href="../index.html#catalog">{esc(CATS[p["cat"]])}</a>
      <span>/</span>
      <span class="crumbs-now">{esc(p["name"])}</span>
    </nav>

    <div class="pdp-grid">
      <div class="pdp-media">
        <div class="pdp-img">
          <img id="pdp-main" src="../{img}" alt="{esc(p["name"])}" onerror="this.style.display='none'">
        </div>
        {thumbs}
        {chart}
      </div>

      <div class="pdp-info">
        <div class="pdp-cat">{esc(CATS[p["cat"]])} · {GENDER_LABEL.get(p["gender"], "Унисекс")}</div>
        <h1 class="pdp-name">{esc(p["name"])}</h1>
        <div class="pdp-price">{p["price"]:,} ₽</div>
        {desc_html(p["desc"])}
        <div class="modal-specs">
          <div>Размеры: 38–58 · Рост: 152–190 см</div>
          <div>Изготовление: 2–3 дня</div>
          <div>Индивидуальный пошив: +2 000 ₽</div>
          {f"<div>Цвет: {esc(color_names)}</div>" if color_names else ""}
        </div>

        <div id="pdp-order"></div>

        <div class="modal-actions">
          {vk_card}
          <a class="btn btn-outline" href="../index.html#catalog">Все товары</a>
        </div>
      </div>
    </div>
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener">VK</a> · <a href="https://t.me/kristinayars" target="_blank" rel="noopener">Telegram</a> · <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener">Бот</a></p>
    <p class="footer-links">Категории: {cat_links} · <a href="../faq.html">Вопросы и ответы</a></p>
  </footer>

  <script type="application/json" id="product-data">{json.dumps(p, ensure_ascii=False)}</script>
  <script src="../js/brand.js?v=1"></script>
  <script src="../js/order.js?v=1"></script>
  <script src="../js/chart.js?v=1"></script>
  <script src="../js/product.js?v=1"></script>
</body>
</html>
"""


def main():
    items = load_items()
    products = build_products(items)
    out_dir = ROOT / "product"
    out_dir.mkdir(exist_ok=True)

    titles, descs = product_meta(products)
    for p in products:
        (out_dir / f"{p['id']}.html").write_text(
            product_page(p, titles[p["id"]], descs[p["id"]]), encoding="utf-8"
        )

    # схема каталога для главной страницы
    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"Каталог {BRAND_NAME}",
        "numberOfItems": len(products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "name": p["name"],
                "url": site(f"product/{p['id']}.html"),
            }
            for i, p in enumerate(products, 1)
        ],
    }
    (ROOT / "js" / "schema.js").write_text(
        "// Генерируется tools/build_pages.py — разметка каталога для поисковиков.\n"
        "const SCHEMA = " + json.dumps(item_list, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )

    # карта сайта, robots.txt и служебные страницы — в tools/build_seo.py
    print(f"Страниц товара: {len(products)} → {out_dir}")
    print("Разметка каталога → js/schema.js")


if __name__ == "__main__":
    main()
