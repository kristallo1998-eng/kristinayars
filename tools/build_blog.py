#!/usr/bin/env python3
"""Блог со статьями, посадочные страницы и RSS.

    python3 tools/build_blog.py

На выходе:
    blog/index.html      — список статей
    blog/<slug>.html     — статья (разметка Article + FAQPage)
    materials.html       — материалы (футер, хлопок, шерпа, шерсть)
    sizes.html           — таблица размеров и мерки
    rss.xml              — лента для Дзена и агрегаторов
"""

import hashlib
import html
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import CATS, ROOT  # noqa: E402
from build_pages import esc, site  # noqa: E402

BRAND_NAME = "KRISTINAYARS"
# Размер Pinterest-пина (2:3) — как у товарного каталога, чтобы RSS
# можно было подключить к доске Pinterest без ручной подгонки.
PIN_W, PIN_H = 1000, 1500
PIN_BLOG_DIR = ROOT / "images" / "pt" / "blog"
# Обложки для RSS: чтобы Дзен не видел 20 одинаковых картинок, берём
# релевантное фото товара из каталога (только для ленты, не для страниц статей).
RSS_COVERS = {
    "kak-vybrat-razmer": 14473589,
    "futer-3-nitka": 14473318,
    "uhod-za-futerom": 14473342,
    "poshiv-po-merkam": 3730656,
    "sportivnyy-kostyum-iz-futera": 14473255,
    "hudi-na-zakaz": 14473310,
    "kak-vybrat-razmer-kostyuma": 14473594,
    "svitshot-oversayz": 14473788,
    "kostyum-v-ofis": 4818053,
    "skolko-stoit-sportivnyy-kostyum": 14473631,
    "futer-penye-i-diagonal": 14473786,
    "shtany-palatso": 14473707,
    "zhaket-na-zakaz": 3562360,
    "uhod-za-sheryu-i-kashemirom": 4052628,
    "uhod-za-kozhanoy-kurtkoy": 3730657,
    "osenniy-garderob": 14864083,
    "ukorochennyy-svitshot-s-chem-nosit": 14473748,
    "kak-stirat-hudi-iz-futera": 14473323,
    "kostyum-po-rostu": 14473619,
    "hudi-ili-svitshot": 14472840,
    "futer-ili-hlopok": 14471749,
    "s-chem-nosit-hudi": 14472765,
    "razmer-na-rost-164": 14473589,
    "s-chem-nosit-sportivnyy-kostyum": 14473673,
    "zimniy-garderob": 14473255,
}
NAV = """
    <nav class="nav-links">
      <a href="../#catalog">Каталог</a>
      <a href="../#faq">Вопросы</a>
      <a href="/blog/">Блог</a>
      <a href="../#delivery">Доставка</a>
      <a href="../#about">О бренде</a>
      <a href="../#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
"""

FOOTER = """
  <footer class="footer">
    <p>{brand} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> ·
       <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> · <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
<p class="footer-links">
      <a href="../#catalog">Каталог</a> ·
      <a href="/blog/">Блог</a> ·
      <a href="../faq">Вопросы и ответы</a> ·
      <a href="../sitemap.xml">Карта сайта</a>
    </p>
  </footer>
"""


def page_title(h1):
    """<title> не длиннее 70 символов: заголовок + бренд, режем по границе слова."""
    suffix = " | " + BRAND_NAME
    if len(h1) + len(suffix) <= 70:
        return h1 + suffix
    room = 70 - len(suffix)
    cut = h1[:room]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    # убираем «висячие» предлоги и союзы
    stop = {
        "и",
        "с",
        "по",
        "для",
        "от",
        "о",
        "на",
        "в",
        "к",
        "как",
        "что",
        "или",
        "а",
        "не",
        "у",
        "из",
        "до",
        "за",
        "кроме",
        "при",
    }
    words = cut.split()
    while len(words) > 2 and words[-1].lower().strip(",;:—") in stop:
        words.pop()
    return " ".join(words).rstrip(" ,;:-—") + suffix


