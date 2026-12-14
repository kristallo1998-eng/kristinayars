#!/usr/bin/env python3
"""SEO-страницы: категории, FAQ, 404, манифест, sitemap.xml и robots.txt.

    python3 tools/build_seo.py

Категории нужны для длинных запросов («спортивный костюм купить спб»),
FAQ — для расширенных сниппетов и вопросов пользователей.
"""

import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import CATS, COLORS, ROOT, build_products, image_size, load_items  # noqa: E402

BULLET = "•"


def read_site_url():
    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    return m.group(1) if m else "https://kristinayars.ru"


SITE_URL = read_site_url()
BRAND_NAME = "KRISTINAYARS"
GENDER_LABEL = {"f": "Женское", "m": "Мужское", "u": "Унисекс"}


def site(path=""):
    return SITE_URL.rstrip("/") + "/" + str(path).lstrip("/")


def esc(s):
    return html.escape(str(s), quote=True)


def money(n):
    """Цена с неразрывным пробелом: 13 300 ₽."""
    return f"{int(n):,}".replace(",", "\u00a0") + " ₽"


def plural(n, one, few, many):
    """Согласование существительного с числом: 2 модели, 15 моделей."""
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} {one}"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} {few}"
    return f"{n} {many}"


# ---------------------------------------------------------------- категории

CAT_TEXT = {
    "suits": (
        "Спортивные костюмы",
        "костюмы из футера, худи со штанами, укороченные свитшоты",
    ),
    "hoodies": (
        "Худи и свитшоты",
        "худи оверсайз, свитшоты из футера-пенье, модели с лампасами",
    ),
    "pants": ("Спортивные штаны", "джоггеры и штаны в пол из мягкого футера"),
    "outer": ("Верхняя одежда", "куртки, пальто и жакеты для межсезонья"),
    "classic": ("Классика: жакеты, брюки, юбки", "жакеты, брюки и юбки ручной работы"),
    "tees": ("Футболки", "хлопковые футболки прямого кроя"),
    "acc": ("Аксессуары", "галстуки-бабочки и аксессуары"),
}

# короткая подпись категории — для title (не длиннее ~30 символов)
CAT_SHORT = {
    "classic": "Классика",
}

# Готовые title под целевые фразы Вордстата: категория = кластер запросов.
CAT_TITLE = {
    "suits": "Спортивные костюмы из футера — купить в СПб | KRISTINAYARS",
    "hoodies": "Худи оверсайз и свитшоты — купить в СПб | KRISTINAYARS",
    "pants": "Штаны палаццо и джоггеры — купить в СПб | KRISTINAYARS",
    "outer": "Пальто и куртки из шерпы — купить в СПб | KRISTINAYARS",
    "classic": "Жакеты, брючные костюмы и юбки — купить | KRISTINAYARS",
    "tees": "Футболки из хлопка — купить в СПб | KRISTINAYARS",
    "acc": "Галстуки-бабочки на заказ — купить | KRISTINAYARS",
}

# Ключевые фразы под запросы: одна категория = один кластер.
# intro используется и в description (≤160 символов), и в первом абзаце страницы.
CAT_SEO = {
    "suits": (
        "Спортивные костюмы KRISTINAYARS в Санкт-Петербурге: футер-пенье, "
        "трёхниточка, укороченные свитшоты. Размеры 38–58, рост 152–190 см, пошив по меркам.",
        [
            ("kak-vybrat-razmer-kostyuma", "как выбрать размер костюма"),
            ("skolko-stoit-sportivnyy-kostyum", "сколько стоит костюм на заказ"),
        ],
    ),
    "hoodies": (
        "Худи и свитшоты KRISTINAYARS в Санкт-Петербурге: оверсайз из футера-пенье, "
        "укороченные модели. Размеры 38–58, рост 152–190 см, пошив по меркам.",
        [
            ("hudi-ili-svitshot", "худи или свитшот"),
            ("svitshot-oversayz", "свитшот оверсайз"),
        ],
    ),
    "pants": (
        "Спортивные штаны KRISTINAYARS в Санкт-Петербурге: джоггеры и штаны палаццо "
        "из футера. Размеры 38–58, рост 152–190 см, пошив по меркам.",
        [
            ("shtany-palatso", "штаны палаццо: крой и длина"),
            ("kak-vybrat-razmer", "как выбрать размер по меркам"),
        ],
    ),
    "outer": (
        "Верхняя одежда KRISTINAYARS в Санкт-Петербурге: пальто, куртки из шерпы "
        "и кожи. Размеры 38–58, рост 152–190 см, пошив по меркам.",
        [
            ("uhod-za-kozhanoy-kurtkoy", "уход за кожаной курткой"),
            ("osenniy-garderob", "осенний гардероб"),
        ],
    ),
    "classic": (
        "Классика KRISTINAYARS в Санкт-Петербурге: жакеты, брючные костюмы, юбки "
        "и брюки из шерсти. Размеры 38–58, пошив по меркам.",
        [
            ("kostyum-v-ofis", "костюм в офис"),
            ("zhaket-na-zakaz", "жакет на заказ"),
        ],
    ),
    "tees": (
        "Футболки KRISTINAYARS в Санкт-Петербурге: хлопок 95%, прямой крой, "
        "размеры 38–58 и рост 152–190 см. Пошив по меркам.",
        [
            ("kak-vybrat-razmer", "как выбрать размер"),
            ("poshiv-po-merkam", "пошив по меркам"),
        ],
    ),
    "acc": (
        "Аксессуары KRISTINAYARS в Санкт-Петербурге: галстуки-бабочки ручной работы. "
        "Самовывоз в Парголово или доставка по России.",
        [
            ("poshiv-po-merkam", "индивидуальный пошив"),
            ("kostyum-v-ofis", "аксессуары к костюму"),
        ],
    ),
}


