#!/usr/bin/env python3
"""Пост-обработка собранного сайта: инлайн CSS и defer для JS.

Запускается автоматически из build_all.py после сборки site/.

Что делает:
  • минифицирует css/style.css и встраивает его в каждую HTML-страницу;
  • убирает блокирующий запрос CSS и повторную загрузку стилей;
  • добавляет defer к внешним <script src>, чтобы они скачивались
    параллельно и не задерживали разбор HTML;
  • добавляет SHA-256 встроенного CSS в Content-Security-Policy в _headers.

Оригинальные css/style.css и HTML-шаблоны не изменяются.
"""

import base64
import hashlib
import re
import sys
from pathlib import Path

try:
    import rcssmin
except ImportError:  # без пакета CSS всё равно встроится, просто без минификации
    rcssmin = None

ROOT = Path(__file__).resolve().parent.parent
STYLE_LINK_RE = re.compile(
    r'<link\b[^>]*\bhref=["\'](?:\.\./|/)?css/style\.css(?:\?v=\d+)?["\'][^>]*>',
    re.I,
)
SCRIPT_SRC_RE = re.compile(r"<script\b([^>]*\bsrc\s*=[^>]*)>", re.I)


def minify_css(css: str) -> str:
    if rcssmin is not None:
        return rcssmin.cssmin(css, keep_bang_comments=False)
    # запасной вариант: только комментарии и лишние пробелы, без риска
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.sub(r"\s+", " ", css).strip()


def add_defer(match: re.Match) -> str:
    attrs = match.group(1)
    if re.search(r"\b(?:defer|async)\b", attrs, re.I):
        return match.group(0)
    return f"<script{attrs} defer>"


def update_headers(headers: str, digest: str) -> str:
    # в style-src оставляем 'self' и ровно один актуальный хэш встроенного CSS
    def repl(match: re.Match) -> str:
        return f"style-src 'self' 'sha256-{digest}'"

    new, count = re.subn(r"style-src\b[^;]*", repl, headers, count=1)
    if count:
        return new
    # если директивы style-src вдруг не было — добавим её в CSP
    return re.sub(
        r"(Content-Security-Policy:[^\n]*)",
        rf"\1; style-src 'self' 'sha256-{digest}'",
        headers,
        count=1,
    )


def main(out_dir: str) -> None:
    site = Path(out_dir).resolve()
    if not site.exists():
        sys.exit(f"нет каталога сборки: {site}")

    css = (ROOT / "css" / "style.css").read_text(encoding="utf-8")
    css = minify_css(css)
    digest = base64.b64encode(hashlib.sha256(css.encode("utf-8")).digest()).decode()
    style_tag = f"<style data-inline-css>{css}</style>"

    changed = 0
    for page in site.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        new = STYLE_LINK_RE.sub(style_tag, text)
        new = SCRIPT_SRC_RE.sub(add_defer, new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1

    headers_path = site / "_headers"
    if headers_path.exists():
        headers = headers_path.read_text(encoding="utf-8")
        headers_path.write_text(update_headers(headers, digest), encoding="utf-8")

    print(f"CSS встроен и JS отложен: {changed} страниц")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "site"))