def body_html(blocks):
    out = []
    for b in blocks:
        t = b.get("t")
        if t == "h2":
            out.append(f'<h2 class="post-h2">{esc(b["x"])}</h2>')
        elif t == "h3":
            out.append(f'<h3 class="post-h3">{esc(b["x"])}</h3>')
        elif t == "p":
            out.append(f'<p class="post-p">{esc(b["x"])}</p>')
        elif t == "ul":
            items = "".join(f"<li>{esc(i)}</li>" for i in b["x"])
            out.append(f'<ul class="post-list">{items}</ul>')
        elif t == "ol":
            items = "".join(f"<li>{esc(i)}</li>" for i in b["x"])
            out.append(f'<ol class="post-list">{items}</ol>')
        elif t == "link":
            out.append(
                f'<p class="post-p"><a class="post-link" href="{esc(b["href"])}">{esc(b["x"])} →</a></p>'
            )
    return "\n        ".join(out)


def article_jsonld(a, url):
    graph = [
        {
            "@type": "Article",
            "@id": url + "#article",
            "headline": a["title"],
            "description": a["description"],
            "image": site(a.get("image", "images/og.jpg")),
            "datePublished": a["date"],
            "dateModified": a.get("updated", a["date"]),
            "author": {"@type": "Organization", "name": BRAND_NAME},
            "publisher": {
                "@type": "Organization",
                "name": BRAND_NAME,
                "logo": {"@type": "ImageObject", "url": site("images/favicon.png")},
            },
            "mainEntityOfPage": {"@type": "WebPage", "@id": url},
            "articleSection": ", ".join(a.get("tags", [])),
            "inLanguage": "ru-RU",
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Главная",
                    "item": site(""),
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "Блог",
                    "item": site("blog/"),
                },
                {"@type": "ListItem", "position": 3, "name": a["title"], "item": url},
            ],
        },
    ]
    if a.get("faq"):
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": q["a"]},
                    }
                    for q in a["faq"]
                ],
            }
        )
    return json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False
    )


def related_products_html(a, products, limit=3):
    """Ссылки из статьи на карточки товаров по теме — внутренняя перелинковка.

    Выбор смещается по хешу slug, чтобы ссылки распределялись по разным
    товарам, а не падали всегда на первые карточки категории.
    """
    if not products:
        return ""
    text = " ".join(a.get("tags", []) + [a["title"]]).lower()
    rules = (
        ("кожа", "Кожаные куртки"),
        ("пальто", "Пальто"),
        ("шерст", "Пальто"),
        ("кашемир", "Пальто"),
        ("жакет", "Пиджаки и костюмы"),
        ("пиджак", "Пиджаки и костюмы"),
        ("классик", "Пиджаки и костюмы"),
        ("офис", "Брюки"),
        ("палаццо", "Брюки"),
        ("штаны", "Брюки"),
        ("брюки", "Брюки"),
        ("свитшот", "Толстовки и свитшоты"),
        ("худи", "Толстовки и свитшоты"),
        ("футер", "Спортивные костюмы"),
        ("костюм", "Спортивные костюмы"),
        ("размер", "Спортивные костюмы"),
        ("мерк", "Спортивные костюмы"),
        ("пошив", "Спортивные костюмы"),
    )
    cat = next((c for kw, c in rules if kw in text), "Спортивные костюмы")
    cands = [p for p in products if cat in p.get("category_path", "")]
    if len(cands) < limit:
        cands += [
            p
            for p in products
            if "Спортивные костюмы" in p.get("category_path", "") and p not in cands
        ]
    if not cands:
        cands = list(products)
    offset = int(hashlib.md5(a["slug"].encode()).hexdigest(), 16) % len(cands)
    picked = [cands[(offset + i) % len(cands)] for i in range(min(limit, len(cands)))]
    items = "".join(
        f'<li><a href="../product/{p["id"]}">{esc(p["title"])} →</a></li>'
        for p in picked
    )
    return (
        '\n      <section class="post-related">\n'
        '        <h2 class="post-h2">Товары по теме</h2>\n'
        f'        <ul class="post-list">{items}</ul>\n'
        "      </section>"
    )