def category_page(cat, products):
    title_label, lead = CAT_TEXT.get(cat, (CATS[cat], ""))
    intro, guides = CAT_SEO.get(cat, (CAT_TEXT.get(cat, (CATS[cat], ""))[0], []))
    prices = [p["price"] for p in products] or [0]
    short = CAT_SHORT.get(cat, title_label)
    title = CAT_TITLE.get(cat) or f"{short} — купить в Санкт-Петербурге | {BRAND_NAME}"
    desc = intro
    if len(desc) > 160:
        cut = desc[:160]
        if " " in cut:
            cut = cut[: cut.rfind(" ")]
        desc = cut.rstrip(" ,.;—-–")
    url = site(f"category/{cat}")
    guide_links = " · ".join(
        f'<a href="../blog/{slug}">{esc(label)} →</a>' for slug, label in guides
    )

    cards = []
    for p in products:
        photo = p["photos"][0] if p["photos"] else ""
        thumb = photo.replace(".jpg", "_t.jpg") if photo else ""
        w, h = image_size(thumb) if photo else (400, 480)
        ph = COLORS.get(p["colors"][0], {}).get("hex", "#565448")
        img = (
            f'<picture><source srcset="../{photo.replace(".jpg", "_t.webp")}" type="image/webp">'
            + f'<img src="../{thumb}" alt="{esc(p["name"])} — {esc(title_label)}" width="{w}" height="{h}" loading="lazy" decoding="async"></picture>'
            if photo
            else ""
        )
        cards.append(f"""
        <article class="pcard">
          <a class="pcard-img" href="../product/{p["id"]}" data-ph="{ph}">{img}</a>
          <div class="pcard-info">
            <div class="pcard-cat">{esc(CATS[p["cat"]])} · {GENDER_LABEL.get(p["gender"], "Унисекс")}</div>
            <div class="pcard-name"><a href="../product/{p["id"]}">{esc(p["name"])}</a></div>
            <div class="pcard-bottom">
              <span class="pcard-price">{money(p["price"])}</span>
            </div>
            <a class="pcard-more" href="../product/{p["id"]}">Подробнее →</a>
          </div>
        </article>""")

    others = " · ".join(f'<a href="{c}">{esc(CATS[c])}</a>' for c in CATS if c != cat)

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
                "about": {"@type": "ItemList", "numberOfItems": len(products)},
            },
            {
                "@type": "ItemList",
                "name": title_label,
                "numberOfItems": len(products),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i,
                        "url": site(f"product/{p['id']}"),
                        "name": p["name"],
                    }
                    for i, p in enumerate(products, 1)
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Каталог",
                        "item": site("#catalog"),
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": title_label,
                        "item": url,
                    },
                ],
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{esc(url)}">

  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:locale" content="ru_RU">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(desc)}">
  <meta name="twitter:image" content="{esc(site("images/cover.jpg"))}">

  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="manifest" href="../site.webmanifest">
  <link rel="stylesheet" href="../css/style.css?v=46">
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <a class="nav-logo" href="../">{BRAND_NAME}</a>
    <nav class="nav-links">
      <a href="../#catalog">Каталог</a>
      <a href="../faq">Вопросы</a>
      <a href="../blog/">Блог</a>
      <a href="../#delivery">Доставка</a>
      <a href="../#returns">Возврат</a>
      <a href="../#about">О бренде</a>
      <a href="../#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main" id="main">
    <nav class="crumbs">
      <a href="../#catalog">Каталог</a>
      <span>/</span>
      <span class="crumbs-now">{esc(title_label)}</span>
    </nav>

    <h1 class="pdp-name">{esc(title_label)} — купить в Санкт-Петербурге</h1>
    <p class="about-text">{esc(intro)} {plural(len(products), "модель", "модели", "моделей")}
      в каталоге, цены от {money(min(prices))}. {esc(lead.capitalize())}.</p>
    <p class="note">Индивидуальный пошив по вашим меркам — +2 000 ₽. Изготовление 2–3 дня,
      доставка СДЭК, Почта России или Яндекс Доставка, самовывоз в Парголово.</p>
    <p class="note">Полезное: {guide_links}</p>

    <div class="grid seo-grid">{"".join(cards)}</div>

    <p class="note">Другие категории: {others}</p>
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> ·
       <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> · <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
    <p class="footer-links">
      <a href="../#catalog">Каталог</a> ·
      <a href="../blog/">Блог</a> ·
      <a href="../faq">Вопросы и ответы</a> ·
      <a href="../sitemap.xml">Карта сайта</a>
    </p>
  </footer>

  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/data.js?v=13"></script>
  <script src="../js/cart.js?v=7"></script>
  <script src="../js/ui.js?v=4"></script>
  <script src="../js/nav.js?v=1"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- FAQ

