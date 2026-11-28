#!/usr/bin/env python3
"""Готовит локальный план пинов Pinterest из уже собранного каталога.

    python3 tools/build_pinterest_pins.py

На выходе (каталог listing/ игнорируется git, ничего не публикуется):
    listing/pinterest-pins.csv   — 58 товарных пинов с досками и UTM-ссылками
    listing/pinterest-plan.md    — порядок публикации и правила оформления

Источник: pinterest-catalog.csv + изображения images/pt/*_v2.jpg (1000×1500).
"""

import csv
import html
import urllib.parse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "pinterest-catalog.csv"
OUT = ROOT / "listing"
PUBLISHED = Path(__file__).resolve().parent / "pinterest-already-published.txt"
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


def save_link(pin):
    query = urllib.parse.urlencode(
        {
            "url": pin["link"],
            "media": pin["image_link"],
            "description": clip(f"{pin['title']}. {pin['description']}", 500),
        }
    )
    return f"https://www.pinterest.com/pin/create/button/?{query}"


def html_page(pins):
    parts = [
        "<!doctype html>",
        '<meta charset="utf-8">',
        "<title>KRISTINAYARS — пины Pinterest</title>",
        "<style>body{font:14px Arial,sans-serif;margin:24px;color:#222}"
        "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;"
        "padding:6px;vertical-align:top;text-align:left}"
        "img{width:60px;height:90px;object-fit:cover}"
        "a{white-space:nowrap}</style>",
        "<h1>Пины Pinterest — чек-лист</h1>",
        "<p>Ничего не публикуется автоматически. «Сохранить» открывает окно Pinterest",
        "с заполненными полями. После публикации отметьте строку в CSV как done.</p>",
    ]
    by_board = {}
    for pin in pins:
        by_board.setdefault(pin["board"], []).append(pin)
    for board, items in by_board.items():
        parts.append(f"<h2>{html.escape(board)} — {len(items)}</h2>")
        parts.append(
            "<table><tr><th>Фото</th><th>Заголовок</th><th>Описание</th><th></th></tr>"
        )
        for pin in items:
            e = lambda v: html.escape(str(v))
            parts.append(
                "<tr>"
                f'<td><img src="{e(pin["image_link"])}" alt=""></td>'
                f"<td>{e(pin['title'])}<br><small>арт. {e(pin['dedupe_key'])}</small></td>"
                f"<td>{e(pin['description'])}</td>"
                f'<td><a href="{e(save_link(pin))}" target="_blank" rel="noopener">Сохранить</a></td>'
                "</tr>"
            )
        parts.append("</table>")
    return "\n".join(parts)


def main():
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    # Клиент подтвердил: все товары уже есть на досках. Повторно не публикуем.
    published = set()
    if PUBLISHED.exists():
        published = {
            line.strip()
            for line in PUBLISHED.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }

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
                "status": "done" if pid in published else "new",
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

    html_path = OUT / "pinterest-pins.html"
    html_path.write_text(html_page(pins), encoding="utf-8")

    counts = Counter(p["board"] for p in pins)
    order = [b for b in BOARDS.values() if b in counts]
    lines = [
        "# Pinterest — подготовленные пины",
        "",
        "Все позиции уже есть на досках: повторно ничего не публикуем.",
        "CSV и HTML нужны только как локальный чек-лист, а не для загрузки в Pinterest.",
        "",
        f"- Пинов: {len(pins)}",
        "- Изображения: `images/pt/*_v2.jpg`, 1000×1500",
        f"- CSV с готовыми пинами: `{csv_path.relative_to(ROOT)}`",
        f"- HTML-чек-лист с кнопками «Сохранить»: `{html_path.relative_to(ROOT)}`",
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
    print(f"  {html_path.relative_to(ROOT)}")
    print(f"  {plan.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