def related_articles_html(a, all_articles, limit=3):
    """Ссылки на другие статьи блога (по общим тегам) — внутренняя перелинковка."""
    tags = set(a.get("tags", []))
    scored = []
    for other in all_articles:
        if other["slug"] == a["slug"]:
            continue
        common = tags & set(other.get("tags", []))
        if common:
            scored.append((len(common), other))
    scored.sort(key=lambda x: (-x[0], x[1]["date"]), reverse=False)
    scored.sort(key=lambda x: x[1]["date"], reverse=True)
    picked = [o for _, o in scored][:limit]
    if not picked:
        return ""
    items = "".join(
        f'<li><a href="{o["slug"]}">{esc(o["title"])} →</a></li>' for o in picked
    )
    return (
        '\n      <section class="post-related">\n'
        '        <h2 class="post-h2">Читайте также</h2>\n'
        f'        <ul class="post-list">{items}</ul>\n'
        "      </section>"
    )


def article_page(a, all_articles=None, products=None):
    url = site(f"blog/{a['slug']}")
    faq = ""
    if a.get("faq"):
        items = "".join(
            f'<div class="faq-item"><h3 class="faq-q">{esc(q["q"])}</h3>'
            f'<p class="faq-a">{esc(q["a"])}</p></div>'
            for q in a["faq"]
        )
        faq = f'<div class="faq">{items}</div>'

    tags = " · ".join(esc(t) for t in a.get("tags", []))
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(page_title(a.get("seo_title") or a["title"]))}</title>
  <meta name="description" content="{esc(a["description"])}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{esc(url)}">

  <meta property="og:type" content="article">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:locale" content="ru_RU">
  <meta property="og:title" content="{esc(a["title"])}">
  <meta property="og:description" content="{esc(a["description"])}">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site(a.get("image", "images/og.jpg")))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/blog/%s.jpg?v=2" % a["slug"]))}">
  <meta property="article:published_time" content="{a["date"]}">
  <meta property="article:section" content="{esc(tags)}">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(a["title"])}">
  <meta name="twitter:description" content="{esc(a["description"])}">
  <meta name="twitter:image" content="{esc(site(a.get("image", "images/og.jpg")))}">

  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="manifest" href="../site.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="{BRAND_NAME} — блог" href="../rss.xml">
  <link rel="stylesheet" href="../css/style.css?v=46">
  <script type="application/ld+json">{article_jsonld(a, url)}</script>
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <a class="nav-logo" href="../">{BRAND_NAME}</a>
    {NAV}
  </header>

  <main class="pdp-main post" id="main">
    <nav class="crumbs">
      <a href="../">Главная</a>
      <span>/</span>
      <a href="/blog/">Блог</a>
      <span>/</span>
      <span class="crumbs-now">{esc(a["title"])}</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">{esc(a["title"])}</h1>
      <p class="post-meta">{tags} · <time datetime="{a["date"]}">{a["date"]}</time></p>
      {body_html(a["body"])}
      {faq}
      {related_products_html(a, products or [])}
      {related_articles_html(a, all_articles or [])}
      <p class="note"><a href="../#catalog">Перейти в каталог →</a></p>
    </article>
  </main>

{FOOTER.format(brand=BRAND_NAME)}

  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/ui.js?v=4"></script>
  <script src="../js/nav.js?v=1"></script>
