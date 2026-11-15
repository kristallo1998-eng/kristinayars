#!/usr/bin/env python3
"""Превью для соцсетей (Open Graph / Twitter) — 1200×630.

    python3 tools/build_og.py

Делает images/og.jpg и images/og.webp из обложки: фото сверху,
подпись с названием бренда и слоганом снизу. Картинка используется
в og:image на главной, в блоге, FAQ, категориях и на странице 404 —
так ссылка в мессенджере выглядит аккуратно в любом мессенджере.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_JPG = ROOT / "images" / "og.jpg"
OUT_WEBP = ROOT / "images" / "og.webp"

W, H = 1200, 630
BG = (46, 45, 43)  # --dark
CREAM = (255, 250, 244)  # --cream
BEIGE = (216, 208, 189)  # --beige

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def main():
    cover = ROOT / "images" / "cover.jpg"
    canvas = Image.new("RGB", (W, H), BG)

    if cover.exists():
        im = Image.open(cover).convert("RGB")
        # кадр 1200×470 сверху — обложка вписывается по ширине
        target_h = 470
        scale = W / im.width
        im = im.resize((W, max(1, round(im.height * scale))), Image.LANCZOS)
        if im.height > target_h:
            top = (im.height - target_h) // 2
            im = im.crop((0, top, W, top + target_h))
        canvas.paste(im, (0, 0))

    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 470, W, H], fill=BG)
    d.text((60, 500), "KRISTINAYARS", font=font(FONT_BOLD, 44), fill=BEIGE)
    d.text(
        (60, 560),
        "Авторский пошив одежды · Санкт-Петербург",
        font=font(FONT_REG, 22),
        fill=CREAM,
    )

    canvas.save(OUT_JPG, "JPEG", quality=86, optimize=True, progressive=True)
    canvas.save(OUT_WEBP, "WEBP", quality=82, method=6)
    print(
        f"Превью: {OUT_JPG.name} ({OUT_JPG.stat().st_size // 1024} КБ), {OUT_WEBP.name}"
    )


if __name__ == "__main__":
    main()