FAQ = [
    (
        "Как купить одежду KRISTINAYARS",
        "Выберите модель в каталоге или в маркете VK, затем напишите нам в VK, Telegram или боту. "
        "Укажите модель, цвет, размер и свой рост — мы подтвердим наличие, пришлём ссылку на оплату "
        "и сообщим срок изготовления (2–3 дня).",
    ),
    (
        "Какие способы оплаты",
        "VK Pay, СБП по QR-коду (Т-Банк или Сбер) и перевод по номеру телефона. "
        "Мы работаем как самозанятые — чек высылаем по запросу.",
    ),
    (
        "Сколько стоит доставка",
        "СДЭК, Почта России и Яндекс Доставка — 500 ₽ по России, эта сумма добавляется к заказу. "
        "Яндекс-курьер по Санкт-Петербургу и Ленинградской области — оплачивается отдельно покупателем. "
        "Самовывоз в Санкт-Петербурге (пос. Парголово, ул. Тихоокеанская, д. 1 к. 2) — бесплатно. "
        "Адрес доставки указывается при оформлении заказа: это может быть ваш адрес или адрес пункта выдачи, "
        "где вы планируете получить заказ.",
    ),
    (
        "Делаете ли вы пошив по индивидуальным меркам",
        "Да. Индивидуальный пошив по вашим меркам стоит +2 000 ₽ к цене изделия. "
        "Пришлите обхват груди, талии и бёдер в сообщении — сошьём по вашим меркам. "
        "Размерный ряд 38–58, рост 152–190 см.",
    ),
    (
        "Как подобрать размер",
        "В карточке каждого товара есть таблица размеров с обхватом груди, талии и бёдер. "
        "Модель на фото имеет рост 164 см и размер 46 — ориентируйтесь на эти параметры. "
        "Не уверены — напишите нам с ростом и обычным размером, подскажем.",
    ),
    (
        "Сколько занимает изготовление",
        "2–3 дня после подтверждения заказа и оплаты, после подтверждения заказа. "
        "Готовые модели отправляем в день заказа.",
    ),
    (
        "Можно ли вернуть или обменять товар",
        "Вернуть или обменять товар надлежащего качества можно в течение 7 дней с момента получения, "
        "если он не был в использовании, сохранил упаковку, бирки и ярлыки. Напишите на "
        "kristinayars@bk.ru — согласуем возврат или обмен. Деньги возвращаются на ту же карту, которой "
        "была оплата, за вычетом стоимости обратной отправки. Изделия, сшитые по индивидуальным меркам, "
        "возврату и обмену не подлежат.",
    ),
    (
        "Как ухаживать за изделиями",
        "Спортивные модели выполнены из футера 3-нитка (65% хлопок, 35% полиэстер). "
        "Стирайте при 30–40° мягкими средствами и не сушите на солнце — так изделие прослужит дольше.",
    ),
    (
        "Где можно посмотреть вещь перед покупкой",
        "Самовывоз в Санкт-Петербурге: пос. Парголово, ул. Тихоокеанская, д. 1 к. 2. "
        "Напишите заранее, чтобы нужную модель подготовили к вашему приезду.",
    ),
    (
        "Есть ли скидка за повторный заказ",
        "Да, накопительная скидка начисляется по номеру телефона заказчика: от 25 000 ₽ — 5%, "
        "от 50 000 ₽ — 10%, от 100 000 ₽ — 15%. Скидка сохраняется, если между заказами прошло не больше года; "
        "при перерыве больше 12 месяцев накопительный счёт обнуляется. Отдельно действует промокод KRIST — "
        "скидка 15%: применить его можно один раз в год, только 13 января (день рождения создательницы бренда) "
        "на заказы, оформленные и оплаченные в течение этого дня.",
    ),
]