</body>
</html>
"""


def blog_index(articles):
    url = site("blog/")
    items = []
    for a in articles:
        tags = ", ".join(a.get("tags", []))
        items.append(f"""
        <article class="post-card">
          <h2 class="post-card-t"><a href="{a["slug"]}">{esc(a["title"])}</a></h2>
          <p class="post-card-d">{esc(a["description"])}</p>
          <p class="post-meta">{esc(tags)} · <time datetime="{a["date"]}">{a["date"]}</time></p>
        </article>""")
    schema = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": f"Блог {BRAND_NAME}",
        "url": url,
        "description": "Статьи о размерах, материалах, уходе и индивидуальном пошиве.",
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": a["title"],
                "url": site(f"blog/{a['slug']}"),
                "datePublished": a["date"],
                "description": a["description"],
            }
            for a in articles
        ],
    }
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Блог о размерах, материалах и пошиве | {BRAND_NAME}</title>
  <meta name="description" content="Статьи KRISTINAYARS: как выбрать размер, чем отличается футер 3-нитка, как ухаживать за одеждой и как проходит индивидуальный пошив по меркам.">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">

  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:title" content="Блог KRISTINAYARS">
  <meta property="og:description" content="Размеры, материалы, уход и индивидуальный пошив — простым языком.">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">

  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="manifest" href="../site.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="{BRAND_NAME} — блог" href="../rss.xml">
  <link rel="stylesheet" href="../css/style.css?v=46">
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <a class="nav-logo" href="../">{BRAND_NAME}</a>
    {NAV}
  </header>

  <main class="pdp-main post" id="main">
    <nav class="crumbs">
      <a href="../">Главная</a>
      <span>/</span>
      <span class="crumbs-now">Блог</span>
    </nav>

    <h1 class="pdp-name">Блог</h1>
    <p class="about-text">Размеры, материалы, уход за вещами и индивидуальный пошив — коротко и по делу.</p>
    <div class="post-list-cards">{"".join(items)}</div>
  </main>

{FOOTER.format(brand=BRAND_NAME)}

  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/ui.js?v=4"></script>
  <script src="../js/nav.js?v=1"></script>
</body>
</html>
"""


MATERIALS = {
    "title": "Материалы одежды KRISTINAYARS: футер, хлопок, шерпа и шерсть",
    "description": "Разбираем материалы бренда: футер 3-нитка, хлопок, шерпа и шерсть — характеристики, с чем носить и как ухаживать.",
    "blocks": [
        ("h2", "Футер 3-нитка"),
        (
            "p",
            "Основа спортивной линейки: 65% хлопок и 35% полиэстер, плотное переплетение в три нити. Держит форму, не скатывается, подходит для города, офиса и зала.",
        ),
        ("h2", "Хлопок"),
        (
            "p",
            "Футболки выполнены из хлопка 95% с добавлением эластана — ткань дышит, но не растягивается. Наша классика для базового гардероба.",
        ),
        ("h2", "Шерпа и флис"),
        (
            "p",
            "Верх демисезонной куртки — шерпа (100% полиэстер) с флисовой подкладкой и синтепоном. Держит тепло, не намокает и сохраняет форму.",
        ),
        ("h2", "Шерсть и шёлк"),
        (
            "p",
            "Пальто, жакеты и брюки из шерсти и шерстяной смеси, подкладка — вискоза или шёлк. Такие вещи шьём по индивидуальным меркам.",
        ),
        ("link", ("Посмотреть коллекцию", "/category/suits")),
    ],
}

SIZES = {
    "title": "Таблица размеров и мерки: как снять и подобрать",
    "description": "Как правильно снять мерки, как пользоваться размерной сеткой KRISTINAYARS 38–58 и что делать, если вы между двумя размерами.",
    "blocks": [
        ("h2", "Мерки, которые нужны"),
        (
            "ul",
            [
                "Обхват груди — по самым выступающим точкам.",
                "Обхват талии — по самому узкому месту.",
                "Обхват бёдер — по самым выступающим точкам ягодиц.",
            ],
        ),
        ("h2", "Рост и длина"),
        (
            "p",
            "Рост указывает, какая длина изделия вам подойдёт: при росте ниже 164 см обычно подходит меньший размер, выше — больший. В карточке каждой модели указаны рост и размер модели на фото.",
        ),
        ("h2", "Если между двумя размерами"),
        (
            "p",
            "Смотрите на посадку: у свитшота и худи важна грудь, у штанов — бёдра и длина. Сомневаетесь — напишите нам с ростом и привычным размером, подскажем.",
        ),
        ("h2", "Индивидуальный пошив"),
        (
            "p",
            "Если ни один размер не подходит, мы сшьём вещь по вашим меркам: обхват груди, талии и бёдер плюс рост. Доплата — 2 000 ₽ к стоимости изделия.",
        ),
        ("link", "Все размеры в карточках товаров", "/#catalog"),
    ],
}


