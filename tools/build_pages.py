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
GENDER_LABEL = {"f": "Женское", "m": "Мужское", "u": "Унисекс", "all": "Унисекс"}
# «Интерьер · Игрушки» — существующая подборка (collections/interior.html),
# а не отдельный каталог category/*.
CAT_LABELS = {**CATS, "interior": "Интерьер", "home": "Интерьер"}
BULLET = "\u2022"

# Категории Google Product Taxonomy для merchant listing в rich-результатах.
GPC_TAXONOMY = (
    "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt"
)
GPC_PATH = {
    "suits": "Apparel & Accessories > Clothing > Outfit Sets",
    "hoodies": "Apparel & Accessories > Clothing > Activewear",
    "pants": "Apparel & Accessories > Clothing > Pants",
    "outer": "Apparel & Accessories > Clothing > Outerwear",
    "classic": "Apparel & Accessories > Clothing > Suits",
    "tees": "Apparel & Accessories > Clothing > Shirts & Tops",
    "tops": "Apparel & Accessories > Clothing > Shirts & Tops",
    "panties": "Apparel & Accessories > Clothing > Underwear & Sleepwear > Underpants",
    "acc": "Apparel & Accessories > Clothing Accessories",
    "lacc": "Apparel & Accessories > Clothing Accessories > Gloves & Mittens",
}

# Полезные статьи по категории: точечные внутренние ссылки с карточек товара.
GUIDES = {
    "suits": [
        ("kak-vybrat-razmer-kostyuma", "Как выбрать размер спортивного костюма"),
        ("kostyum-po-rostu", "Костюм по росту: 152–190 см"),
        ("skolko-stoit-sportivnyy-kostyum", "Сколько стоит костюм на заказ"),
    ],
    "hoodies": [
        ("hudi-ili-svitshot", "Худи или свитшот: что выбрать"),
        ("svitshot-oversayz", "Свитшот оверсайз: как выбрать размер"),
        ("kak-stirat-hudi-iz-futera", "Как стирать худи из футера"),
    ],
    "pants": [
        ("shtany-palatso", "Штаны палаццо: крой и длина"),
        ("kak-vybrat-razmer", "Как выбрать размер по меркам"),
    ],
    "outer": [
        ("uhod-za-kozhanoy-kurtkoy", "Уход за кожаной курткой"),
        ("uhod-za-sheryu-i-kashemirom", "Уход за шерстью и кашемиром"),
        ("osenniy-garderob", "Осенний гардероб: что выбрать"),
    ],
    "classic": [
        ("kostyum-v-ofis", "Костюм в офис: как подобрать размер"),
        ("zhaket-na-zakaz", "Жакет на заказ: ткань и посадка"),
        ("uhod-za-sheryu-i-kashemirom", "Уход за шерстью и кашемиром"),
    ],
    "tees": [
        ("kak-vybrat-razmer", "Как выбрать размер по меркам"),
        ("futer-penye-i-diagonal", "Футер пенье и диагональ"),
    ],
    "acc": [
        ("poshiv-po-merkam", "Индивидуальный пошив по меркам"),
        ("kak-vybrat-razmer", "Как выбрать размер по меркам"),
    ],
}


def site(path=""):
    return SITE_URL.rstrip("/") + "/" + str(path).lstrip("/")


def esc(s):
    return html.escape(str(s), quote=True)


def money(n):
    """Цена с неразрывным пробелом: 13 300 ₽."""
    return f"{int(n):,}".replace(",", "\u00a0") + " ₽"


DESC_LABELS = ("Детали", "Состав ткани", "О модели", "Как выбрать размер",
               "Пожелание под крылышком", "Размеры и стоимость", "Материал")


def desc_sections(desc):
    """Описание из VK → [(подзаголовок, [пункты])].

    Пункт: строка или dict {"t": текст, "li": bool}.
    """
    out = []
    title, items = None, []
    for raw in (desc or "").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith(BULLET):
            items.append({"t": line.lstrip(BULLET).strip(), "li": True})
        elif line in DESC_LABELS:
            if title is not None or items:
                out.append((title, items))
            title, items = line, []
        else:
            items.append({"t": line, "li": False})
    if title is not None or items:
        out.append((title, items))
    return out


def _item_text(x):
    return x["t"] if isinstance(x, dict) else x


def desc_html(desc):
    """Описание: пункты по группам. Подзаголовки вынесены под цену (см. desc_nav)."""
    parts = []
    for i, (title, items) in enumerate(desc_sections(desc), start=1):
        if not items:
            continue
        lis = [x for x in items if isinstance(x, dict) and x.get("li")]
        notes = [x for x in items if not (isinstance(x, dict) and x.get("li"))]
        block = f'<div class="desc-group" id="d{i}">'
        for n in notes:
            block += f'<p class="desc-note">{esc(_item_text(n))}</p>'
        if lis:
            block += (
                '<ul class="desc-list">'
                + "".join(f"<li>{esc(_item_text(x))}</li>" for x in lis)
                + "</ul>"
            )
        block += "</div>"
        parts.append(block)
    return "".join(parts)


def desc_nav(desc):
    """Строка-якорь под ценой: Детали · Состав ткани · О модели."""
    links = [
        f'<li><a href="#d{i}">{esc(title)}</a></li>'
        for i, (title, _items) in enumerate(desc_sections(desc), start=1)
        if title
    ]
    if not links:
        return ""
    return '<ul class="pdp-trust pdp-desc-nav">' + "".join(links) + "</ul>"


def spec_strip(color_names, p=None):
    """Характеристики лентой под ценой — всегда в одном и том же месте."""
    p = p or {}
    if p.get("gift"):
        cells = [
            "Размеры 20 / 27 / 38 см",
            "Мягкий флис · синтепон",
        ]
        return (
            '<ul class="pdp-trust pdp-spec">'
            + "".join(f"<li>{esc(x)}</li>" for x in cells)
            + "</ul>"
        )
    sizes = p.get("sizes")
    cells = [
        "Размеры " + " / ".join(sizes) if sizes else "Размеры 38–58",
    ]
    if not sizes:
        cells.append("Рост 152–190 см")
    cells += [
        f"Цвет {color_names or 'уточним в сообщении'}",
        "Индивидуальный пошив +2 000 ₽",
    ]
    return (
        '<ul class="pdp-trust pdp-spec">'
        + "".join(f"<li>{esc(x)}</li>" for x in cells)
        + "</ul>"
    )


def lingerie_note(p):
    """Отдельное предупреждение об условиях возврата белья в карточке товара."""
    if not p.get("lingerie"):
        return ""
    return (
        '<p class="pdp-lingerie-note">Нижнее бельё: возврат и обмен товара надлежащего '
        "качества не производятся (п. 5 перечня, ПП РФ от 30.05.2026 № 657). "
        "Вернём или заменим, если отправим изделие не того цвета или размера, "
        "указанного в заказе, а также при производственном браке. "
        '<a href="../returns/#s7">Условия возврата →</a></p>'
    )