def faq_page():
    url = site("faq")
    title = f"Вопросы и ответы — доставка, оплата, размеры | {BRAND_NAME}"
    desc = (
        "Ответы на частые вопросы о покупке одежды KRISTINAYARS: как купить, способы оплаты, "
        "доставки, индивидуальный пошив по меркам, подбор размера, возврат и уход."
    )
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in FAQ
                ],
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
                        "name": "Вопросы и ответы",
                        "item": url,
                    },
                ],
            },
        ],
    }
    items = "".join(
        f'<div class="faq-item"><h2 class="faq-q">{esc(q)}</h2>'
        f'<p class="faq-a">{esc(a)}</p></div>'
        for q, a in FAQ
    )
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">

  <meta property="og:type" content="article">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:locale" content="ru_RU">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(desc)}">
  <meta name="twitter:image" content="{esc(site("images/cover.jpg"))}">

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
      <a href="/#how">Как купить</a>
      <a href="/#delivery">Доставка</a>
      <a href="/#about">О бренде</a>
      <a href="/#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main" id="main">
    <nav class="crumbs">
      <a href="/">Главная</a>
      <span>/</span>
      <span class="crumbs-now">Вопросы и ответы</span>
    </nav>

    <h1 class="pdp-name">Вопросы и ответы</h1>
    <p class="about-text">Всё о покупке: оплата, доставка, размеры, индивидуальный пошив и возврат.</p>

    <div class="faq">{items}</div>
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


# ---------------------------------------------------------------- 404


def not_found_page(products):
    url = site("404")
    title = f"Страница не найдена — {BRAND_NAME}"
    cats = " · ".join(f'<a href="/category/{c}">{esc(CATS[c])}</a>' for c in CATS)

    cat_cards = "".join(
        f'<a class="nf-cat" href="/category/{c}">'
        f'<span class="nf-cat-name">{esc(CATS[c])}</span>'
        f'<span class="nf-cat-count">{plural(sum(1 for p in products if p["cat"] == c), "модель", "модели", "моделей")}</span>'
        f"</a>"
        for c in CATS
    )

    top = sorted(products, key=lambda p: p["price"], reverse=True)[:4]
    prod_cards = ""
    for p in top:
        photo = p["photos"][0] if p["photos"] else ""
        thumb = photo.replace(".jpg", "_t.jpg") if photo else ""
        w, h = image_size(thumb) if photo else (400, 480)
        ph = COLORS.get(p["colors"][0], {}).get("hex", "#565448")
        img = (
            f'<picture><source srcset="/{photo.replace(".jpg", "_t.webp")}" type="image/webp">'
            + f'<img src="/{thumb}" alt="{esc(p["name"])}" width="{w}" height="{h}" loading="lazy" decoding="async"></picture>'
            if photo
            else ""
        )
        prod_cards += f"""
        <article class="pcard">
          <a class="pcard-img" href="/product/{p["id"]}" data-ph="{ph}">{img}</a>
          <div class="pcard-info">
            <div class="pcard-cat">{esc(CATS[p["cat"]])}</div>
            <div class="pcard-name"><a href="/product/{p["id"]}">{esc(p["name"])}</a></div>
            <div class="pcard-bottom">
              <span class="pcard-price">{money(p["price"])}</span>
            </div>
            <a class="pcard-more" href="/product/{p["id"]}">Подробнее →</a>
          </div>
        </article>"""

    nav = [
        ("Каталог", "/#catalog"),
        ("Как купить", "/#how"),
        ("Доставка", "/#delivery"),
        ("Возврат", "/#returns"),
        ("Бонусы", "/#bonus"),
        ("Вопросы", "/#faq"),
        ("Блог", "/blog/"),
        ("Уход", "/#care"),
        ("О бренде", "/#about"),
        ("Контакты", "/#contacts"),
    ]
    nav_html = "\n      ".join(f'<a href="{h}">{t}</a>' for t, h in nav)

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="Страница не найдена. Загляните в каталог KRISTINAYARS — спортивные костюмы, худи, верхняя одежда и классика, или напишите нам.">
  <meta name="robots" content="noindex, follow">
  <meta name="theme-color" content="#2E2D2B">
  <link rel="canonical" href="{esc(url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND_NAME}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="Страница не найдена. Загляните в каталог KRISTINAYARS — спортивные костюмы, худи, верхняя одежда и классика, или напишите нам.">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="Страница не найдена. Вернитесь в каталог KRISTINAYARS или напишите нам.">
  <meta name="twitter:image" content="{esc(site("images/og.jpg"))}">
  <link rel="icon" href="/images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="/images/favicon.png">
  <link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="stylesheet" href="/css/style.css?v=46">