def landing_page(cfg, slug, extra_schema=None):
    url = site(slug)
    blocks = []
    for item in cfg["blocks"]:
        t, x = item[0], item[1]
        if t == "h2":
            blocks.append(f'<h2 class="post-h2">{esc(x)}</h2>')
        elif t == "p":
            blocks.append(f'<p class="post-p">{esc(x)}</p>')
        elif t == "ul":
            items = "".join(f"<li>{esc(i)}</li>" for i in x)
            blocks.append(f'<ul class="post-list">{items}</ul>')
        elif t == "link":
            label, href = (x, item[2]) if len(item) > 2 else x
            blocks.append(
                f'<p class="post-p"><a class="post-link" href="{esc(href)}">{esc(label)} →</a></p>'
            )
    schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": cfg["title"],
        "description": cfg["description"],
        "url": url,
        "inLanguage": "ru-RU",
    }
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(page_title(cfg["title"]))}</title>
  <meta name="description" content="{esc(cfg["description"])}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:title" content="{esc(cfg["title"])}">
  <meta property="og:description" content="{esc(cfg["description"])}">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="images/favicon.png">
  <link rel="apple-touch-icon" href="images/apple-touch-icon.png">
  <link rel="manifest" href="site.webmanifest">
  <link rel="stylesheet" href="css/style.css?v=46">
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <a class="nav-logo" href="/">{BRAND_NAME}</a>
    <nav class="nav-links">
      <a href="/#catalog">Каталог</a>
      <a href="/faq">Вопросы</a>
      <a href="/blog/">Блог</a>
      <a href="/#about">О бренде</a>
      <a href="/#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main post" id="main">
    <nav class="crumbs">
      <a href="/">Главная</a>
      <span>/</span>
      <span class="crumbs-now">{esc(cfg["title"].split(":")[0])}</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">{esc(cfg["title"])}</h1>
      {"".join(blocks)}
      <p class="note"><a href="/#catalog">Перейти в каталог →</a></p>
    </article>
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> ·
       <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> · <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
<p class="footer-links">
      <a href="/#catalog">Каталог</a> ·
      <a href="/blog/">Блог</a> ·
      <a href="/faq">Вопросы и ответы</a> ·
      <a href="sitemap.xml">Карта сайта</a>
    </p>
  </footer>

  <script src="js/brand.js?v=2"></script>
  <script src="js/analytics.js?v=7"></script>
  <script src="js/ui.js?v=4"></script>
  <script src="js/nav.js?v=1"></script>
