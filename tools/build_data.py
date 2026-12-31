#!/usr/bin/env python3
"""Сборка js/data.js из data/vk-items.json (реальные данные VK).

python3 tools/build_data.py

Данные бренда (BRAND, SITE) лежат отдельно в js/brand.js.
"""

import colorsys
import json
import re
import statistics
from functools import lru_cache
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

# Типовой размер фото товара (для width/height — чтобы не было «прыжков» вёрстки)
PHOTO_W, PHOTO_H = 533, 640

# Версия URL фото: меняем при перевыпуске картинок, чтобы браузеры не брали старые из кэша
PHOTO_V = "?v=6"

# Кэш анализа фото (таблица размеров? цвет изделия?) — картинки разбираются
# один раз, а не в каждом из 7 скриптов сборки. Ключ включает mtime и размер,
# поэтому при замене файла анализ пересчитывается сам.
IMG_CACHE = ROOT / "data" / ".img-cache.json"
_img_cache = None


def _img_cache_data():
    global _img_cache
    if _img_cache is None:
        try:
            _img_cache = json.loads(IMG_CACHE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            _img_cache = {}
    return _img_cache


def _img_key(path: Path, kind: str) -> str:
    st = path.stat()
    rel = path.relative_to(ROOT).as_posix() if path.is_absolute() else path.as_posix()
    return f"{rel}|{st.st_mtime_ns}|{st.st_size}|{kind}"


def save_img_cache():
    if _img_cache is not None:
        IMG_CACHE.write_text(
            json.dumps(_img_cache, ensure_ascii=False), encoding="utf-8"
        )


@lru_cache(maxsize=None)
def image_size(rel_path):
    """Размеры файла изображения — для атрибутов width/height."""
    try:
        with Image.open(ROOT / rel_path.split("?")[0].split("#")[0]) as im:
            return im.size
    except Exception:
        return (PHOTO_W, PHOTO_H)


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
    "interior": "Интерьер · Игрушки",
}

COLORS = {
    "white": {"name": "Белый", "hex": "#f2efe9"},
    "black": {"name": "Чёрный", "hex": "#23211f"},
    "beige": {"name": "Бежевый", "hex": "#d9c7ab"},
    "brown": {"name": "Коричневый", "hex": "#7a5a3d"},
    "grey": {"name": "Серый", "hex": "#8d8d8b"},
    "pink": {"name": "Розовый", "hex": "#e8b7c6"},
    "red": {"name": "Красный", "hex": "#b23434"},
}


def cat_of(path: str) -> str:
    if "Спортивные костюмы" in path:
        return "suits"
    if "Толстовки и свитшоты" in path:
        return "hoodies"
    if "Спортивная одежда" in path and path.endswith("Брюки"):
        return "pants"
    if "Верхняя одежда" in path:
        return "outer"
    if "Пиджаки и костюмы" in path or "Юбки" in path:
        return "classic"
    if path.endswith("Брюки"):
        return "classic"
    if "Игрушки" in path or "Подарки" in path:
        return "interior"
    if "Галстуки и бабочки" in path:
        return "acc"
    if "Футболки и майки" in path:
        return "tees"
    if "Нижнее бельё" in path:
        if "Топы" in path:
            return "tops"
        if "Трусы" in path:
            return "panties"
        if "Аксессуары" in path:
            return "lacc"
    return "classic"


GENDER_OVERRIDES = {
    4818053: "f",  # Брючный костюм мужского кроя (женский)
    3730656: "f",  # Брючный костюм мужского кроя (женский)
    3562360: "f",  # Женский жакет мужского кроя
}


def gender_of(path: str, title: str, item_id: int | None = None) -> str:
    if item_id in GENDER_OVERRIDES:
        return GENDER_OVERRIDES[item_id]
    t = title.lower()
    if "мужск" in t:
        return "m"
    if "женск" in t:
        return "f"
    if "Мужчинам" in path:
        return "m"
    return "f"