</head>
<body class="nf-page">
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <a class="nav-logo" href="/">{BRAND_NAME}</a>
    <nav class="nav-links">
      {nav_html}
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main" id="main">
    <section class="nf-hero">
      <div class="nf-code">4<span>0</span>4</div>
      <h1 class="pdp-name">Страница не найдена</h1>
      <p class="about-text">Такой страницы нет — возможно, ссылка устарела или в адресе опечатка.
        Поищите нужную модель в каталоге или напишите нам — поможем подобрать.</p>
      <form class="nf-search" action="/" method="get" role="search">
        <input type="search" name="q" placeholder="Поиск по каталогу…" aria-label="Поиск по каталогу">
        <button class="btn" type="submit">Найти</button>
      </form>
      <div class="modal-actions">
        <a class="btn" href="/#catalog">В каталог</a>
        <a class="btn btn-outline" href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">Написать в VK</a>
      </div>
    </section>

    <section class="nf-block">
      <h2 class="post-h2">Популярные категории</h2>
      <div class="nf-cats">{cat_cards}</div>
    </section>

    <section class="nf-block">
      <h2 class="post-h2">Популярные товары</h2>
      <div class="grid">{prod_cards}</div>
    </section>

    <p class="note">Не нашли нужное? Напишите в <a href="https://vk.com/kristinayars">VK</a>
      или <a href="https://t.me/KRISTINAYARS_bot">Telegram</a> — подберём модель и расскажем о наличии.
      Все категории: {cats}</p>
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> ·
       <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> ·
       <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
    <p class="footer-links">
      <a href="/#catalog">Каталог</a> ·
      <a href="/blog/">Блог</a> ·
      <a href="/faq">Вопросы и ответы</a> ·
      <a href="/sitemap.xml">Карта сайта</a>
    </p>
  </footer>

  <script src="/js/analytics.js?v=7"></script>
  <script src="/js/ui.js?v=4"></script>
  <script src="/js/nav.js?v=1"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- main


def patch_index(cats):
    """Подставляет ссылки на категории в index.html (между маркерами)."""
    idx = ROOT / "index.html"
    s = idx.read_text(encoding="utf-8")
    links = " · ".join(f'<a href="category/{c}">{esc(CATS[c])}</a>' for c in cats)
    block = f"<!--CATEGORIES-->{links}<!--/CATEGORIES-->"
    new, n = re.subn(r"<!--CATEGORIES-->.*?<!--/CATEGORIES-->", block, s, flags=re.S)
    if n:
        idx.write_text(new, encoding="utf-8")
    return n


