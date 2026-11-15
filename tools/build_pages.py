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

from build_data import CATS, COLORS, ROOT, build_products, image_size, load_items  # noqa: E402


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


def money(n):
    """Цена с неразрывным пробелом: 13 300 ₽."""
    return f"{int(n):,}".replace(",", "\u00a0") + " ₽"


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


def _fit(head, tail, limit):
    """Строка head+tail не длиннее limit; head режем по границе слова."""
    t = head + tail
    if len(t) <= limit:
        return t
    room = limit - len(tail)
    if room < 12:
        return t[:limit]
    cut = head[:room]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;—-–") + tail


def _cut(name, limit):
    """Обрезает название по границе слова, не оставляя «хвостов» из одного буквы."""
    if len(name) <= limit:
        return name
    cut = name[:limit]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    words = cut.split()
    while len(words) > 1 and len(words[-1]) <= 2:
        words.pop()
    return " ".join(words).rstrip(" ,—-–")


def product_meta(products):
    """Уникальные title и description для каждого товара.

    В VK много одинаковых названий (разные цвета) — для поисковиков это
    дубли, поэтому добавляем цвет, цену и, если нужно, артикул.
    Длины: title 30–70 символов, description 70–160.
    """
    SUFFIX = " | " + BRAND_NAME
    titles, descs, used_t, used_d = {}, {}, set(), set()
    for p in products:
        color = _variant(p)
        cat = CATS[p["cat"]]
        name = p["name"]
        price = money(p["price"])
        short = name.split(" — ")[0]  # «Спортивный костюм с укороченным свитшотом»
        if len(short) < 12:
            short = name

        # --- title: подбираем вариант, который уникален и укладывается в 70
        variants = []
        for base in (name, short):
            variants.append(f"{base}, {color}{SUFFIX}" if color else f"{base}{SUFFIX}")
            variants.append(
                f"{base}, {price}, {color}{SUFFIX}"
                if color
                else f"{base}, {price}{SUFFIX}"
            )
            variants.append(
                f"{base}, арт. {p['id']}, {color}{SUFFIX}"
                if color
                else f"{base}, арт. {p['id']}{SUFFIX}"
            )
        t = ""
        for v in variants:
            if 30 <= len(v) <= 70 and v not in used_t:
                t = v
                break
        if not t:
            for v in variants:
                cut = _cut(v, 70)
                if 30 <= len(cut) <= 70 and cut not in used_t:
                    t = cut
                    break
        if not t:
            t = _cut(f"{name}, арт. {p['id']}{SUFFIX}", 70)
        used_t.add(t)

        # --- description
        head = (
            f"{name}, {color} — {price}. {cat}."
            if color
            else f"{name} — {price}. {cat}."
        )
        tail_d = " Авторский пошив KRISTINAYARS в Санкт-Петербурге."
        d = _fit(head, tail_d, 160)
        if len(d) < 70:
            d = f"{name} — {price}. {tail_d.strip()}"
        if d in used_d:
            d = _fit(f"{name}, {color}, арт. {p['id']}", f" — {price}.{tail_d}", 160)
        used_d.add(d)

        titles[p["id"]] = t
        descs[p["id"]] = d
    return titles, descs


def related_cards(related):
    """Карточки похожих товаров (та же категория) для страницы товара."""
    cards = []
    for p in related:
        photo = p["photos"][0] if p["photos"] else ""
        w, h = image_size(photo) if photo else (533, 640)
        ph = COLORS.get(p["colors"][0], {}).get("hex", "#565448")
        img = (
            f'<picture><source srcset="../{photo.replace(".jpg", ".webp")}" type="image/webp">'
            + f'<img src="../{photo}" alt="{esc(p["name"])}" width="{w}" height="{h}" '
            'loading="lazy" decoding="async"></picture>'
            if photo
            else ""
        )
        cards.append(f"""
        <article class="pcard">
          <a class="pcard-img" href="../product/{p["id"]}" style="--ph:{ph}">{img}</a>
          <div class="pcard-info">
            <div class="pcard-cat">{esc(CATS[p["cat"]])}</div>
            <div class="pcard-name"><a href="../product/{p["id"]}">{esc(p["name"])}</a></div>
            <div class="pcard-bottom">
              <span class="pcard-price">{money(p["price"])}</span>
            </div>
            <a class="pcard-more" href="../product/{p["id"]}">Подробнее →</a>
          </div>
        </article>""")
    return "".join(cards)