def schema_desc(p):
    """Описание для JSON-LD: пункты описания, а не служебный подзаголовок."""
    parts = []
    for _title, items in desc_sections(p.get("desc", "")):
        parts.extend(_item_text(x) for x in items)
    text = " · ".join(parts)
    if not text:
        text = p.get("name", "")
    return text.strip()


def material_of(p):
    """Состав ткани из описания товара (для микроразметки)."""
    desc = p.get("desc", "")
    m = re.search(r"Состав ткани[^\n]*\n([^\n]+)", desc)
    if m:
        text = m.group(1).strip(" \u2022-")
        if text:
            return text[:120]
    return None


def product_intro(p):
    """Уникальное вступление к товару: название, ткань, цвет, размеры.

    Даёт каждой карточке собственный текст по ключевым запросам
    («модель», «ткань», «цвет», «пошив по меркам»), а не только описание из VK.
    """
    material = material_of(p)
    color_names = ", ".join(
        COLORS[c]["name"].lower() for c in p["colors"] if c in COLORS
    )
    if p.get("gift"):
        return (
            f"Подарочный гусь ручной работы {BRAND_NAME.lower()} из мягкого флиса "
            "с персональным пожеланием под крылышком. Размеры: 20, 27 и 38 см; "
            "больший размер — под заказ, стоимость обсуждается отдельно."
        )
    text = f"Модель «{p['name']}» — {CATS[p['cat']].lower()} {BRAND_NAME}"
    if material:
        text += f" из ткани {material.lower()}"
    if color_names:
        text += f". Цвет: {color_names}"
    if p.get("sizes"):
        return (
            text
            + ". Размеры "
            + " / ".join(p["sizes"])
            + "; индивидуальный пошив по вашим меркам — +2 000 ₽."
        )
    return (
        text
        + ". Размерный ряд 38–58, рост 152–190 см; индивидуальный пошив "
        + "по вашим меркам — +2 000 ₽."
    )


def product_faq(p):
    """Ответы на вопросы: первый — по ткани конкретной модели, остальные общие."""
    if p.get("gift"):
        return [
            {
                "q": "Как добавить персональное пожелание?",
                "a": "Напишите текст при заказе в сообщении — поздравление, тёплые слова или забавное послание. Мы вышьем его под крылышком гуся.",
            },
            {
                "q": "Какие размеры и цены?",
                "a": "20 см — 1 300 ₽, 27 см — 1 900 ₽, 38 см — 2 500 ₽. Больший размер шьём под заказ, стоимость обсуждается отдельно.",
            },
            {
                "q": "Из чего сделан подарочный гусь?",
                "a": "Мягкий флис, наполнитель — синтепон.",
            },
            {
                "q": "Когда лучше заказывать подарок?",
                "a": "Гусь подойдёт на день рождения, 14 февраля, 8 Марта, годовщину или просто как приятный знак внимания. Уточните срок изготовления при заказе.",
            },
        ]
    material = material_of(p)
    short = p["name"].split(" — ")[0]
    about_material = {
        "q": f"Из чего сшита модель «{short}»?",
        "a": (
            f"Основная ткань — {material}. Полный состав и детали кроя приведены "
            "в описании выше. Если нужен аналог в другом цвете или размере — напишите нам."
        )
        if material
        else (
            "Состав ткани и детали кроя приведены в описании выше. "
            "Если нужен аналог в другом цвете или размере — напишите нам."
        ),
    }
    faq = [about_material]
    if p.get("lingerie"):
        faq.append(
            {
                "q": "Можно ли вернуть нижнее бельё?",
                "a": (
                    "Возврат и обмен товара надлежащего качества не производятся "
                    "(п. 5 перечня, утв. ПП РФ от 30.05.2026 № 657). Мы вернём или заменим "
                    "изделие, если отправим его не того цвета или размера, который указан в заказе, "
                    "а также при производственном браке. Подробнее — в разделе «Возврат и обмен»."
                ),
            }
        )
    faq.extend(
        [
            {
                "q": "Как выбрать размер?",
                "a": (
                    "Ориентируйтесь на обхваты груди, талии и бёдер. Размерный ряд — "
                    + " / ".join(p["sizes"])
                    + "."
                    if p.get("sizes")
                    else "Ориентируйтесь на обхваты груди, талии и бёдер и на рост модели, указанный в карточке. Размерный ряд — 38–58, рост — 152–190 см."
                ),
            },
            {
                "q": "Можно ли заказать пошив по индивидуальным меркам?",
                "a": "Да. Индивидуальный пошив добавляет 2 000 ₽ к стоимости изделия; мерки уточняются при оформлении заказа.",
            },
            {
                "q": "Сколько времени занимает изготовление?",
                "a": "Изготовление занимает 2–3 рабочих дня после подтверждения заказа и уточнения деталей.",
            },
            {
                "q": "Как ухаживать за изделием?",
                "a": "Режим стирки и сушки указан в описании товара и в статьях бренда о уходе за тканями.",
            },
        ]
    )
    return faq


def product_jsonld(p, page_url):
    images = [site(x) for x in p["photos"][:5]]
    avail_url = (
        "https://schema.org/InStock" if p.get("no_custom") else "https://schema.org/PreOrder"
    )
    graph = [
        {
            "@type": "Product",
            "@id": page_url + "#product",
            "name": p["name"],
            "description": (schema_desc(p) or p["name"])[:300],
            "image": images,
            "sku": str(p["id"]),
            "category": ("Toys & Hobby > Plush Toys" if p.get("gift")
                         else GPC_PATH.get(p["cat"], "Apparel & Accessories > Clothing")),
            "brand": {"@type": "Brand", "name": BRAND_NAME},
            "offers": ({
                "@type": "AggregateOffer",
                "url": page_url,
                "lowPrice": str(min(p["price_options"].values())),
                "highPrice": str(max(p["price_options"].values())),
                "priceCurrency": "RUB",
                "offerCount": str(len(p["price_options"])),
                "availability": avail_url,
                "itemCondition": "https://schema.org/NewCondition",
                "seller": {"@type": "Organization", "name": BRAND_NAME},
            } if p.get("price_options") else {
                "@type": "Offer",
                "url": page_url,
                "price": str(p["price"]),
                "priceCurrency": "RUB",
                "availability": avail_url,
                "itemCondition": "https://schema.org/NewCondition",
                "seller": {"@type": "Organization", "name": BRAND_NAME},
                "deliveryLeadTime": {
                    "@type": "QuantitativeValue",
                    "minValue": 2,
                    "maxValue": 3,
                    "unitCode": "DAY",
                },
                "acceptedPaymentMethod": {
                    "@type": "PaymentMethod",
                    "name": "СБП по QR / перевод на счёт",
                },
                "shippingDetails": {
                    "@type": "OfferShippingDetails",
                    "shippingRate": {
                        "@type": "MonetaryAmount",
                        "value": "500",
                        "currency": "RUB",
                    },
                    "shippingDestination": {
                        "@type": "DefinedRegion",
                        "addressCountry": "RU",
                    },
                    "deliveryTime": {
                        "@type": "ShippingDeliveryTime",
                        "handlingTime": {
                            "@type": "QuantitativeValue",
                            "minValue": 2,
                            "maxValue": 3,
                            "unitCode": "DAY",
                        },
                        "transitTime": {
                            "@type": "QuantitativeValue",
                            "minValue": 1,
                            "maxValue": 5,
                            "unitCode": "DAY",
                        },
                    },
                },
                "hasMerchantReturnPolicy": {
                    "@type": "MerchantReturnPolicy",
                    "applicableCountry": "RU",
                    "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                    "merchantReturnDays": 7,
                    "returnMethod": "https://schema.org/ReturnByMail",
                    "returnFees": "https://schema.org/ReturnShippingFees",
                    "returnShippingFeesAmount": {
                        "@type": "MonetaryAmount",
                        "value": "500",
                        "currency": "RUB",
                    },
                },
            }),
            "material": "флис" if p.get("gift") else material_of(p),
            "sizeSpecification": {
                "@type": "PropertyValue",
                "name": "Размерный ряд",
                "value": (
                    " / ".join(p["sizes"])
                    if p.get("sizes")
                    else "38–58 (рост 152–190 см)"
                ),
            },
            "color": ", ".join(
                COLORS.get(c, {}).get("name", c) for c in p.get("colors", [])
            )
            or None,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": crumb_trail_schema(p, page_url),
        },
    ]
    graph.append(
        {
            "@type": "FAQPage",
            "@id": page_url + "#faq",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": q["a"]},
                }
                for q in product_faq(p)
            ],
        }
    )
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