def main():
    items = load_items()
    products = build_products(items)

    cat_dir = ROOT / "category"
    cat_dir.mkdir(exist_ok=True)
    by_cat = {}
    for p in products:
        by_cat.setdefault(p["cat"], []).append(p)
    for cat, ps in by_cat.items():
        (cat_dir / f"{cat}.html").write_text(category_page(cat, ps), encoding="utf-8")

    (ROOT / "faq.html").write_text(faq_page(), encoding="utf-8")
    (ROOT / "404.html").write_text(not_found_page(products), encoding="utf-8")
    patched = patch_index(list(by_cat))

    manifest = {
        "name": f"{BRAND_NAME} — авторский пошив одежды",
        "short_name": BRAND_NAME,
        "description": "Спортивные костюмы, худи, верхняя одежда и классика. Санкт-Петербург.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#2E2D2B",
        "theme_color": "#2E2D2B",
        "lang": "ru",
        "icons": [
            {"src": "/images/favicon.png", "sizes": "512x512", "type": "image/png"},
            {
                "src": "/images/apple-touch-icon.png",
                "sizes": "512x512",
                "type": "image/png",
            },
        ],
    }
    (ROOT / "site.webmanifest").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # карта сайта: главная, категории, faq, товары + картинки товаров
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [(site(""), now, "weekly", "1.0")]
    for cat in by_cat:
        urls.append((site(f"category/{cat}"), now, "weekly", "0.9"))
    urls.append((site("faq"), now, "monthly", "0.7"))
    urls.append((site("materials"), now, "monthly", "0.7"))
    urls.append((site("sizes"), now, "monthly", "0.7"))
    urls.append((site("offer/"), now, "monthly", "0.4"))
    urls.append((site("delivery/"), now, "monthly", "0.6"))
    urls.append((site("returns/"), now, "monthly", "0.5"))
    urls.append((site("warranty/"), now, "monthly", "0.5"))
    urls.append((site("privacy/"), now, "yearly", "0.3"))
    urls.append((site("personal-data/"), now, "yearly", "0.3"))
    urls.append((site("order/"), now, "monthly", "0.6"))
    urls.append((site("blog/"), now, "weekly", "0.8"))
    articles_file = ROOT / "data" / "articles.json"
    if articles_file.exists():
        arts = json.loads(articles_file.read_text(encoding="utf-8")).get("articles", [])
        for a in arts:
            urls.append(
                (
                    site(f"blog/{a['slug']}"),
                    a.get("updated", a["date"]),
                    "monthly",
                    "0.7",
                )
            )
    for p in products:
        urls.append((site(f"product/{p['id']}"), now, "monthly", "0.8"))

    sitemap = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    img_by_url = {site(f"product/{p['id']}"): p for p in products}
    for u, lastmod, freq, prio in urls:
        p = img_by_url.get(u)
        images = ""
        if p and p["photos"]:
            photos = p["photos"]
            loc = site(photos[0])
            title = esc(p["name"])
            # подпись — первая содержательная строка описания (без служебных заголовков)
            lines = [
                ln.strip(" •-")
                for ln in p.get("desc", "").split("\n")
                if ln.strip(" •-")
                and not ln.strip(" •-")
                .lower()
                .startswith(("детали", "состав ткани", "о модели", "размер на модели"))
            ]
            caption = esc((lines[0][:150] if lines else p["name"]))
            images = (
                "<image:image>"
                f"<image:loc>{esc(loc)}</image:loc>"
                f"<image:title>{title}</image:title>"
                f"<image:caption>{caption}</image:caption>"
                "</image:image>"
            )
            # дополнительные фото — Google/Yandex учитывают весь набор
            for extra in photos[1:3]:
                images += (
                    "<image:image>"
                    f"<image:loc>{esc(site(extra))}</image:loc>"
                    f"<image:title>{title}</image:title>"
                    "</image:image>"
                )
        sitemap.append(
            f"  <url><loc>{esc(u)}</loc><lastmod>{lastmod}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{prio}</priority>{images}</url>"
        )
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    (ROOT / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        "Allow: /rss.xml\n"
        "Allow: /blog/\n"
        "Disallow: /404.html\n"
        "Clean-param: utm_source&utm_medium&utm_campaign&utm_term&utm_content&yclid&gclid&fbclid\n"
        f"Host: {SITE_URL.rstrip('/').replace('https://', '').replace('http://', '')}\n"
        f"Sitemap: {site('sitemap.xml')}\n",
        encoding="utf-8",
    )

    print(f"Категорий: {len(by_cat)} → {cat_dir}")
    print("FAQ → faq.html, 404 → 404.html, манифест → site.webmanifest")
    print(
        f"Ссылки на категории в index.html: {'подставлены' if patched else 'не найдены маркеры'}"
    )
    print(f"Карта сайта: {len(urls)} URL → sitemap.xml")


if __name__ == "__main__":
    main()
