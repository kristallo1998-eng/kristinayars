#!/usr/bin/env python3
"""Готовит локальный план пинов Pinterest из уже собранного каталога.

    python3 tools/build_pinterest_pins.py

На выходе (каталог listing/ игнорируется git, ничего не публикуется):
    listing/pinterest-pins.csv   — 58 товарных пинов с досками и UTM-ссылками
    listing/pinterest-plan.md    — порядок публикации и правила оформления

Источник: pinterest-catalog.csv + изображения images/pt/*_v2.jpg (1000×1500).
"""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "pinterest-catalog.csv"
OUT = ROOT / "listing"
SITE = "https://www.kristinayars.ru"

BOARDS = {
    "Outfit Sets": "Спортивные костюмы",
    "Hoodies & Sweatshirts": "Худи и свитшоты",
    "Pants": "Спортивные штаны",
    "Outerwear": "Верхняя одежда",
    "Clothing": "Классика: жакеты, брюки, юбки",
    "Tops & T-Shirts": "Футболки и топы",
    "Accessories": "Аксессуары",
}


def clip(text, limit):
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:-") + "…"


def main():
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)

    pins = []
    for row in rows:
        pid = row["id"]
        board = BOARDS.get(row["product_type"], "KRISTINAYARS")
        link = (
            f"{SITE}/product/{pid}?utm_source=pinterest&utm_medium=organic"
            f"&utm_campaign=catalog&utm_content={pid}"
        )
        pins.append(
            {
                "board": board,
                "title": clip(row["title"], 88) + f" · арт. {pid}",
                "description": clip(row["description"], 480),
                "link": link,
                "image_link": row["image_link"],
                "alt_text": clip(row["title"], 120),
                "dedupe_key": pid,
                "status": "new",
            }
        )

    csv_path = OUT / "pinterest-pins.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "board",
                "title",
                "description",
                "link",
                "image_link",
                "alt_text",
                "dedupe_key",
                "status",
            ],
        )
        w.writeheader()
        w.writerows(pins)

    counts = Counter(p["board"] for p in pins)
    order = [b for b in BOARDS.values() if b in counts]
    lines = [
        "# Pinterest — подготовленные пины",
        "",
        "Подготовлено локально и **не публиковалось**. Публикация — только по вашей команде.",
        "",
        f"- Пинов: {len(pins)}",
        "- Изображения: `images/pt/*_v2.jpg`, 1000×1500",
        f"- CSV с готовыми пинами: `{csv_path.relative_to(ROOT)}`",
        "- Все ссылки содержат UTM `pinterest / organic / catalog`.",
        "- `dedupe_key` — артикул товара, `status` — отметка о публикации (`new`/`done`).",
        "",
        "## Доски",
        "",
    ]
    for board in order:
        lines.append(f"- {board}: {counts[board]}")
    lines += [
        "",
        "## Порядок публикации",
        "",
        "По 4 пина в день, 5 дней в неделю. Сначала доски с товарами, потом классика и аксессуары.",
        "Не выкладывать все 58 за один день.",
        "",
        "## Правила",
        "",
        "- Заголовок до 100 символов, описание до 500.",
        "- Без эмодзи и без призывов «купить/заказать» — только описание изделия.",
        "- В поле ссылки — URL из CSV с UTM.",
        "- Альтернативный текст — из поля `alt_text`.",
        "",
        "## Следующий шаг",
        "",
        "Отдельно можно подготовить информационные пины на статьи из `rss.xml`,",
        "но для них нужны картинки 1000×1500 — пока не сделаны.",
        "",
    ]
    plan = OUT / "pinterest-plan.md"
    plan.write_text("\n".join(lines), encoding="utf-8")

    print(f"Пинов подготовлено: {len(pins)}")
    print(f"  {csv_path.relative_to(ROOT)}")
    print(f"  {plan.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