# Согласование пола с названием: «Женский спортивный костюм…», «Мужское худи…»
# Форма прилагательного подбирается по первому существительному названия.
_GENDER_FORMS = {
    "костюм": ("Мужской", "Женский"),
    "костюма": ("Мужской", "Женский"),
    "штаны": ("Мужские", "Женские"),
    "худи": ("Мужское", "Женское"),
    "свитшот": ("Мужской", "Женский"),
    "свитшотом": ("Мужской", "Женский"),
    "пальто": ("Мужское", "Женское"),
    "бабочка": ("Мужская", "Женская"),
    "жакет": ("Мужской", "Женский"),
    "брюки": ("Мужские", "Женские"),
    "юбка": ("Мужская", "Женская"),
    "футболка": ("Мужская", "Женская"),
    "куртка": ("Мужская", "Женская"),
    "галстук": ("Мужской", "Женский"),
}

_PREPS = {"с", "из", "по", "и", "в", "на", "для", "к"}


def gender_prefix(name: str, gender: str) -> str:
    """Прилагательное пола перед названием («Женский спортивный костюм»)."""
    if gender not in ("m", "f"):
        return ""
    base = name.split(" — ")[0].lower()
    for w in base.split():
        if w in _GENDER_FORMS:
            male, female = _GENDER_FORMS[w]
            word = male if gender == "m" else female
            return word[0].upper() + word[1:] + " "
    return ""


def short_name(name: str, words: int = 2) -> str:
    """Первые N слов названия без висящих предлогов."""
    parts = name.split(" — ")[0].split()
    out = parts[:words]
    while len(out) > 1 and out[-1].lower() in _PREPS:
        out.pop()
    return " ".join(out)


