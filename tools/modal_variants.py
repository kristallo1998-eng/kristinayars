#!/usr/bin/env python3
"""Генерация 3 вариантов мини-окна (быстрый просмотр товара) для выбора дизайна.

Создаёт в site/_vA.html, _vB.html, _vC.html — копии каталога с открытым
окном и разной вёрсткой. Дальше рендерится скриншотами.

python3 tools/modal_variants.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

PID = 14473673
REL_IDS = [14473589, 14473619, 14473594, 14473285, 14473645]

COLORS_HEX = {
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

PIN_LOGO = (
    '<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true">'
    '<circle cx="12" cy="12" r="12" fill="#E60023"/>'
    '<path fill="#fff" d="M9.3 19.9c.2-1 .4-2 .6-2.9l1.2-5.2H9.2c-.3 0-.5-.2-.4-.5l.6-2.7h1.7'
    "c-.1-2.2 1.2-4 3.6-4 1.2 0 2.1.4 2.6 1.1.4.6.4 1.4.3 2.2l-.6 2.7c-.2.9.2 1.3 1 1.3"
    "1.2 0 2.1-1.3 2.1-3.2 0-2.7-1.9-4.6-4.8-4.6-3.3 0-5.2 2.4-5.2 4.9 0 1 .4 1.9.8 2.4"
    ".1.2.1.3 0 .5l-.3 1.3c-.1.3-.3.4-.6.2-1.2-.6-1.9-2.2-1.9-3.6C4.6 11.4 6.8 8 12.1 8"
    "c4.4 0 7.2 3 7.2 6.4 0 4.4-2.5 7.6-6.1 7.6-1.2 0-2.3-.6-2.7-1.4l-.8 2.9"
    'c-.3 1.1-.9 2.3-1.4 3.4z"/></svg>'
)

ARROW_PREV = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>'
)
ARROW_NEXT = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>'
)


def load_data():
    """Товары из js/data.js (уже собранного)."""
    s = (SITE / "js" / "data.js").read_text(encoding="utf-8")
    items = {}
    for m in re.finditer(r"\{ id: (\d+), name: \"(.*?)\", price: (\d+).*?\n", s):
        pid, name, price = int(m.group(1)), m.group(2), int(m.group(3))
        block = s[m.start() : s.find("url:", m.start())]
        photos = re.search(r"photos: (\[.*?\])", block, re.S)
        colors = re.search(r'colors: (\["[a-z]+"\])', block)
        items[pid] = {
            "name": name,
            "price": price,
            "photos": json.loads(photos.group(1)) if photos else [],
            "color": colors.group(1).strip('"[]"') if colors else "grey",
        }
    return items


def fmt(price):
    return f"{price:,}".replace(",", " ") + " ₽"


def photo_block(pid, photos, cls="modal-img", counter="1/4"):
    """Главное фото со стрелками и счётчиком + миниатюры."""
    main = photos[0]
    thumbs = "".join(
        f'<picture><source srcset="{p.rsplit(".", 1)[0]}.webp" type="image/webp">'
        f'<img src="{p}" alt="" class="{"active" if i == 0 else ""}"></picture>'
        for i, p in enumerate(photos)
    )
    return f"""
      <div class="{cls}">
        <picture>
          <source srcset="{main.rsplit(".", 1)[0]}.webp" type="image/webp">
          <img src="{main}" alt="Фото товара">
        </picture>
        <button class="pdp-nav pdp-nav-prev" type="button" aria-label="Предыдущее фото">{ARROW_PREV}</button>
        <button class="pdp-nav pdp-nav-next" type="button" aria-label="Следующее фото">{ARROW_NEXT}</button>
        <span class="pdp-counter">{counter}</span>
      </div>
      <div class="thumbs">{thumbs}</div>"""


def chart_block():
    return """
      <div class="chart-box">
        <button class="chart-tile" type="button">
          <img src="images/size-women.jpg" alt="Таблица размеров">
          <span class="chart-hint">Таблица размеров — открыть полностью</span>
        </button>
      </div>"""


DESC = [
    (
        "Детали",
        [
            "Свитшот оверсайз крой",
            "Штаны прямой крой (палаццо)",
            "Спущенная линия плеча",
            "Манжеты на свитшоте из кашкорсе",
            "Пояс на талии из эластичной резинки со шнурком",
            "Низ штанов на регулируемой резинке",
        ],
    ),
    (
        "Состав ткани",
        [
            "Футер 3-х нитка диагональ",
            "65 % хлопок / 35 % полиэстер",
        ],
    ),
    (
        "О модели",
        [
            "Модель на фото — обхват груди (90 см), обхват талии (70 см), обхват бёдер (96 см), рост (164 см)",
            "Выбирая модель, следует ориентироваться на обхват груди (для свитшота) и обхват бёдер (для штанов) в размерной сетке",
            "Индивидуальный пошив +2 000 ₽",
        ],
    ),
]


def desc_nav():
    return (
        '<div class="pdp-desc-nav">'
        + "".join(f'<a href="#d{i}">{t}</a>' for i, (t, _) in enumerate(DESC, 1))
        + "</div>"
    )


def desc_groups(prefix="d", columns=False):
    out = []
    for i, (title, items) in enumerate(DESC, 1):
        out.append(
            f'<ul class="desc-list desc-group" id="{prefix}{i}">'
            + "".join(f"<li>{x}</li>" for x in items)
            + "</ul>"
        )
    return (
        f'<div class="{"v-desc-2col" if columns else "v-desc"}">'
        + "".join(out)
        + "</div>"
    )


def order_block(compact=False):
    return f"""
        <div class="order">
          <div class="order-row">
            <label class="sel"><span>Размер</span>
              <select class="o-size"><option>Не выбран</option><option>42</option><option>44</option><option>46</option></select>
            </label>
            <label class="sel"><span>Рост, см</span>
              <select class="o-height"><option>Не выбран</option><option>164</option><option>170</option></select>
            </label>
          </div>
          <label class="order-check">
            <input type="checkbox" class="o-mt"><span>Индивидуальный пошив по моим меркам (+2 000 ₽)</span>
          </label>
          <div class="order-actions">
            <a class="btn o-vk" target="_blank" rel="noopener noreferrer">Написать в VK</a>
            <a class="btn btn-outline o-tg" target="_blank" rel="noopener noreferrer">Написать в Telegram</a>
          </div>
          <p class="order-hint">Цвет и наличие уточним в сообщении. Изготовление 2–3 дня.</p>
        </div>"""


def related_block(items, cls="modal-rel", count=5):
    cards = []
    for pid in REL_IDS[:count]:
        it = items[pid]
        hexv = COLORS_HEX[it["color"]]
        ph = it["photos"][0]
        cards.append(f"""
          <a class="modal-rel-card" href="product/{pid}">
            <span class="modal-rel-img" style="--ph:{hexv}">
              <picture><source srcset="{ph.rsplit(".", 1)[0]}.webp" type="image/webp">
              <img src="{ph}" alt="{it["name"]}" loading="lazy"></picture>
            </span>
            <span class="modal-rel-name">{it["name"]}</span>
            <span class="modal-rel-price">{fmt(it["price"])}</span>
          </a>""")
    return f"""
      <div class="{cls}">
        <h4 class="pdp-desc-h">Похожие модели</h4>
        <div class="modal-rel-row">{"".join(cards)}</div>
      </div>"""


def secondary_actions():
    return """
        <div class="modal-actions">
          <a class="btn btn-outline" target="_blank" rel="noopener noreferrer" href="#">Карточка в VK</a>
          <a class="btn btn-outline" target="_blank" rel="noopener noreferrer" href="#">{pin} Смотреть в Pinterest</a>
          <a class="btn btn-outline" href="#">Страница товара</a>
        </div>""".replace("{pin}", PIN_LOGO)


# ---------------- варианты ----------------


def variant_a(items, p):
    return f"""
    <div class="vA">
      <div class="vA-top">
        <div class="vA-photo">
          {photo_block(PID, p["photos"])}
        </div>
        <div class="vA-info">
          <div class="modal-cat">Спортивные костюмы · Женское</div>
          <div class="modal-name">{p["name"]}</div>
          <div class="vA-price">{fmt(p["price"])}</div>
          {desc_nav()}
          {desc_groups(columns=True)}
          <div class="vA-specs">
            <span>Размеры: 38–58</span>
            <span>Рост: 152–190 см</span>
            <span>Изготовление: 2–3 дня</span>
            <span>Цвет: {COLOR_NAME[p["color"]]}</span>
          </div>
        </div>
      </div>
      <div class="vA-bar">
        <div class="vA-bar-order">
          <label class="sel"><span>Размер</span>
            <select class="o-size"><option>Не выбран</option><option>42</option><option>44</option><option>46</option></select>
          </label>
          <label class="sel"><span>Рост, см</span>
            <select class="o-height"><option>Не выбран</option><option>164</option><option>170</option></select>
          </label>
          <label class="order-check">
            <input type="checkbox" class="o-mt"><span>Индивидуальный пошив по моим меркам (+2 000 ₽)</span>
          </label>
          <div class="vA-bar-cta">
            <a class="btn o-vk" target="_blank" rel="noopener noreferrer">Написать в VK</a>
            <a class="btn btn-outline o-tg" target="_blank" rel="noopener noreferrer">Telegram</a>
          </div>
        </div>
        {secondary_actions()}
      </div>
      {related_block(items, cls="vA-rel")}
    </div>"""


def variant_b(items, p):
    return f"""
    <div class="vB">
      <div class="vB-left">
        {photo_block(PID, p["photos"])}
        {chart_block()}
      </div>
      <div class="vB-right">
        <div class="modal-cat">Спортивные костюмы · Женское</div>
        <div class="modal-name">{p["name"]}</div>
        <div class="modal-price">{fmt(p["price"])}</div>
        {desc_nav()}
        {desc_groups()}
        <div class="modal-specs">
          <div>Размеры: 38–58 · Рост: 152–190 см</div>
          <div>Изготовление: 2–3 дня</div>
          <div>Индивидуальный пошив: +2 000 ₽</div>
          <div>Цвет: {COLOR_NAME[p["color"]]}</div>
        </div>
        {order_block()}
        {secondary_actions()}
      </div>
      {related_block(items, cls="vB-rel")}
    </div>"""


def variant_c(items, p):
    return f"""
    <div class="vC">
      <div class="vC-top">
        <div class="vC-img">
          <picture><source srcset="{p["photos"][0].rsplit(".", 1)[0]}.webp" type="image/webp">
          <img src="{p["photos"][0]}" alt="{p["name"]}"></picture>
          <span class="pdp-counter">1/{len(p["photos"])}</span>
        </div>
        <div class="vC-info">
          <div class="modal-cat">Спортивные костюмы · Женское</div>
          <div class="modal-name">{p["name"]}</div>
          <div class="vC-price">{fmt(p["price"])}</div>
          <div class="modal-specs vC-specs">
            <div>Размеры: 38–58 · Рост: 152–190 см</div>
            <div>Изготовление: 2–3 дня</div>
          </div>
          <div class="order-actions">
            <a class="btn o-vk" target="_blank" rel="noopener noreferrer">Написать в VK</a>
            <a class="btn btn-outline o-tg" target="_blank" rel="noopener noreferrer">Telegram</a>
          </div>
        </div>
      </div>
      {desc_nav()}
      {desc_groups(prefix="c")}
      {secondary_actions()}
      {related_block(items, count=4)}
    </div>"""


# ---------------- стили ----------------

BASE_CSS = """
  .modal-window { overflow: hidden; }
  .pdp-nav { position:absolute; top:50%; transform:translateY(-50%); width:38px; height:38px;
    border-radius:50%; background:rgba(20,19,18,.55); border:1px solid rgba(255,250,244,.35);
    color:var(--cream); display:flex; align-items:center; justify-content:center; cursor:pointer; z-index:2; }
  .pdp-nav svg { width:20px; height:20px; }
  .pdp-nav-prev { left:10px; } .pdp-nav-next { right:10px; }
  .pdp-counter { position:absolute; right:10px; bottom:10px; background:rgba(20,19,18,.6);
    color:var(--cream); font-size:12px; padding:3px 9px; border-radius:999px; z-index:2; }
  .pdp-desc-nav { display:flex; gap:8px; flex-wrap:wrap; margin:2px 0 16px; }
  .pdp-desc-nav a { font-size:12px; letter-spacing:.04em; text-transform:uppercase; color:var(--muted);
    border:1px solid var(--line); border-radius:999px; padding:5px 12px; text-decoration:none; }
  .desc-group { margin-bottom: 14px; }
  .modal-rel-row { display:flex; gap:10px; overflow-x:auto; padding-bottom:4px; }
  .modal-rel-card { flex:0 0 132px; display:flex; flex-direction:column; gap:4px; text-decoration:none;
    color:var(--cream); background:var(--card); border:1px solid var(--line); border-radius:12px; padding:8px; }
  .modal-rel-img { position:relative; display:block; width:100%; aspect-ratio:3/4; border-radius:8px;
    overflow:hidden; background:var(--ph,#888); }
  .modal-rel-img picture { position:absolute; inset:0; display:block; }
  .modal-rel-img img { width:100%; height:100%; object-fit:cover; }
  .modal-rel-name { font-size:12px; line-height:1.3; color:var(--cream); display:-webkit-box;
    -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; min-height:47px; }
  .modal-rel-price { font-size:13px; color:var(--beige); font-weight:600; }
  .order { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:14px 16px; }
  .order-row { display:flex; gap:12px; }
  .order .sel { flex:1; }
  .order .sel span { display:block; font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin-bottom:4px; }
  .order select { width:100%; background:#141312; color:var(--cream); border:1px solid var(--line);
    border-radius:10px; padding:9px 10px; font-size:14px; }
  .order-check { display:flex; gap:8px; align-items:flex-start; font-size:13px; color:var(--muted); margin:12px 0 12px; }
  .order-actions { display:flex; gap:10px; }
  .order-actions .btn { flex:1; text-align:center; }
  .order-hint { font-size:12px; color:var(--muted); margin:10px 0 0; line-height:1.5; }
  .modal-actions { display:flex; gap:10px; flex-wrap:wrap; }
  .modal-actions .btn { flex:1; text-align:center; font-size:14px; padding:11px 14px; }
"""

CSS_A = (
    BASE_CSS
    + """
  .modal-window { max-width: 900px; }
  .vA-top { display:grid; grid-template-columns: 1fr 1.05fr; gap:28px; align-items:start; }
  .vA-photo .modal-img { aspect-ratio:3/4; max-height:560px; }
  .vA-photo .thumbs { margin-top:10px; }
  .vA-info .modal-name { font-size:23px; line-height:1.22; margin:6px 0 6px; }
  .vA-price { font-size:24px; font-weight:700; color:var(--beige); margin-bottom:14px; }
  .v-desc-2col { columns:2; column-gap:24px; }
  .v-desc-2col .desc-list { break-inside:avoid; }
  .vA-specs { display:flex; flex-wrap:wrap; gap:6px 8px; margin-top:6px; }
  .vA-specs span { font-size:12px; color:var(--muted); border:1px solid var(--line);
    border-radius:999px; padding:4px 11px; }
  .vA-bar { margin-top:22px; padding-top:18px; border-top:1px solid var(--line); }
  .vA-bar-order { display:grid; grid-template-columns:140px 140px 1fr auto; gap:14px; align-items:end; }
  .vA-bar-order .sel span { display:block; font-size:11px; letter-spacing:.06em;
    text-transform:uppercase; color:var(--muted); margin-bottom:5px; }
  .vA-bar-order select { width:100%; background:#141312; color:var(--cream); border:1px solid var(--line);
    border-radius:10px; padding:10px 12px; font-size:14px; }
  .vA-bar-order .order-check { margin:0; align-items:center; padding-bottom:10px; }
  .vA-bar-cta { display:flex; gap:10px; }
  .vA-bar-cta .btn { text-align:center; white-space:nowrap; }
  .vA-bar .modal-actions { margin-top:14px; }
  .vA-rel { margin-top:20px; padding-top:18px; border-top:1px solid var(--line); }
  .vA-rel .modal-rel-row { display:grid; grid-template-columns:repeat(5,1fr); gap:12px; overflow:visible; }
  .vA-rel .modal-rel-card { width:auto; }
  .vA-rel .pdp-desc-h { margin:0 0 10px; font-size:15px; color:var(--cream); }
  @media (max-width:760px){
    .modal-window { max-height:92vh; padding:16px; }
    .vA-top { grid-template-columns:1fr; }
    .vA-photo .modal-img { max-height:none; }
    .v-desc-2col { columns:1; }
    .vA-bar-order { grid-template-columns:1fr 1fr; }
    .vA-bar-order .order-check { grid-column:1 / -1; }
    .vA-bar-cta { grid-column:1 / -1; }
    .vA-bar-cta .btn { flex:1; }
    .vA-rel .modal-rel-row { grid-template-columns:repeat(2,1fr); }
  }
"""
)

CSS_B = (
    BASE_CSS
    + """
  .modal-window { max-width: 980px; }
  .vB { display:grid; grid-template-columns:1.05fr 1fr; gap:26px; align-items:start; }
  .vB-left .modal-img { aspect-ratio:3/4; max-height:520px; }
  .vB-right .modal-name { font-size:22px; margin:6px 0 4px; }
  .vB-right .modal-price { font-size:22px; font-weight:700; color:var(--beige); margin-bottom:12px; }
  .vB-right .desc-list { font-size:14px; }
  .vB-right .order { margin-top:14px; }
  .vB-right .modal-actions { margin-top:14px; }
  .vB-rel { grid-column:1 / -1; margin-top:22px; padding-top:18px; border-top:1px solid var(--line); }
  .vB-rel .modal-rel-row { display:grid; grid-template-columns:repeat(5,1fr); gap:12px; overflow:visible; }
  .vB-rel .modal-rel-card { width:auto; }
  .vB-rel .pdp-desc-h { margin:0 0 10px; font-size:15px; color:var(--cream); }
  @media (max-width:760px){
    .modal-window { max-height:92vh; padding:16px; }
    .vB { grid-template-columns:1fr; }
    .vB-rel .modal-rel-row { grid-template-columns:repeat(2,1fr); }
  }
"""
)

CSS_C = (
    BASE_CSS
    + """
  .modal-window { max-width: 560px; }
  .vC-top { display:grid; grid-template-columns:158px 1fr; gap:16px; align-items:start; }
  .vC-info .order-actions .btn { white-space:nowrap; font-size:14px; padding:11px 16px; }
  .vC-img { position:relative; border-radius:12px; overflow:hidden; aspect-ratio:3/4; background:var(--card); }
  .vC-img picture { position:absolute; inset:0; display:block; }
  .vC-img img { width:100%; height:100%; object-fit:cover; }
  .vC-info .modal-name { font-size:17px; line-height:1.25; margin:4px 0 6px; }
  .vC-price { font-size:20px; font-weight:700; color:var(--beige); margin-bottom:10px; }
  .vC-specs { font-size:13px; margin-bottom:12px; }
  .vC .pdp-desc-nav { margin:16px 0 12px; }
  .vC .desc-list { font-size:14px; }
  .vC .modal-actions { margin-top:14px; }
  .vC .modal-rel { margin-top:16px; }
  .vC .pdp-desc-h { margin:0 0 10px; font-size:15px; color:var(--cream); }
  @media (max-width:760px){
    .modal-window { max-height:92vh; padding:16px; }
    .vC-top { grid-template-columns:118px 1fr; }
  }
"""
)


def main():
    items = load_data()
    p = items[PID]
    index = (SITE / "index.html").read_text(encoding="utf-8")
    variants = {
        "A": (variant_a(items, p), CSS_A),
        "B": (variant_b(items, p), CSS_B),
        "C": (variant_c(items, p), CSS_C),
    }
    for key, (html, css) in variants.items():
        page = index.replace(
            '<div class="modal" id="modal" hidden>', '<div class="modal" id="modal">'
        )
        page = re.sub(
            r'<div class="modal-body" id="modal-body"></div>',
            f'<div class="modal-body" id="modal-body">{html}</div>',
            page,
        )
        page = page.replace("</head>", f"<style>\n{css}\n</style>\n</head>")
        (SITE / f"_v{key}.html").write_text(page, encoding="utf-8")
        print("создан", f"site/_v{key}.html")


if __name__ == "__main__":
    main()