def garment_color(path: Path):
    """Цвет изделия по фото: центральная полоса кадра, 85-й перцентиль.

    Центральная полоса — это само изделие (фото студийные, с серым фоном),
    верхний перцентиль отбрасывает провалы в тени.
    """
    cache = _img_cache_data()
    try:
        key = _img_key(path, "color")
    except OSError:
        key = None
    if key and key in cache:
        return tuple(cache[key])
    try:
        im = Image.open(path).convert("RGB").resize((64, 76))
    except Exception:
        return 128, 128, 128
    px = im.load()
    w, h = im.size
    pts = [
        px[x, y]
        for y in range(int(h * 0.28), int(h * 0.70))
        for x in range(int(w * 0.44), int(w * 0.56))
    ]
    if not pts:
        return 128, 128, 128
    pts.sort(key=lambda p: sum(p))
    med = pts[len(pts) // 2]
    hi = pts[min(len(pts) - 1, int(len(pts) * 0.85))]
    # если верхний перцентиль кратно светлее медианы — это блик или светлая вещь
    # под одеждой, берём медиану
    res = med if sum(hi) > 2.2 * sum(med) + 60 else hi
    if key:
        cache[key] = list(res)
    return res


def classify(r, g, b):
    """RGB → цвет из палитры бренда.

    Логика: сначала отсекаем совсем тёмные вещи (чёрный с любым оттенком),
    затем почти нейтральные тона (белый / серый), и только потом работаем
    с выраженным цветом (красный, розовый, коричневый, бежевый).
    """
    h, s, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    hd = h * 360

    # совсем тёмное — чёрный, даже если есть лёгкий оттенок (синий/фиолетовый)
    if lum < 62:
        return "black"
    if s < 0.09:  # почти нейтральный: белый или серый
        if lum > 172:
            return "white"
        if lum < 100:
            return "black"  # тёмный нейтральный — это чёрный
        return "grey"
    if hd >= 344 or hd < 12:
        return "red"
    if hd >= 320:
        return "pink"
    if hd < 75:  # тёплые: коричневый / бежевый
        return "brown" if lum < 150 else "beige"
    return "grey"  # зелёный, синий — в палитре нет


# Цвета, проверенные по фото товара (data/colors.json).
# Автоопределение по пикселям даёт ошибки на съёмке с моделью, цветным фоном
# и тенями, поэтому для текущих товаров используем ручной справочник,
# а для новых — запасной алгоритм classify().
def _load_verified_colors():
    f = ROOT / "data" / "colors.json"
    if not f.exists():
        return {}
    try:
        raw = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {int(k): v for k, v in raw.items() if not k.startswith("_")}


VERIFIED_COLORS = _load_verified_colors()


def clean_name(name: str) -> str:
    """Название товара из VK: дефис-разделитель → тире, лишние пробелы."""
    n = re.sub(r"\s*-\s*", " — ", (name or "").strip())
    return re.sub(r"\s{2,}", " ", n)


def clean_desc(desc: str) -> str:
    """Описание из VK → аккуратный текст: цены, единицы, тире, проценты."""
    NBSP = "\u00a0"
    RUBLE = "\u20bd"
    PM = "\u00b1"
    d = (desc or "").strip()
    d = re.sub(r"^Информация о товаре\s*", "", d)
    d = re.sub(r"\n{3,}", "\n\n", d)

    d = re.sub(r"(\d)\.(\d{3})\s*р\.", "\\1" + NBSP + "\\2 " + RUBLE, d)
    d = re.sub(r"(\d)\.(\d{3})\s*р(?![а-яё])", "\\1" + NBSP + "\\2 " + RUBLE, d)
    d = re.sub(r"\+\s*/\s*-", PM, d)
    d = re.sub(r"\+\s*-\s*", PM + " ", d)
    d = re.sub(r"(\d)\s*см\b", "\\1 см", d)
    d = re.sub(r"(\d)\s*г/м2", "\\1 г/м\u00b2", d)
    d = re.sub(r"м2\b", "м\u00b2", d)
    d = re.sub(r"(\d+)\s*%\s*/\s*(\d+)\s*%", "\\1 % / \\2 %", d)
    d = re.sub(r"([а-яё])\s*/\s*(\d+)\s*%", "\\1 / \\2 %", d)
    d = re.sub(r"([а-яё])(\d+)\s*%", "\\1 / \\2 %", d)
    d = re.sub(r"(\d)\s*%", "\\1 %", d)
    d = re.sub(r"\s+%", " %", d)
    d = re.sub(r"\s+([/%])", r" \1", d)
    d = re.sub(r"/\s+", "/ ", d)
    # дефис с пробелами → тире (3-х и Санкт-Петербург не трогаем)
    d = re.sub(r"\s+-\s+", " \u2014 ", d)
    d = re.sub(r"\s+\u2013\s+", " \u2014 ", d)
    d = re.sub(r"[ \t]{2,}", " ", d)
    d = re.sub(r" +\n", "\n", d)
    return d.strip()


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def is_size_chart(path: Path) -> bool:
    """Таблица размеров — тёмный кадр с сеткой: линии идут через всю ширину."""
    cache = _img_cache_data()
    try:
        key = _img_key(path, "chart")
    except OSError:
        key = None
    if key and key in cache:
        return cache[key]
    try:
        im = Image.open(path).convert("L").resize((120, 144))
    except Exception:
        return False
    px = im.load()
    w, h = im.size
    rows = 0
    for y in range(h):
        strong = sum(1 for x in range(w - 1) if abs(px[x + 1, y] - px[x, y]) > 28)
        if strong / w > 0.55:
            rows += 1
    res = rows >= 4
    if key:
        cache[key] = res
    return res


def load_items():
    items = json.loads((ROOT / "data" / "vk-items.json").read_text(encoding="utf-8"))
    return items


def pinterest_pins():
    """Пины Pinterest по id товара (data/pinterest.json)."""
    f = ROOT / "data" / "pinterest.json"
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


# Категории нижнего белья: для них действуют отдельные условия возврата
# (п. 5 перечня, утв. ПП РФ от 30.05.2026 № 657).
LINGERIE_CATS = {"tops", "panties", "lacc"}


def build_products(items):
    """Список товаров в виде словарей (id, name, price, cat, colors, photos …)."""
    pins = pinterest_pins()
    products = []
    for it in items:
        photos = it["photos"]
        chart = [p for p in photos if is_size_chart(ROOT / p)]
        photos = [p for p in photos if p not in chart]
        color = "grey"
        if photos:
            r, g, b = garment_color(ROOT / photos[0])
            color = classify(r, g, b)
        color = VERIFIED_COLORS.get(it["id"], color)
        gender = "all" if it.get("gift") else gender_of(it["category_path"], it["title"], it.get("id"))
        # Таблицы размеров:
        # - size-gloves.jpg — ТОЛЬКО карточки перчаток.
        # - size-lingerie.jpg — ТОЛЬКО нижнее бельё: топы, трусы, пояса для чулок
        #   (НЕ для аксессуаров нижнего белья).
        # - size-women/men.jpg — ТОЛЬКО категории одежды (не аксессуары/не бельё-аксессуары).
        cat = cat_of(it["category_path"])
        name_low = clean_name(it["title"]).lower()
        table = None
        if "перчатк" in name_low:
            table = "images/size-gloves.jpg"
        elif cat in {"tops", "panties"} or "Пояса для чулок" in it["category_path"]:
            table = "images/size-lingerie.jpg"
        elif "Нижнее бельё" in it["category_path"]:
            table = None
        elif cat in {"suits", "hoodies", "tees", "pants", "outer", "classic"} and not it.get("sizes"):
            table = (
                "images/size-men.jpg" if gender == "m" else "images/size-women.jpg"
            )
        product = {
            "id": it["id"],
            "name": clean_name(it["title"]),
            "price": it["price"],
            "cat": cat,
            "gender": gender,
            "colors": [color],
            "desc": clean_desc(it["description"]),
            "photos": [p + PHOTO_V for p in photos],
            "chart": [table] if table else [],
            "url": it.get("market_url", ""),
            "pin": pins.get(str(it["id"]), ""),
        }
        if it.get("sizes"):
            product["sizes"] = list(it["sizes"])
        for key in ("price_options", "no_custom", "gift", "order_hint"):
            if it.get(key):
                product[key] = it[key]
        if product["cat"] in LINGERIE_CATS:
            product["lingerie"] = True
        products.append(product)
    # Порядок категорий — как в выпадающем списке, внутри категории — как в VK-маркете
    cat_order = {k: i for i, k in enumerate(CATS)}
    products.sort(key=lambda p: cat_order.get(p["cat"], 99))
    save_img_cache()
    return products


def photo_widths(products):
    """Реальная ширина фото и существующие варианты 640/960/1280 для srcset.

    Фото из VK часто 533 px: вариантов 640/960/1280 для них нет, и браузер
    не должен получать несуществующие URL.
    """
    out = {}
    for p in products:
        for photo in p["photos"]:
            path = photo.split("?")[0]
            stem = path[:-4] if path.lower().endswith(".jpg") else path
            if stem in out:
                continue
            try:
                with Image.open(ROOT / path) as im:
                    width = im.width
            except Exception:
                continue
            variants = [
                w for w in (640, 960, 1280) if (ROOT / f"{stem}_{w}.webp").exists()
            ]
            out[stem] = {"w": width, "v": variants}
    return out


def main():
    items = load_items()
    products = build_products(items)

    lines = [
        "// Каталог KRISTINAYARS — данные выгружены из VK-маркета (HAR-архив).",
        "// Фото: images/<id>_1.jpg и далее. Обновляется скриптом tools/build_data.py.",
        "",
        "const CATS = " + json.dumps(CATS, ensure_ascii=False, indent=2) + ";",
        "",
        "const COLORS = " + json.dumps(COLORS, ensure_ascii=False, indent=2) + ";",
        "",
        "// Реальные ширины фото и существующие WebP-варианты для srcset.",
        "window.PHOTO_WIDTHS = "
        + json.dumps(photo_widths(products), ensure_ascii=False, sort_keys=True)
        + ";",
        "",
        "const PRODUCTS = [",
    ]
    for p in products:
        lines.append(
            f'  {{ id: {p["id"]}, name: "{esc(p["name"])}", price: {p["price"]}, '
            f'cat: "{p["cat"]}", gender: "{p["gender"]}", colors: {json.dumps(p["colors"])},'
        )
        lines.append(f"    photos: {json.dumps(p['photos'])},")
        lines.append(f"    chart: {json.dumps(p['chart'])},")
        if p.get("sizes"):
            lines.append(f"    sizes: {json.dumps(p['sizes'])},")
        if p.get("price_options"):
            lines.append(f"    price_options: {json.dumps(p['price_options'])},")
        if p.get("no_custom"):
            lines.append("    no_custom: true,")
        if p.get("gift"):
            lines.append("    gift: true,")
        if p.get("order_hint"):
            lines.append(f"    order_hint: {json.dumps(p['order_hint'], ensure_ascii=False)},")
        if p.get("lingerie"):
            lines.append("    lingerie: true,")
        if p["desc"]:
            lines.append(f'    desc: "{esc(p["desc"])}",')
        if p.get("pin"):
            lines.append(f'    pin: "{esc(p["pin"])}",')
        lines.append(f'    url: "{esc(p["url"])}" }},')
    lines.append("];")
    lines.append("")
    # BRAND и SITE живут в js/brand.js — страницы подключают его отдельно.
    (ROOT / "js" / "data.js").write_text("\n".join(lines), encoding="utf-8")
    print(f"Записано товаров: {len(products)}")
    for c in CATS:
        print(f"  {CATS[c]:34s} {sum(1 for p in products if p['cat'] == c)}")


if __name__ == "__main__":
    main()