# Точечные SEO-переопределения (title/description) по таблице ключевых слов.
# Только проверенные формулировки; пол не меняем.
META_OVERRIDES = {
    13221123: {
        "title": "Галстук-бабочка мужской, чёрный | KRISTINAYARS",
        "desc": "Галстук-бабочка мужской, чёрный — 2 900 ₽. Аксессуар на свадьбу и выпускной. Купить в Санкт-Петербурге: пошив по индивидуальным меркам.",
    },
    14471749: {
        "title": "Мужская футболка из хлопка 95%, чёрная | KRISTINAYARS",
        "desc": "Мужская базовая футболка из хлопка 95%, чёрная — 5 200 ₽. Футболки. Купить в Санкт-Петербурге: пошив по индивидуальным меркам.",
    },
    14471824: {
        "title": "Мужская футболка из хлопка 95%, белая | KRISTINAYARS",
        "desc": "Мужская базовая футболка из хлопка 95%, белая — 5 200 ₽. Футболки. Купить в Санкт-Петербурге: пошив по индивидуальным меркам.",
    },
    14472504: {
        "title": "Мужской спортивный костюм оверсайз, бежевый | KRISTINAYARS",
        "desc": "Мужской спортивный костюм оверсайз с брюками, бежевый — 14 500 ₽. Футер пенье с начёсом. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14472603: {
        "title": "Мужской спортивный костюм оверсайз, чёрный | KRISTINAYARS",
        "desc": "Мужской спортивный костюм оверсайз с брюками, чёрный — 14 500 ₽. Футер пенье с начёсом. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14472765: {
        "title": "Мужское худи с капюшоном, чёрное | KRISTINAYARS",
        "desc": "Мужское худи (толстовка с капюшоном) из футера пенье с начёсом, чёрное — 7 900 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14472840: {
        "title": "Мужское худи с капюшоном, бежевое | KRISTINAYARS",
        "desc": "Мужское худи (толстовка с капюшоном) из футера пенье с начёсом, бежевое — 7 900 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14472983: {
        "title": "Мужские спортивные штаны (джоггеры), чёрные | KRISTINAYARS",
        "desc": "Мужские спортивные штаны-джоггеры из футера пенье с начёсом, чёрные — 6 600 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473062: {
        "title": "Мужские спортивные штаны (джоггеры), бежевые | KRISTINAYARS",
        "desc": "Мужские спортивные штаны-джоггеры из футера пенье с начёсом, бежевые — 6 600 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473242: {
        "title": "Женский спортивный костюм оверсайз, чёрный | KRISTINAYARS",
        "desc": "Женский спортивный костюм оверсайз с брюками, чёрный — 13 800 ₽. Футер пенье с начёсом. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473255: {
        "title": "Женский спортивный костюм оверсайз, белый | KRISTINAYARS",
        "desc": "Женский спортивный костюм оверсайз с брюками, белый — 13 800 ₽. Футер пенье с начёсом. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473285: {
        "title": "Женский спортивный костюм оверсайз, бежевый | KRISTINAYARS",
        "desc": "Женский спортивный костюм оверсайз с брюками, бежевый — 13 800 ₽. Футер пенье с начёсом. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473310: {
        "title": "Женское худи с капюшоном, чёрное | KRISTINAYARS",
        "desc": "Женское худи (толстовка с капюшоном) из футера пенье с начёсом, чёрное — 7 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473318: {
        "title": "Женское худи с капюшоном, белое | KRISTINAYARS",
        "desc": "Женское худи (толстовка с капюшоном) из футера пенье с начёсом, белое — 7 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473323: {
        "title": "Женское худи с капюшоном, бежевое | KRISTINAYARS",
        "desc": "Женское худи (толстовка с капюшоном) из футера пенье с начёсом, бежевое — 7 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473336: {
        "title": "Женские спортивные штаны (джоггеры), чёрные | KRISTINAYARS",
        "desc": "Женские спортивные штаны-джоггеры из футера пенье с начёсом, чёрные — 6 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473342: {
        "title": "Женские спортивные штаны (джоггеры), белые | KRISTINAYARS",
        "desc": "Женские спортивные штаны-джоггеры из футера пенье с начёсом, белые — 6 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473351: {
        "title": "Женские спортивные штаны (джоггеры), бежевые | KRISTINAYARS",
        "desc": "Женские спортивные штаны-джоггеры из футера пенье с начёсом, бежевые — 6 400 ₽. Купить в Санкт-Петербурге: пошив по меркам.",
    },
    14473580: {"title": "Женский спортивный костюм с укороченным свитшотом, чёрный | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз с укороченным свитшотом, чёрный — 13 300 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473589: {"title": "Женский спортивный костюм с укороченным свитшотом, белый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз с укороченным свитшотом, белый — 13 300 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473594: {"title": "Женский спортивный костюм с укороченным свитшотом, бежевый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз с укороченным свитшотом, бежевый — 13 300 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473619: {"title": "Женский спортивный костюм с укороченным свитшотом, серый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз с укороченным свитшотом, серый — 13 300 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473620: {"title": "Женский спортивный костюм с укороченным свитшотом, коричневый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз с укороченным свитшотом, коричневый — 13 300 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473631: {"title": "Женский спортивный костюм со свитшотом, чёрный | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз со свитшотом, чёрный — 14 800 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473639: {"title": "Женский спортивный костюм со свитшотом, белый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз со свитшотом, белый — 14 800 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473645: {"title": "Женский спортивный костюм со свитшотом, бежевый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз со свитшотом, бежевый — 14 800 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473654: {"title": "Женский спортивный костюм со свитшотом, серый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз со свитшотом, серый — 14 800 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473673: {"title": "Женский спортивный костюм со свитшотом, коричневый | KRISTINAYARS", "desc": "Женский спортивный костюм оверсайз со свитшотом, коричневый — 14 800 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473691: {"title": "Женские штаны палаццо спортивные, чёрные | KRISTINAYARS", "desc": "Женские спортивные штаны палаццо (широкие брюки), чёрные — 7 600 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473707: {"title": "Женские штаны палаццо спортивные, белые | KRISTINAYARS", "desc": "Женские спортивные штаны палаццо (широкие брюки), белые — 7 600 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473713: {"title": "Женские штаны палаццо спортивные, бежевые | KRISTINAYARS", "desc": "Женские спортивные штаны палаццо (широкие брюки), бежевые — 7 600 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473717: {"title": "Женские штаны палаццо спортивные, серые | KRISTINAYARS", "desc": "Женские спортивные штаны палаццо (широкие брюки), серые — 7 600 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473721: {"title": "Женские штаны палаццо спортивные, коричневые | KRISTINAYARS", "desc": "Женские спортивные штаны палаццо (широкие брюки), коричневые — 7 600 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473733: {"title": "Женский укороченный свитшот (кроп), чёрный | KRISTINAYARS", "desc": "Женский укороченный свитшот (кроп-свитшот), чёрный — 5 700 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473736: {"title": "Женский укороченный свитшот (кроп), белый | KRISTINAYARS", "desc": "Женский укороченный свитшот (кроп-свитшот), белый — 5 700 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473740: {"title": "Женский укороченный свитшот (кроп), бежевый | KRISTINAYARS", "desc": "Женский укороченный свитшот (кроп-свитшот), бежевый — 5 700 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473745: {"title": "Женский укороченный свитшот (кроп), серый | KRISTINAYARS", "desc": "Женский укороченный свитшот (кроп-свитшот), серый — 5 700 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473748: {"title": "Женский укороченный свитшот (кроп), коричневый | KRISTINAYARS", "desc": "Женский укороченный свитшот (кроп-свитшот), коричневый — 5 700 ₽. Футер пенье трёхниточный. Пошив по меркам в СПб."},
    14473783: {"title": "Женский свитшот оверсайз, чёрный | KRISTINAYARS", "desc": "Женский свитшот оверсайз из футера пенье трёхниточного, чёрный — 7 200 ₽. Пошив по меркам в Санкт-Петербурге."},
    14473784: {"title": "Женский свитшот оверсайз, белый | KRISTINAYARS", "desc": "Женский свитшот оверсайз из футера пенье трёхниточного, белый — 7 200 ₽. Пошив по меркам в Санкт-Петербурге."},
    14473785: {"title": "Женский свитшот оверсайз, бежевый | KRISTINAYARS", "desc": "Женский свитшот оверсайз из футера пенье трёхниточного, бежевый — 7 200 ₽. Пошив по меркам в Санкт-Петербурге."},
    14473786: {"title": "Женский свитшот оверсайз, серый | KRISTINAYARS", "desc": "Женский свитшот оверсайз из футера пенье трёхниточного, серый — 7 200 ₽. Пошив по меркам в Санкт-Петербурге."},
    14473788: {"title": "Женский свитшот оверсайз, коричневый | KRISTINAYARS", "desc": "Женский свитшот оверсайз из футера пенье трёхниточного, коричневый — 7 200 ₽. Пошив по меркам в Санкт-Петербурге."},
    14864083: {"title": "Женская демисезонная куртка из шерпы, розовая | KRISTINAYARS", "desc": "Женская демисезонная куртка из шерпы (тёплая), розовая — 33 400 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    2761756: {"title": "Женское худи с лампасами, бежевое | KRISTINAYARS", "desc": "Женское худи с лампасами (толстовка), бежевое — 7 500 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    2761760: {"title": "Женское худи с лампасами, красное | KRISTINAYARS", "desc": "Женское худи с лампасами (толстовка), красное — 7 500 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    3557229: {"title": "Женская юбка-карандаш, серая | KRISTINAYARS", "desc": "Женская юбка-карандаш (офисная), серая — 14 000 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    3557242: {"title": "Женское худи с принтом «Япония», белое | KRISTINAYARS", "desc": "Женское худи с принтом «Япония» (толстовка), белое — 7 300 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    3562294: {"title": "Женские классические брюки из шерсти, чёрные | KRISTINAYARS", "desc": "Женские классические шерстяные брюки, чёрные — 15 000 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    3562360: {"title": "Женский жакет (пиджак оверсайз), чёрный | KRISTINAYARS", "desc": "Женский жакет мужского кроя (пиджак оверсайз, блейзер), чёрный — 25 000 ₽. Пошив по индивидуальным меркам в СПб."},
    3730656: {"title": "Женский брючный костюм оверсайз, чёрный | KRISTINAYARS", "desc": "Женский брючный костюм мужского кроя (деловой оверсайз), чёрный — 45 000 ₽. Пошив по индивидуальным меркам в СПб."},
    3730657: {"title": "Женская кожаная куртка (косуха), чёрная | KRISTINAYARS", "desc": "Женская классическая кожаная куртка с косым воротником (косуха), чёрная — 57 000 ₽. Пошив по индивидуальным меркам в СПб."},
    3971866: {"title": "Женские классические брюки из шерсти, серые | KRISTINAYARS", "desc": "Женские классические шерстяные брюки, серые — 15 000 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    4052628: {"title": "Женское классическое пальто, чёрное | KRISTINAYARS", "desc": "Женское классическое пальто с английским воротником (на осень), чёрное — 33 000 ₽. Пошив по индивидуальным меркам в СПб."},
    4105743: {"title": "Женская юбка с рюшами, коричневая | KRISTINAYARS", "desc": "Женская юбка с рюшами, коричневая — 17 000 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    4106926: {"title": "Женская юбка А-силуэта (трапеция), чёрная | KRISTINAYARS", "desc": "Женская юбка А-силуэта (трапеция), чёрная — 9 000 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    4818053: {"title": "Женский брючный костюм оверсайз, коричневый | KRISTINAYARS", "desc": "Женский брючный костюм мужского кроя (деловой оверсайз), коричневый — 45 000 ₽. Пошив по индивидуальным меркам в СПб."},
    4847629: {"title": "Галстук-бабочка, бежевый | KRISTINAYARS", "desc": "Галстук-бабочка, бежевый — 2 900 ₽. Аксессуар на свадьбу и выпускной. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    99000001: {"title": "Женский базовый топ COMFORT, белый | KRISTINAYARS", "desc": "Женский базовый бельевой топ COMFORT, белый — 3 900 ₽. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    99000002: {"title": "Женские стринги COMFORT, белые | KRISTINAYARS", "desc": "Женские стринги COMFORT, белые — 2 900 ₽. Нижнее бельё. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    99000003: {"title": "Женские перчатки в горошек, белые | KRISTINAYARS", "desc": "Женские перчатки в горошек, белые — 2 900 ₽. Аксессуар. Купить в Санкт-Петербурге: пошив по индивидуальным меркам."},
    99000004: {"title": "Мягкая игрушка гусь ручной работы, подарок | KRISTINAYARS", "desc": "Плюшевый гусь ручной работы с пожеланием под крылышком: 20 см — 1 300 ₽, 27 см — 1 900 ₽, 38 см — 2 500 ₽. Доставка по России."},
}


def product_meta(products):
    """Уникальные title и description для каждого товара.

    В VK много одинаковых названий (разные цвета) — для поисковиков это
    дубли, поэтому добавляем цвет, цену и, если нужно, артикул.
    Длины: title 30–70 символов, description 70–160.
    """
    # Единое написание бренда во всех заголовках — только латиницей.
    SUFFIX = f" | {BRAND_NAME}"
    titles, descs, used_t, used_d = {}, {}, set(), set()
    for p in products:
        color = _variant(p)
        cat = CATS[p["cat"]]
        name = p["name"]
        price = ("от " if p.get("price_options") else "") + money(p["price"])
        short = name.split(" — ")[0]  # «Спортивный костюм с укороченным свитшотом»
        if len(short) < 12:
            short = name

        # пол (мужской/женский) — отдельный коммерческий запрос.
        # Для аксессуаров пол не подставляем («галстук — бабочка мужской» — неграмотно)
        low = name.lower()
        g_pref = ""
        if p["cat"] != "acc" and "мужск" not in low and "женск" not in low:
            g_pref = gender_prefix(name, p["gender"])

        # после префикса первое слово — строчными («Женский спортивный костюм»)
        def with_pref(base: str) -> str:
            if not g_pref:
                return base
            return g_pref + base[0].lower() + base[1:]

        short_g = with_pref(short)
        name_g = with_pref(name)
        tiny_g = with_pref(short_name(name, 2))

        # --- title: подбираем вариант, который уникален и укладывается в 70
        variants = []
        for base in (name_g, short_g, tiny_g):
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
        if p.get("gift"):
            t = "Подарочный гусь ручной работы — 20, 27, 38 см | KRISTINAYARS"
        used_t.add(t)

        # --- description
        # короткое имя + цвет гарантированно попадают в сниппет:
        # длинное название оставляем в title, здесь — суть и коммерческие ключи
        head = (
            f"{short_g}, {color} — {price}. {cat}."
            if color
            else f"{short_g} — {price}. {cat}."
        )
        tail_d = " Купить в Санкт-Петербурге: пошив по индивидуальным меркам."
        d = _fit(head, tail_d, 160)
        if len(d) < 70:
            d = f"{short_g} — {price}. {tail_d.strip()}"
        if d in used_d:
            d = _fit(
                f"{short_g}, {color}, арт. {p['id']}",
                f" — {price}.{tail_d}",
                160,
            )
        if p.get("gift"):
            d = (
                "Подарочный гусь ручной работы из мягкого флиса с вышитым пожеланием "
                "под крылышком: 20 см — 1 300 ₽, 27 см — 1 900 ₽, 38 см — 2 500 ₽. "
                "Доставка по России."
            )
        # Точечные SEO-переопределения (проверенные ключевые слова, пол сохранён).
        ov = META_OVERRIDES.get(p["id"])
        if ov:
            t = ov.get("title", t)
            d = ov.get("desc", d)
        used_d.add(d)

        titles[p["id"]] = t
        descs[p["id"]] = d
    return titles, descs


IMG_SIZES = "(max-width: 900px) 100vw, 534px"


def webp_srcset(img, prefix="../"):
    """srcset из готовых WebP-вариантов (640/960/1280) + оригинал.

    Меньший файл браузер берёт только тогда, когда он физически нужен
    экрану; на Retina выбирается оригинал 2000 px — качество не падает.
    """
    path, sep, query = img.partition("?")
    query = (sep + query) if sep else ""
    stem = path[:-4] if path.lower().endswith(".jpg") else path
    items = []
    for w in (640, 960, 1280):
        rel = f"{stem}_{w}.webp"
        if (ROOT / rel).exists():
            items.append(f"{prefix}{rel}{query} {w}w")
    items.append(f"{prefix}{stem}.webp{query} {image_size(path)[0]}w")
    return ", ".join(items)


def thumb_img(photo):
    """Миниатюра 400 px для карточек в сетке (не полноразмерное фото)."""
    return photo.replace(".jpg", "_t.jpg")


def related_cards(related):
    """Карточки похожих товаров (та же категория) для страницы товара."""
    cards = []
    for p in related:
        photo = p["photos"][0] if p["photos"] else ""
        thumb = thumb_img(photo) if photo else ""
        w, h = image_size(thumb) if photo else (400, 480)
        ph = COLORS.get(p["colors"][0], {}).get("hex", "#565448")
        img = (
            f'<picture><source srcset="../{photo.replace(".jpg", "_t.webp")}" type="image/webp">'
            + f'<img src="../{thumb}" alt="{esc(p["name"])}" width="{w}" height="{h}" '
            'loading="lazy" decoding="async"></picture>'
            if photo
            else ""
        )
        dots = "".join(
            f'<i data-bg="{COLORS.get(c, {}).get("hex", "#ddd")}"></i>'
            for c in p.get("colors", [])
        )
        dots_html = f'<span class="pcard-dots">{dots}</span>' if dots else ""
        cards.append(f"""
        <article class="pcard">
          <a class="pcard-img" href="../product/{p["id"]}" data-ph="{ph}">{img}</a>
          <div class="pcard-info">
            <div class="pcard-cat">{esc(CATS[p["cat"]])}</div>
            <div class="pcard-name"><a href="../product/{p["id"]}">{esc(p["name"])}</a></div>
            <div class="pcard-bottom">
              <span class="pcard-price">{("от " if p.get("price_options") else "") + money(p["price"])}</span>
              {dots_html}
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
    # официальный знак Pinterest: красный круг с белой «P»
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
    '<circle cx="12" cy="12" r="12" fill="#E60023"/>'
    '<path fill="#fff" d="M9.3 19.9c.2-1 .4-2 .6-2.9l1.2-5.2H9.2c-.3 0-.5-.2-.4-.5l.6-2.7h1.7'
    "c-.1-2.2 1.2-4 3.6-4 1.2 0 2.1.4 2.6 1.1.4.6.4 1.4.3 2.2l-.6 2.7c-.2.9.2 1.3 1 1.3"
    "1.2 0 2.1-1.3 2.1-3.2 0-2.7-1.9-4.6-4.8-4.6-3.3 0-5.2 2.4-5.2 4.9 0 1 .4 1.9.8 2.4"
    ".1.2.1.3 0 .5l-.3 1.3c-.1.3-.3.4-.6.2-1.2-.6-1.9-2.2-1.9-3.6C4.6 11.4 6.8 8 12.1 8"
    "c4.4 0 7.2 3 7.2 6.4 0 4.4-2.5 7.6-6.1 7.6-1.2 0-2.3-.6-2.7-1.4l-.8 2.9"
    'c-.3 1.1-.9 2.3-1.4 3.4z"/></svg>'
)


VK_SVG = (
    # логотип VK: синий квадрат с белыми буквами
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
    '<rect x="0" y="0" width="24" height="24" rx="3" fill="#4a76a8"/>'
    '<text x="12" y="16.5" text-anchor="middle" font-size="10" font-weight="700" '
    'fill="#fff" font-family="Arial, sans-serif">VK</text></svg>'
)


def cta_block(p, page_url):
    """Блок кнопок на странице товара: два ряда, кнопки выровнены по ширине.

    Ряд 1: Все товары · Поделиться · Смотреть в VK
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
    top.append(
        '<button class="btn btn-outline" type="button" id="pdp-share-btn">'
        + SHARE_SVG
        + " Поделиться</button>"
    )
    if p["url"]:
        top.append(
            f'<a class="btn btn-outline" target="_blank" rel="noopener noreferrer" '
            f'href="{esc(p["url"])}">{VK_SVG} Смотреть в VK</a>'
        )

    bottom = []
    if p.get("pin"):
        bottom.append(
            f'<a class="btn btn-outline" href="{p["pin"]}" target="_blank" rel="noopener noreferrer">'
            + PIN_SVG
            + " Смотреть в Pinterest</a>"
        )
    bottom.append(
        f'<a class="btn btn-outline" id="pdp-pin-save" href="{pin_url}" target="_blank" '
        'rel="noopener noreferrer">' + PIN_SVG + " Сохранить в Pinterest</a>"
    )

    # ширина в сетке из 6 колонок: 3 кнопки → по 2, 2 кнопки → по 3
    top_span = 6 // len(top)
    bottom_span = 6 // len(bottom)

    def item(html, span, wide=False):
        cls = " cta-wide" if wide else ""
        return f'<div class="pdp-cta-item{cls}" data-span="{span}">{html}</div>'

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


def crumb_trail_schema(p, page_url):
    cat = p["cat"]
    gender = p.get("gender", "all")
    items = [{"@type": "ListItem", "position": 1, "name": "Каталог", "item": site("")}]
    pos = 2
    if gender == "f":
        items.append(
            {"@type": "ListItem", "position": pos, "name": "Женщинам", "item": site("")}
        )
        pos += 1
    elif gender == "m":
        items.append(
            {"@type": "ListItem", "position": pos, "name": "Мужчинам", "item": site("")}
        )
        pos += 1
    if cat in ("tops", "panties", "lacc"):
        items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": "Нижнее бельё",
                "item": site("category/tops"),
            }
        )
        pos += 1
    elif cat in ("classic", "acc"):
        items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": "Классический стиль",
                "item": site(""),
            }
        )
        pos += 1
    elif cat in ("suits", "hoodies", "pants", "tees"):
        items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": "Спортивный стиль",
                "item": site(""),
            }
        )
        pos += 1
    items.append(
        {
            "@type": "ListItem",
            "position": pos,
            "name": CATS[cat],
            "item": site(f"category/{cat}"),
        }
    )
    pos += 1
    items.append(
        {"@type": "ListItem", "position": pos, "name": p["name"], "item": page_url}
    )
    return items


def crumb_trail_html(p):
    """Хлебные крошки: полный путь по структуре каталога."""
    cat = p["cat"]
    gender = p.get("gender", "all")
    parts = ['<a href="../#catalog">Каталог</a>']
    if p.get("gift"):
        # Для подарков просто переходим к категории, без уровня «Подарки»
        pass
    elif gender == "f":
        parts.append("<span>Женщинам</span>")
    elif gender == "m":
        parts.append("<span>Мужчинам</span>")
    elif cat in ("tops", "panties", "lacc"):
        parts.append("<span>Нижнее бельё</span>")
    elif cat in ("classic", "acc"):
        parts.append("<span>Классический стиль</span>")
    elif cat in ("suits", "hoodies", "pants", "tees"):
        parts.append("<span>Спортивный стиль</span>")
    # outer — без подгруппы (в меню прямо под полом)
    parts.append(f'<a href="../category/{cat}.html">{esc(CATS[cat])}</a>')
    parts.append(f'<span class="crumbs-now">{esc(p["name"])}</span>')
    return "<span>/</span>".join(parts)


def product_page(p, title=None, meta_desc=None, related=None):
    page_url = site(f"product/{p['id']}")
    title = title or f"{p['name']} — {BRAND_NAME}"
    meta_desc = meta_desc or (
        "Подарочный гусь ручной работы с персональным пожеланием под крылышком. "
        "20 см — 1 300 ₽, 27 см — 1 900 ₽, 38 см — 2 500 ₽. Мягкий флис, синтепон."
        if p.get("gift")
        else f"{p['name']} — {p['price']:,} ₽. {CATS[p['cat']]}."
    )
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
                f'<picture><source srcset="../{src.replace(".jpg", "_t.webp")}" type="image/webp">'
                f'<img src="../{src.replace(".jpg", "_t.jpg")}" alt="{esc(p["name"])} — фото {i + 1}" '
                f'width="{image_size(src)[0]}" height="{image_size(src)[1]}" '
                f'loading="lazy" decoding="async" '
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
        ch = p["chart"][0]
        cw, chh = image_size(ch)
        chart = f"""
        <div class="chart-box">
          <button class="chart-tile" type="button" data-chart="../{ch}">
            <picture><source srcset="../{ch.replace(".jpg", ".webp")}" type="image/webp">
            <img src="../{ch}" alt="Таблица размеров" width="{cw}" height="{chh}"
                 loading="lazy" decoding="async"></picture>
            <span class="chart-hint">Таблица размеров — открыть полностью</span>
          </button>
        </div>"""

    faq_block = """
        <section class="pdp-faq">
          <h2 class="post-h2">Частые вопросы</h2>
          <ul class="pdp-faq-list">
            %s
          </ul>
        </section>""" % "\n".join(
        f"<li><b>{esc(q['q'])}</b><span>{esc(q['a'])}</span></li>"
        for q in product_faq(p)
    )

    pin_card = ""
    if p.get("pin"):
        pin_card = (
            f'<a class="btn btn-outline" href="{p["pin"]}" target="_blank" '
            f'rel="noopener noreferrer">Смотреть в Pinterest</a>'
        )
    vk_card = ""
    if p["url"]:
        vk_card = f'<a class="btn btn-outline" target="_blank" rel="noopener noreferrer" href="{esc(p["url"])}">{VK_SVG} Смотреть в VK</a>'

    cat_links = " · ".join(
        f'<a href="../category/{c}">{esc(CATS[c])}</a>' for c in CATS
    )
    guide_links = "\n".join(
        f'        <li><a href="../blog/{slug}">{esc(label)} →</a></li>'
        for slug, label in GUIDES.get(p["cat"], [])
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
  <link rel="alternate" type="application/rss+xml" title="{BRAND_NAME} — блог" href="{site("rss.xml")}">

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
  <meta property="vk:image" content="{esc(site("images/vk/%s.jpg?v=2" % p["id"]))}">
  <meta property="product:price:amount" content="{min(p["price_options"].values()) if p.get("price_options") else p["price"]}">
  <meta property="product:price:currency" content="RUB">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(meta_desc)}">
  <meta name="twitter:image" content="{esc(og_image)}">

  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="stylesheet" href="../css/style.css?v=95">
  <link rel="preload" as="image" href="../{img.replace(".jpg", ".webp")}"
        imagesrcset="{webp_srcset(img)}" imagesizes="{IMG_SIZES}"
        type="image/webp" fetchpriority="high">
  <script type="application/ld+json">{product_jsonld(p, page_url)}</script>
</head>
<body class="pdp">

  <header class="nav">
    <button class="nav-burger" id="burger" aria-label="Меню" aria-expanded="false">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
        <path d="M5 7.5h14M5 12h14M5 16.5h14"/>
      </svg>
    </button>
    <a class="nav-logo" href="/">KRISTINAYARS</a>
    <nav class="nav-links" id="nav-links">
      <div class="nav-item nav-item-catalog">
        <button type="button" class="nav-catalog-toggle" id="nav-catalog-toggle" aria-expanded="false">Каталог</button>
        <div class="nav-catalog-sub" id="nav-catalog-sub">
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Женское</button>
            <div class="nav-submenu">
              <a class="nav-subitem" data-nav-cat="outer" data-nav-q="пальто" data-nav-gender="f" href="/collections/outerwear.html?cat=outer&q=%D0%BF%D0%B0%D0%BB%D1%8C%D1%82%D0%BE&gender=f&label=%D0%9F%D0%B0%D0%BB%D1%8C%D1%82%D0%BE">Пальто</a>
              <a class="nav-subitem" data-nav-cat="outer" data-nav-q="курт" data-nav-gender="f" href="/collections/outerwear.html?cat=outer&q=%D0%BA%D1%83%D1%80%D1%82&gender=f&label=%D0%9A%D1%83%D1%80%D1%82%D0%BA%D0%B8">Куртки</a>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Классический стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="костюм" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%BA%D0%BE%D1%81%D1%82%D1%8E%D0%BC&gender=f&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="жакет" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%B6%D0%B0%D0%BA%D0%B5%D1%82&gender=f&label=%D0%96%D0%B0%D0%BA%D0%B5%D1%82%D1%8B">Жакеты</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="брюки" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%B1%D1%80%D1%8E%D0%BA%D0%B8&gender=f&label=%D0%91%D1%80%D1%8E%D0%BA%D0%B8">Брюки</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="юбк" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D1%8E%D0%B1%D0%BA&gender=f&label=%D0%AE%D0%B1%D0%BA%D0%B8">Юбки</a>
                  <a class="nav-subitem" data-nav-cat="acc" data-nav-gender="f" href="/collections/classic-women.html?cat=acc&gender=f&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Спортивный стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="suits" data-nav-gender="f" href="/collections/sport.html?cat=suits&gender=f&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="f" data-nav-q="худи" href="/collections/sport.html?cat=hoodies&q=%D1%85%D1%83%D0%B4%D0%B8&gender=f&label=%D0%A5%D1%83%D0%B4%D0%B8">Худи</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="f" data-nav-q="свитшот" href="/collections/sport.html?cat=hoodies&q=%D1%81%D0%B2%D0%B8%D1%82%D1%88%D0%BE%D1%82&gender=f&label=%D0%A1%D0%B2%D0%B8%D1%82%D1%88%D0%BE%D1%82%D1%8B">Свитшоты</a>
                  <a class="nav-subitem" data-nav-cat="pants" data-nav-gender="f" href="/collections/sport.html?cat=pants&gender=f&label=%D0%A8%D1%82%D0%B0%D0%BD%D1%8B">Штаны</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Нижнее бельё</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%91%D1%8E%D1%81%D1%82%D0%B3%D0%B0%D0%BB%D1%8C%D1%82%D0%B5%D1%80%D1%8B&q=%D0%B1%D1%8E%D1%81%D1%82">Бюстгальтеры</a>
                  <a class="nav-subitem" data-nav-cat="tops" data-age-gate="18" href="/collections/lingerie.html?cat=tops&label=%D0%A2%D0%BE%D0%BF%D1%8B&q=%D1%82%D0%BE%D0%BF">Топы</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%9F%D0%BE%D1%8F%D1%81%D0%B0+%D0%B4%D0%BB%D1%8F+%D1%87%D1%83%D0%BB%D0%BE%D0%BA&q=%D0%BF%D0%BE%D1%8F%D1%81">Пояса для чулок</a>
                  <a class="nav-subitem" data-nav-cat="panties" data-age-gate="18" href="/collections/lingerie.html?cat=panties&label=%D0%A2%D1%80%D1%83%D1%81%D1%8B&q=%D1%82%D1%80%D1%83%D1%81|%D1%81%D1%82%D1%80%D0%B8%D0%BD%D0%B3">Трусы</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%9A%D0%BE%D1%80%D1%81%D0%B5%D1%82%D1%8B+%D0%B8+%D0%B1%D0%BE%D0%B4%D0%B8&q=%D0%BA%D0%BE%D1%80%D1%81%D0%B5%D1%82|%D0%B1%D0%BE%D0%B4%D0%B8">Корсеты и боди</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%A7%D1%83%D0%BB%D0%BA%D0%B8&q=%D1%87%D1%83%D0%BB%D0%BA">Чулки</a>
                  <a class="nav-subitem" data-nav-cat="lacc" data-age-gate="18" href="/collections/lingerie-accessories.html?cat=lacc&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
            </div>
          </div>
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Мужское</button>
            <div class="nav-submenu">
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Классический стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="костюм" href="/collections/classic-women.html?cat=classic&q=%D0%BA%D0%BE%D1%81%D1%82%D1%8E%D0%BC&gender=m&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="пиджак" href="/collections/classic-women.html?cat=classic&q=%D0%BF%D0%B8%D0%B4%D0%B6%D0%B0%D0%BA&gender=m&label=%D0%9F%D0%B8%D0%B4%D0%B6%D0%B0%D0%BA%D0%B8">Пиджаки</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="жилет" href="/collections/classic-women.html?cat=classic&q=%D0%B6%D0%B8%D0%BB%D0%B5%D1%82&gender=m&label=%D0%96%D0%B8%D0%BB%D0%B5%D1%82%D1%8B">Жилеты</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="брюки" href="/collections/classic-women.html?cat=classic&q=%D0%B1%D1%80%D1%8E%D0%BA%D0%B8&gender=m&label=%D0%91%D1%80%D1%8E%D0%BA%D0%B8">Брюки</a>
                  <a class="nav-subitem" data-nav-cat="acc" data-nav-gender="m" href="/collections/all.html?cat=acc&gender=m&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Спортивный стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="suits" data-nav-gender="m" href="/collections/sport.html?cat=suits&gender=m&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="m" data-nav-q="худи" href="/collections/sport.html?cat=hoodies&q=%D1%85%D1%83%D0%B4%D0%B8&gender=m&label=%D0%A5%D1%83%D0%B4%D0%B8">Худи</a>
                  <a class="nav-subitem" data-nav-cat="pants" data-nav-gender="m" href="/collections/sport.html?cat=pants&gender=m&label=%D0%A8%D1%82%D0%B0%D0%BD%D1%8B">Штаны</a>
                  <a class="nav-subitem" data-nav-cat="tees" data-nav-gender="m" href="/collections/sport.html?cat=tees&gender=m&label=%D0%A4%D1%83%D1%82%D0%B1%D0%BE%D0%BB%D0%BA%D0%B8">Футболки</a>
                </div>
              </div>
            </div>
          </div>
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Интерьер</button>
            <div class="nav-submenu">
              <a class="nav-subitem" data-nav-cat="__none__" href="/collections/interior.html?cat=__none__&label=%D0%98%D0%B3%D1%80%D1%83%D1%88%D0%BA%D0%B8">Игрушки</a>
            </div>
          </div>
        </div>
      </div>
      <a href="/#how">Как купить</a>
      <a href="/#delivery">Доставка</a>
      <a href="/#returns">Возврат</a>
      <a href="/#bonus">Бонусы</a>
      <a href="/#faq">Вопросы</a>
      <a href="/blog/">Блог</a>
      <a href="/#care">Уход</a>
      <a href="/#about">О бренде</a>
      <a href="/#contacts">Контакты</a>
    </nav>
    <div class="nav-actions">
      <button type="button" class="nav-search-btn" id="nav-search-btn" aria-label="Поиск">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>
        </svg>
      </button>
      <input type="search" id="nav-search-input" class="nav-search-input" placeholder="Поиск…" aria-label="Поиск по названию" hidden>
    </div>
  </header>

  <main class="pdp-main" id="main">
    <nav class="crumbs">
      {crumb_trail_html(p)}
    </nav>

    <div class="pdp-grid">
      <div class="pdp-media">
        <div class="pdp-img" id="pdp-img">
          <picture>
            <source srcset="{webp_srcset(img)}" sizes="{IMG_SIZES}" type="image/webp">
            <img id="pdp-main" src="../{img}" alt="{esc(p["name"])}" width="{pw}" height="{ph}"
                 sizes="{IMG_SIZES}" fetchpriority="high" decoding="async">
          </picture>
          {nav}
          {counter}
        </div>
        {thumbs}
      </div>

      <div class="pdp-info">
        <div class="pdp-cat">{esc(CATS[p["cat"]])}{" · " + GENDER_LABEL.get(p["gender"], "Унисекс") if not p.get("gift") else ""}</div>
        <h1 class="pdp-name">{esc(p["name"])}</h1>
        <div class="pdp-price" data-price-id="{p["id"]}">{("от " if p.get("price_options") else "") + money(p["price"])}</div>
        <ul class="pdp-trust">
          {"".join(f"<li>{x}</li>" for x in (["Ручная работа", "Доставка по России"] if p.get("gift") else ["Пошив 2–3 дня", "Гарантия 3 месяца", "Возврат: только при ошибке цвета/размера" if p.get("lingerie") else "Возврат 7 дней", "Доставка по России"]))}
        </ul>
        {spec_strip(color_names, p)}
        {desc_nav(p["desc"])}
        <div class="desc-clamp clamp-fill" id="pdp-desc-clamp">{desc_html(p["desc"])}</div>
        <button class="desc-more" type="button" id="pdp-desc-more"
                aria-controls="pdp-desc-clamp" aria-expanded="false" hidden>Читать полностью</button>
      </div>
    </div>

    <div class="pdp-actions">
      <div class="pdp-actions-left">
        {chart}
      </div>
      <div class="pdp-actions-right">
        <div id="pdp-order"></div>
      </div>
    </div>

    {related_block}

    {cta_block(p, page_url)}

    <section class="pdp-help">
      <div class="pdp-guides">
        <p class="about-text">{esc(product_intro(p))}</p>
        {"<h2 class=\"post-h2\">О подарке</h2>" if p.get("gift") else "<h2 class=\"post-h2\">Как выбрать и носить</h2>"}
        <ul class="post-list">
          {"<li>Напишите при заказе текст пожелания — вышьем его под крылышком гуся.</li><li>Выберите размер: 20, 27 или 38 см; больший размер — под заказ, стоимость обсуждается отдельно.</li>" if p.get("gift") else "<li><a href=\"../sizes\">Таблица размеров KRISTINAYARS: обхваты и рост →</a></li><li><a href=\"../blog/uhod-za-futerom\">Уход за одеждой из футера: стирка и сушка →</a></li>" + guide_links}
        </ul>
      </div>
      {faq_block}
    </section>
  </main>

  <footer class="footer">
    <p>{BRAND_NAME} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> · <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> · <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> · <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
    <p class="footer-links">Категории: {cat_links} · <a href="../blog/">Блог</a> · <a href="../faq">Вопросы и ответы</a> ·
      <a href="../reviews/">Отзывы</a></p>
  </footer>

  <script type="application/json" id="product-data">{json.dumps(p, ensure_ascii=False)}</script>
  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/data.js?v=13"></script>
  <script src="../js/cart.js?v=7"></script>
  <script src="../js/order.js?v=11"></script>
  <script src="../js/chart.js?v=1"></script>
  <script src="../js/product.js?v=19"></script>
  <script src="../js/ui.js?v=4"></script>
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
            rel = rel + extra[: 5 - len(rel)]
        (out_dir / f"{p['id']}.html").write_text(
            product_page(p, titles[p["id"]], descs[p["id"]], rel[:5]), encoding="utf-8"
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
                "url": site(f"product/{p['id']}"),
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