SHARE_SVG = (
    '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/>'
    '<path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>'
)

PIN_SVG = (
    '<svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true">'
    '<path d="M12.017 0C5.396 0 .029 5.367.029 11.987c0 5.079 3.158 9.417 7.618 11.162'
    "-.105-.949-.199-2.403.041-3.439.219-.937 1.406-5.957 1.406-5.957s-.359-.72-.359-1.781"
    "c0-1.663.967-2.911 2.168-2.911 1.024 0 1.518.769 1.518 1.688 0 1.029-.653 2.567-.992 3.992"
    "-.285 1.193.6 2.165 1.775 2.165 2.128 0 3.768-2.245 3.768-5.487 0-2.861-2.063-4.869-5.008-4.869"
    "-3.41 0-5.409 2.562-5.409 5.199 0 1.033.394 2.143.889 2.741.099.12.112.225.085.345"
    "-.09.375-.293 1.199-.334 1.363-.053.225-.172.271-.401.165-1.495-.69-2.433-2.878-2.433-4.646"
    "0-3.776 2.748-7.252 7.92-7.252 4.158 0 7.392 2.967 7.392 6.923 0 4.135-2.607 7.462-6.233 7.462"
    "-1.214 0-2.354-.629-2.758-1.379l-.749 2.848c-.269 1.045-1.004 2.352-1.498 3.146"
    "1.123.345 2.306.535 3.55.535 6.607 0 11.985-5.365 11.985-11.987"
    'C23.97 5.39 18.592.026 11.985.026L12.017 0z"/></svg>'
)


def cta_block(p, page_url):
    """Блок кнопок на странице товара: два ряда, кнопки выровнены по ширине.

    Ряд 1: Все товары · Карточка в VK · Поделиться
    Ряд 2: Смотреть в Pinterest · Сохранить в Pinterest
    """
    img = p["photos"][0] if p["photos"] else ""
    media = site(img) if img else site("images/cover.jpg")
    pin_url = (
        "https://www.pinterest.com/pin/create/button/?url="
        + _q(page_url)
        + "&media="
        + _q(media)
        + "&description="
        + _q(p["name"])
    )

    top = ['<a class="btn" href="../#catalog">Все товары</a>']
    if p["url"]:
        top.append(
            f'<a class="btn btn-outline" target="_blank" rel="noopener" '
            f'href="{esc(p["url"])}">Карточка в VK</a>'
        )
    top.append(
        '<button class="btn btn-outline" type="button" id="pdp-share-btn">'
        + SHARE_SVG
        + '<span class="cta-label">Поделиться</span></button>'
    )

    bottom = []
    if p.get("pin"):
        bottom.append(
            f'<a class="btn btn-outline" href="{p["pin"]}" target="_blank" rel="noopener">'
            "Смотреть в Pinterest</a>"
        )
    bottom.append(
        f'<a class="btn btn-outline" id="pdp-pin-save" href="{pin_url}" target="_blank" '
        'rel="noopener">' + PIN_SVG + " Сохранить в Pinterest</a>"
    )

    # ширина в сетке из 6 колонок: 3 кнопки → по 2, 2 кнопки → по 3
    top_span = 6 // len(top)
    bottom_span = 6 // len(bottom)

    def item(html, span, wide=False):
        cls = " cta-wide" if wide else ""
        return f'<div class="pdp-cta-item{cls}" style="--span:{span}">{html}</div>'

    # на телефоне (2 колонки) кнопка «Поделиться» занимает всю строку
    top_html = "".join(
        item(h, top_span, wide=(i == len(top) - 1 and len(top) == 3))
        for i, h in enumerate(top)
    )
    bottom_html = "".join(item(h, bottom_span, wide=(len(bottom) == 1)) for h in bottom)

    return f"""
        <div class="pdp-cta">
          <div class="pdp-cta-row">{top_html}</div>
          <div class="pdp-cta-row cta-row-full">{bottom_html}</div>
        </div>"""