</body>
</html>
"""


def pin_image_for_article(a, products_by_id):
    """Фото 2:3 (1000×1500) для Pinterest/RSS. Возвращает (rel_path, size_bytes)."""
    product = products_by_id.get(RSS_COVERS.get(a["slug"]))
    candidates = []
    if product and product.get("photos"):
        candidates.extend(product["photos"])
    own = a.get("image", "images/og.jpg")
    # Универсальная обложка og.jpg горизонтальная (1200×630) — для пина 2:3
    # плохой кроп. Для статей без товарного/своего фото берём мобильную обложку.
    if own == "images/og.jpg":
        candidates.append("images/cover-mobile.jpg")
    else:
        candidates.append(own)
    candidates.append("images/cover-mobile.jpg")
    candidates.append("images/og.jpg")

    src = None
    for image in candidates:
        path = ROOT / image
        if path.exists():
            src = path
            break
    if not src:
        return None, 0

    PIN_BLOG_DIR.mkdir(parents=True, exist_ok=True)
    dst = PIN_BLOG_DIR / f"{a['slug']}.jpg"
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        try:
            im = Image.open(src).convert("RGB")
            im = ImageOps.fit(
                im, (PIN_W, PIN_H), method=Image.LANCZOS, centering=(0.5, 0.5)
            )
            im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
        except Exception:
            return None, 0
    return dst.relative_to(ROOT).as_posix(), dst.stat().st_size


def rss(articles, products):
    """Лента для Дзена и Pinterest: RSS 2.0, картинка 2:3 (1000×1500)."""
    tz = timezone(timedelta(hours=3))
    now_dt = datetime.now(tz)
    now = format_datetime(now_dt)
    products_by_id = {p["id"]: p for p in products}

    def absolute_link(href):
        if href.startswith(("http://", "https://", "mailto:", "#")):
            return href
        while href.startswith("../"):
            href = href[3:]
        return site(href)

    items = []
    # Дзен считает актуальными материалы за 2–3 последних дня, поэтому
    # свежие публикации должны идти первыми, а не в порядке создания.
    for a in sorted(articles, key=lambda x: x["date"], reverse=True):
        url = site(f"blog/{a['slug']}")
        pub_dt = datetime.strptime(a["date"], "%Y-%m-%d").replace(hour=12, tzinfo=tz)
        pub = format_datetime(min(pub_dt, now_dt))
        # Дзен понимает только набор тегов из справки: убираем классы и
        # делает все ссылки абсолютными.
        content = re.sub(r' class="[^"]*"', "", body_html(a.get("body", [])))
        content = re.sub(
            r'href="([^"]+)"',
            lambda m: f'href="{absolute_link(m.group(1))}"',
            content,
        )
        content += f'<p><a href="{url}">Читать полностью</a></p>'

        image, length = pin_image_for_article(a, products_by_id)
        if image:
            img_url = site(image)
            alt = html.escape(a["title"], quote=True)
            media = (
                f'<figure><img src="{img_url}" alt="{alt}">'
                f"<figcaption>{html.escape(a['title'])}</figcaption></figure>"
            )
            content = content.replace("</p>", "</p>\n" + media, 1)
            image_tags = (
                f'\n      <enclosure url="{img_url}" '
                f'length="{length}" type="image/jpeg" />'
                f'\n      <media:content url="{img_url}" medium="image" '
                f'type="image/jpeg" width="{PIN_W}" height="{PIN_H}" />'
                f"\n      <image>{img_url}</image>"
            )
        else:
            image_tags = ""

        # Дзен ожидает HTML в CDATA, а не экранированный HTML.
        cdata = content.replace("]]>", "]]]]><![CDATA[>")
        items.append(f"""    <item>
      <title>{html.escape(a["title"])}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <description>{html.escape(a["description"], quote=False)}</description>
      <pubDate>{pub}</pubDate>
      <category>format-article</category>
      <category>index</category>
      <media:rating scheme="urn:simple">nonadult</media:rating>{image_tags}
      <content:encoded><![CDATA[{cdata}]]></content:encoded>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{BRAND_NAME} — блог</title>
    <link>{site("blog/")}</link>
    <description>Статьи о размерах, материалах, уходе и индивидуальном пошиве одежды.</description>
    <language>ru</language>
    <lastBuildDate>{now}</lastBuildDate>
    <atom:link href="{site("rss.xml")}" rel="self" type="application/rss+xml" />
{chr(10).join(items)}
  </channel>
</rss>
"""


def main():
    data = json.loads((ROOT / "data" / "articles.json").read_text(encoding="utf-8"))
    articles = sorted(data["articles"], key=lambda a: a["date"], reverse=True)
    products = json.loads((ROOT / "data" / "vk-items.json").read_text(encoding="utf-8"))

    blog_dir = ROOT / "blog"
    blog_dir.mkdir(exist_ok=True)
    for a in articles:
        (blog_dir / f"{a['slug']}.html").write_text(
            article_page(a, articles, products), encoding="utf-8"
        )
    (blog_dir / "index.html").write_text(blog_index(articles), encoding="utf-8")

    (ROOT / "materials.html").write_text(
        landing_page(MATERIALS, "materials"), encoding="utf-8"
    )
    (ROOT / "sizes.html").write_text(landing_page(SIZES, "sizes"), encoding="utf-8")

    (ROOT / "rss.xml").write_text(rss(articles, products), encoding="utf-8")

    print(f"Статей: {len(articles)} → {blog_dir}")
    print("Посадочные страницы: materials.html, sizes.html")
    print("RSS → rss.xml")


if __name__ == "__main__":
    main()
