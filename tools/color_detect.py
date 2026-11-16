#!/usr/bin/env python3
"""Точное определение цвета изделия по студийным фото.

Алгоритм:
  1. Оценка цвета фона — медиана по рамке кадра (учитывает и цветные фоны).
  2. Для каждого пикселя — расстояние до фона; порог «изделие/фон» подбирается
     по методу Отсу (автоматически под разный контраст).
  3. Внутри маски изделия берём не серую медиану, а МОДУ цвета
     (самая частая группа пикселей) и отбрасываем самые тёмные (тени).
  4. Цвета считаются по нескольким фото, результат — голосование.

python3 tools/color_detect.py --sheet
"""

import colorsys
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

COLORS = {
    "white": {"name": "Белый", "hex": "#f2efe9"},
    "black": {"name": "Чёрный", "hex": "#23211f"},
    "beige": {"name": "Бежевый", "hex": "#d9c7ab"},
    "brown": {"name": "Коричневый", "hex": "#7a5a3d"},
    "grey": {"name": "Серый", "hex": "#8d8d8b"},
    "pink": {"name": "Розовый", "hex": "#e8b7c6"},
    "red": {"name": "Красный", "hex": "#b23434"},
}

# доля самых тёмных пикселей маски, которую отбрасываем (тени, складки)
DROP_DARK = 0.18


def _median(values):
    v = sorted(values)
    return v[len(v) // 2]


def _otsu(values):
    """Порог по методу Отсу для одномерного массива."""
    if not values:
        return 0
    hist = [0] * 256
    for v in values:
        hist[min(255, max(0, int(v)))] += 1
    total = len(values)
    sum_all = sum(i * c for i, c in enumerate(hist))
    sum_b = 0.0
    w_b = 0
    best_var, best_t = -1.0, 128
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best_var:
            best_var, best_t = var, t
    return best_t


def _bg_color(px, w, h):
    """Цвет фона — медиана по рамке кадра."""
    pad_x, pad_y = max(2, w // 8), max(2, h // 8)
    pts = []
    for y in range(h):
        for x in range(w):
            if x < pad_x or x >= w - pad_x or y < pad_y or y >= h - pad_y:
                pts.append(px[x, y])
    if not pts:
        return (128, 128, 128)
    return (
        _median([p[0] for p in pts]),
        _median([p[1] for p in pts]),
        _median([p[2] for p in pts]),
    )


def _mode_color(pixels):
    """Самая частая цветовая группа (после отбрасывания самых тёмных)."""
    if not pixels:
        return None
    pixels = sorted(pixels, key=lambda p: 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2])
    cut = int(len(pixels) * DROP_DARK)
    pixels = pixels[cut:]
    if not pixels:
        pixels = sorted(pixels, key=lambda p: sum(p))
    bins = {}
    for p in pixels:
        key = (p[0] >> 4, p[1] >> 4, p[2] >> 4)
        bins.setdefault(key, []).append(p)
    # берём самую частую группу; при равенстве — самую светлую
    best_key = max(bins, key=lambda k: (len(bins[k]), sum(bins[k][0])))
    group = bins[best_key]
    return (
        _median([p[0] for p in group]),
        _median([p[1] for p in group]),
        _median([p[2] for p in group]),
    )


def photo_color(path: Path):
    """(rgb, доля_изделия) по одному фото или (None, 0.0)."""
    try:
        im = Image.open(path).convert("RGB").resize((120, 144), Image.LANCZOS)
    except Exception:
        return None, 0.0
    px = im.load()
    w, h = im.size
    br, bg, bb = _bg_color(px, w, h)
    dists, coords = [], []
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = ((r - br) ** 2 + (g - bg) ** 2 + (b - bb) ** 2) ** 0.5
            dists.append(d)
            coords.append((r, g, b))
    t = _otsu(dists)
    if t < 8:
        t = 14
    mask = [c for c, d in zip(coords, dists) if d > t]
    if len(mask) < w * h * 0.03:
        return None, len(mask) / float(w * h)
    rgb = _mode_color(mask)
    return rgb, len(mask) / float(w * h)


def classify(r, g, b):
    """RGB → цвет палитры бренда."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hd = h * 360

    if v < 0.33:
        return "black"
    if s < 0.11:  # нейтральный (серый/белый/чёрный)
        if v > 0.78:
            return "white"
        if v < 0.42:
            return "black"
        return "grey"
    if hd >= 338 or hd < 12:  # красный
        return "red"
    if hd >= 312:  # розовый
        return "pink"
    if hd < 70:  # тёплые: коричневый / бежевый
        if v < 0.52:
            return "brown"
        return "beige"
    if v > 0.82 and s < 0.18:  # почти белый с лёгким тоном
        return "white"
    return "grey"  # зелёный, синий и прочее — вне палитры


def detect(item, max_photos=5):
    """Цвет товара по нескольким фото."""
    votes, details = {}, []
    for rel in item["photos"][:max_photos]:
        rgb, share = photo_color(ROOT / rel)
        if rgb is None:
            details.append((rel, None, share))
            continue
        c = classify(*rgb)
        votes[c] = votes.get(c, 0) + 1
        details.append((rel, rgb, share))
    if not votes:
        return None, details
    best = max(
        votes.items(),
        key=lambda kv: (
            kv[1],
            max(
                (s for rel, rgb, s in details if rgb and classify(*rgb) == kv[0]),
                default=0,
            ),
        ),
    )
    return best[0], details


def main():
    items = json.loads((ROOT / "data" / "vk-items.json").read_text(encoding="utf-8"))
    rows = []
    for it in items:
        color, details = detect(it)
        rows.append((it, color, details))
        rgb = None
        for rel, c, s in details:
            if c is not None:
                rgb = c
                break
        share = details[0][2] if details else 0
        print(
            f"{it['id']:>9}  {str(color):<7} rgb={rgb} доля={share:.2f}  "
            f"{COLORS[color]['name'] if color else '-':<10} {it['title'][:44]}"
        )
    if "--sheet" in sys.argv:
        from PIL import ImageDraw, ImageFont

        cols, tw, th = 6, 220, 290
        rowsn = (len(rows) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rowsn * th), (46, 45, 43))
        d = ImageDraw.Draw(sheet)
        try:
            fb = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14
            )
            fs = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11
            )
        except Exception:
            fb = fs = ImageFont.load_default()
        for i, (it, color, details) in enumerate(rows):
            x, y = (i % cols) * tw, (i // cols) * th
            if it["photos"]:
                im = Image.open(ROOT / it["photos"][0]).convert("RGB")
                im = im.resize((tw, int(tw * im.height / im.width)), Image.LANCZOS)
                sheet.paste(im, (x, y))
            d.rectangle([x + 2, y + 2, x + 40, y + 22], fill=(0, 0, 0))
            d.text((x + 6, y + 4), str(it["id"]), font=fb, fill=(255, 90, 90))
            d.text((x + 6, y + 30), it["title"][:30], font=fs, fill=(255, 250, 244))
            d.text((x + 6, y + 46), it["title"][30:60], font=fs, fill=(255, 250, 244))
            name = COLORS[color]["name"] if color else "—"
            d.text((x + 6, y + 62), "ЦВЕТ: " + name, font=fb, fill=(255, 220, 120))
        out = Path("/tmp/opencode/color-sheet3.jpg")
        sheet.save(out, quality=88)
        print("\nконтрольный лист:", out, sheet.size)


if __name__ == "__main__":
    main()