def _q(s):
    from urllib.parse import quote

    return quote(str(s), safe="")


def product_page(p, title=None, meta_desc=None, related=None):
    page_url = site(f"product/{p['id']}")
    title = title or f"{p['name']} — {BRAND_NAME}"
    meta_desc = meta_desc or f"{p['name']} — {p['price']:,} ₽. {CATS[p['cat']]}."
    photos = p["photos"]
    img = photos[0] if photos else ""
    og_image = site(img) if img else site("images/cover.jpg")
    color_names = ", ".join(COLORS[c]["name"] for c in p["colors"] if c in COLORS)

    thumbs = ""
    nav = ""
    counter = ""
    pw, ph = image_size(img) if img else (533, 640)
    if len(photos) > 1:
        thumbs = (
            '<div class="thumbs">'
            + "".join(
                f'<picture><source srcset="../{src.replace(".jpg", ".webp")}" type="image/webp">'
                f'<img src="../{src}" alt="" width="{image_size(src)[0]}" height="{image_size(src)[1]}" '
                f'data-src="../{src}" class="{"active" if i == 0 else ""}"></picture>'
                for i, src in enumerate(photos)
            )
            + "</div>"
        )
        nav = """
            <button class="pdp-nav pdp-nav-prev" type="button" aria-label="Предыдущее фото">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
            </button>
            <button class="pdp-nav pdp-nav-next" type="button" aria-label="Следующее фото">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>
            </button>"""
        counter = f'<span class="pdp-counter" id="pdp-counter">1/{len(photos)}</span>'

    chart = ""
    if p["chart"]:
        chart = f"""
        <div class="chart-box">
          <button class="chart-tile" type="button" data-chart="../{p["chart"][0]}">
            <img src="../{p["chart"][0]}" alt="Таблица размеров">
            <span class="chart-hint">Таблица размеров — открыть полностью</span>
          </button>
        </div>"""

    pin_card = ""
    if p.get("pin"):
        pin_card = (
            f'<a class="btn btn-outline" href="{p["pin"]}" target="_blank" '
            f'rel="noopener">Смотреть в Pinterest</a>'
        )
    vk_card = ""
    if p["url"]:
        vk_card = f'<a class="btn btn-outline" target="_blank" rel="noopener" href="{esc(p["url"])}">Карточка в VK</a>'

    cat_links = " · ".join(
        f'<a href="../category/{c}">{esc(CATS[c])}</a>' for c in CATS
    )

    related_block = ""
    if related:
        related_block = f"""
    <section class="pdp-related">
      <h2 class="post-h2">Похожие модели</h2>
      <div class="grid">{related_cards(related)}</div>
      <p class="pdp-related-more">
        <a href="../category/{p["cat"]}">Все модели: {esc(CATS[p["cat"]])} →</a>
      </p>
    </section>"""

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
  <meta property="og:image:width" content="{pw if img else 1200}">
  <meta property="og:image:height" content="{ph if img else 630}">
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
  <link rel="stylesheet" href="../css/style.css?v=27">
  <link rel="preload" as="image" href="../{img.replace(".jpg", ".webp")}" type="image/webp" fetchpriority="high">
  <script type="application/ld+json">{product_jsonld(p, page_url)}</script>
