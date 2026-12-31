#!/usr/bin/env python3
"""Страницы-подборки (коллекции) с группировкой товаров по разделам.

    python3 tools/build_collections.py
"""

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import CATS, COLORS, ROOT, build_products, image_size, load_items  # noqa: E402
from build_seo import BRAND_NAME, GENDER_LABEL, SITE_URL, esc, money, site  # noqa: E402


def card(p):
    photo = p["photos"][0] if p["photos"] else ""
    thumb = photo.replace(".jpg", "_t.jpg") if photo else ""
    w, h = image_size(thumb) if photo else (400, 480)
    ph = COLORS.get(p["colors"][0], {}).get("hex", "#565448")
    img = (
        f'<picture><source srcset="../{photo.replace(".jpg", "_t.webp")}" type="image/webp">'
        f'<img src="../{thumb}" alt="{esc(p["name"])}" width="{w}" height="{h}" loading="lazy" decoding="async"></picture>'
        if photo else ""
    )
    dots = "".join(
        f'<i data-bg="{COLORS.get(c,{}).get("hex","#ddd")}"></i>' for c in p.get("colors", [])
    )
    dots_html = f'<span class="pcard-dots">{dots}</span>' if dots else ""
    return f"""
        <article class="pcard">
          <a class="pcard-img" href="../product/{p['id']}" data-ph="{ph}">{img}</a>
          <div class="pcard-info">
            <div class="pcard-cat">{esc(CATS.get(p['cat'], p['cat']))}{" · " + GENDER_LABEL.get(p['gender'], 'Унисекс') if not p.get('gift') else ""}</div>
            <div class="pcard-name"><a href="../product/{p['id']}">{esc(p['name'])}</a></div>
            <div class="pcard-bottom">
              <span class="pcard-price">{money(p['price'])}</span>
              {dots_html}
            </div>
            <a class="pcard-more" href="../product/{p['id']}">Подробнее →</a>
          </div>
        </article>"""