</head>
<body class="pdp">

  <header class="nav">
    <a class="nav-logo" href="../">{BRAND_NAME}</a>
    <nav class="nav-links">
      <a href="../#catalog">Каталог</a>
      <a href="../#how">Как купить</a>
      <a href="../#delivery">Доставка</a>
      <a href="../#returns">Возврат</a>
      <a href="../#bonus">Бонусы</a>
      <a href="../faq">Вопросы</a>
      <a href="../blog/">Блог</a>
      <a href="../#about">О бренде</a>
      <a href="../#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main">
    <nav class="crumbs">
      <a href="../#catalog">Каталог</a>
      <span>/</span>
      <a href="../#catalog">{esc(CATS[p["cat"]])}</a>
      <span>/</span>
      <span class="crumbs-now">{esc(p["name"])}</span>
    </nav>

    <div class="pdp-grid">
      <div class="pdp-media">
        <div class="pdp-img" id="pdp-img">
          <picture>
            <source srcset="../{img.replace(".jpg", ".webp")}" type="image/webp">
            <img id="pdp-main" src="../{img}" alt="{esc(p["name"])}" width="{pw}" height="{ph}" decoding="async" onerror="this.style.display='none'">
          </picture>
          {nav}
          {counter}
        </div>
        {thumbs}
        {chart}
      </div>

      <div class="pdp-info">
        <div class="pdp-cat">{esc(CATS[p["cat"]])} · {GENDER_LABEL.get(p["gender"], "Унисекс")}</div>
        <h1 class="pdp-name">{esc(p["name"])}</h1>
        <div class="pdp-price">{money(p["price"])}</div>
        {desc_html(p["desc"])}
        <div class="modal-specs">
          <div>Размеры: 38–58 · Рост: 152–190 см</div>
          <div>Изготовление: 2–3 дня</div>
          <div>Индивидуальный пошив: +2 000 ₽</div>
          {f"<div>Цвет: {esc(color_names)}</div>" if color_names else ""}
        </div>

        <div id="pdp-order"></div>

        {cta_block(p, page_url)}
      </div>
    </div>

    {related_block}
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener">VK</a> · <a href="https://t.me/kristinayars" target="_blank" rel="noopener">Telegram</a> · <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener">Бот</a> · <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener">Pinterest</a></p>
    <p class="footer-links">Категории: {cat_links} · <a href="../blog/">Блог</a> · <a href="../faq">Вопросы и ответы</a></p>
  </footer>

  <script type="application/json" id="product-data">{json.dumps(p, ensure_ascii=False)}</script>
  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=2"></script>
  <script src="../js/order.js?v=2"></script>
  <script src="../js/chart.js?v=1"></script>
  <script src="../js/product.js?v=7"></script>
  <script src="../js/ui.js?v=2"></script>
</body>
</html>
"""


def main():
    items = load_items()
    products = build_products(items)
    out_dir = ROOT / "product"
    out_dir.mkdir(exist_ok=True)

    titles, descs = product_meta(products)
    # похожие товары — соседние модели той же категории
    by_cat = {}
    for p in products:
        by_cat.setdefault(p["cat"], []).append(p)
    for p in products:
        siblings = [q for q in by_cat.get(p["cat"], []) if q["id"] != p["id"]]
        # сначала соседние по каталогу, потом — остальные по той же категории
        idx = (
            [q["id"] for q in siblings].index(p["id"])
            if p["id"] in [q["id"] for q in siblings]
            else 0
        )
        rel = siblings[max(0, idx - 2) : max(0, idx - 2) + 6]
        if len(rel) < 4:
            extra = [q for q in siblings if q not in rel]
            rel = rel + extra[: 6 - len(rel)]
        (out_dir / f"{p['id']}.html").write_text(
            product_page(p, titles[p["id"]], descs[p["id"]], rel[:6]), encoding="utf-8"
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