def build_page(slug, title, desc, crumbs, sections):
    url = site(f"collections/{slug}")
    body = ""
    for heading, ps in sections:
        body += f'    <h2 class="post-h2" style="margin-top:28px">{esc(heading)}</h2>\n'
        if not ps:
            body += '    <p class="about-text">Скоро появятся.</p>\n'
            continue
        body += '    <div class="grid seo-grid">' + "".join(card(p) for p in ps) + "</div>\n"

    items = [p for _, ps in sections for p in ps]
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": url + "#webpage",
                "url": url,
                "name": title,
                "description": desc,
                "isPartOf": {"@id": site("#website")},
            },
            {
                "@type": "ItemList",
                "name": title,
                "numberOfItems": len(items),
                "itemListElement": [
                    {"@type": "ListItem", "position": i, "url": site(f"product/{p['id']}"), "name": p["name"]}
                    for i, p in enumerate(items, 1)
                ],
            },
        ],
    }

    # base template from existing category page for full nav/footer
    base = (ROOT / "category" / "outer.html").read_text(encoding="utf-8")
    # replace head/meta basics
    def rep(pattern, repl, text, flags=0):
        return re.sub(pattern, repl, text, count=1, flags=flags)

    out = base
    out = rep(r"<title>.*?</title>", f"<title>{esc(title)} | {BRAND_NAME}</title>", out, flags=re.S)
    out = rep(r'<meta name="description" content=".*?">', f'<meta name="description" content="{esc(desc)}">', out, flags=re.S)
    out = rep(r'<link rel="canonical" href=".*?">', f'<link rel="canonical" href="{esc(url)}">', out)
    out = rep(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{esc(title)} | {BRAND_NAME}">', out, flags=re.S)
    out = rep(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{esc(desc)}">', out, flags=re.S)
    out = rep(r'<meta property="og:url" content=".*?">', f'<meta property="og:url" content="{esc(url)}">', out)
    out = rep(r'<meta name="twitter:title" content=".*?">', f'<meta name="twitter:title" content="{esc(title)} | {BRAND_NAME}">', out, flags=re.S)
    out = rep(r'<meta name="twitter:description" content=".*?">', f'<meta name="twitter:description" content="{esc(desc)}">', out, flags=re.S)
    out = rep(r'<script type="application/ld\+json">.*?</script>', f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>', out, flags=re.S)

    # replace main content
    main = f'''  <main class="pdp-main" id="main">
    <nav class="crumbs">
      {crumbs}
    </nav>

    <h1 class="pdp-name">{esc(title)}</h1>
{body}
  </main>'''
    out = rep(r'  <main class="pdp-main" id="main">.*?</main>', main, out, flags=re.S)
    return out


def main():
    items = load_items()
    products = build_products(items)
    out = ROOT / "collections"
    out.mkdir(exist_ok=True)

    defs = []

    # all
    cat_order = ["outer", "classic", "acc", "suits", "hoodies", "pants", "tees", "tops", "panties", "lacc"]
    sections_all = [(CATS.get(c, c), [p for p in products if p["cat"] == c]) for c in cat_order]
    sections_all = [(h, ps) for h, ps in sections_all if ps]
    defs.append(("all", "Все товары", "Все товары KRISTINAYARS: одежда, аксессуары и нижнее бельё.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span class="crumbs-now">Все товары</span>', sections_all))

    # outerwear
    outer = [p for p in products if p["cat"] == "outer"]
    sections_outer = [
        ("Пальто", [p for p in outer if "пальто" in p["name"].lower()]),
        ("Куртки", [p for p in outer if "куртк" in p["name"].lower()]),
    ]
    rest = [p for p in outer if p not in sections_outer[0][1] and p not in sections_outer[1][1]]
    if rest: sections_outer.append(("Другая верхняя одежда", rest))
    sections_outer = [(h, ps) for h, ps in sections_outer if ps]
    defs.append(("outerwear", "Верхняя одежда", "Верхняя одежда KRISTINAYARS: пальто и куртки.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span class="crumbs-now">Верхняя одежда</span>', sections_outer))

    # sport
    sport_cats = ["suits", "hoodies", "pants", "tees"]
    sections_sport = []
    for g, glabel in [("f", "Женское"), ("m", "Мужское")]:
        for c in sport_cats:
            ps = [p for p in products if p["cat"] == c and p["gender"] == g]
            if ps:
                sections_sport.append((f"{glabel}: {CATS.get(c,c)}", ps))
    defs.append(("sport", "Спорт", "Спортивная одежда KRISTINAYARS: женские и мужские костюмы, худи, штаны и футболки.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span class="crumbs-now">Спорт</span>', sections_sport))

    # interior (включаем подарки с category_path «Интерьер · Игрушки»)
    interior = [p for p in products if p["cat"] in ("interior", "home") or p.get("gift") and "Игрушки" in p.get("category_path", "")]
    defs.append(("interior", "Интерьер",
                 "Подарочный гусь ручной работы из мягкого флиса с пожеланием под крылышком: "
                 "20, 27 и 38 см. Оригинальный подарок на праздник, пошив в Санкт-Петербурге.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span class="crumbs-now">Интерьер</span>',
                 [("Интерьер", interior)]))

    # lingerie
    sections_l = []
    for c in ["tops", "panties", "lacc"]:
        ps = [p for p in products if p["cat"] == c]
        if ps:
            sections_l.append((CATS.get(c, c), ps))
    if not sections_l:
        sections_l = [("Нижнее бельё", [])]
    defs.append(("lingerie", "Нижнее бельё", "Нижнее бельё KRISTINAYARS: топы, трусы и аксессуары.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span>Женщинам</span><span>/</span><span class="crumbs-now">Нижнее бельё</span>',
                 sections_l))

    # classic women (existing tile)
    classic = [p for p in products if p["gender"] == "f" and p["cat"] == "classic"]
    groups = []
    used = set()
    for label, kw in [("Костюмы", "костюм"), ("Жакеты", "жакет"), ("Брюки", "брюк"), ("Юбки", "юбк")]:
        ps = [p for p in classic if kw.lower() in p["name"].lower() and p["id"] not in used]
        if ps:
            for p in ps: used.add(p["id"])
            groups.append((label, ps))
    rest = [p for p in classic if p["id"] not in used]
    if rest: groups.append(("Другие модели", rest))
    acc_f = [p for p in products if p["gender"] == "f" and p["cat"] == "acc"]
    if acc_f: groups.append(("Аксессуары", acc_f))
    defs.append(("classic-women", "Классика", "Женская классика KRISTINAYARS: костюмы, жакеты, брюки, юбки.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span>Женщинам</span><span>/</span><span class="crumbs-now">Классический стиль</span>',
                 groups))

    # lingerie accessories (existing tile)
    lacc = [p for p in products if p["cat"] == "lacc" and p["gender"] in ("f", "u")]
    defs.append(("lingerie-accessories", "Аксессуары нижнего белья", "Аксессуары нижнего белья KRISTINAYARS.",
                 '<a href="../#catalog">Каталог</a><span>/</span><span>Женщинам</span><span>/</span><span>Нижнее бельё</span><span>/</span><span class="crumbs-now">Аксессуары</span>',
                 [("Аксессуары", lacc)]))

    for slug, title, desc, crumbs, sections in defs:
        html_text = build_page(slug, title, desc, crumbs, sections)
        (out / f"{slug}.html").write_text(html_text, encoding="utf-8")
        print("  ", slug)

    print(f"Коллекций: {len(defs)} → {out}")


if __name__ == "__main__":
    main()
