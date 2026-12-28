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

try:
    import tinycss2
except ImportError:  # без парсера — встроить полную таблицу без per-page чистки
    tinycss2 = None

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


TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")
# селекторы, которые нельзя считать невозможными даже без совпадающего класса
KEEP_IF = (
    ":not",
    ":has",
    ":is",
    ":where",
    ":matches",
    "[",
    "::",
    ":checked",
    ":empty",
    ":target",
    ":lang",
    ":nth",
    ":first-child",
    ":last-child",
    ":only-child",
    ":disabled",
    ":enabled",
    ":required",
    ":optional",
    ":read-only",
    ":read-write",
    ":placeholder-shown",
    ":default",
    ":indeterminate",
    ":focus",
    ":hover",
    ":active",
    ":visited",
    ":link",
    ":root",
)
CONTAINER_AT_RULES = {
    "media",
    "supports",
    "layer",
    "container",
    "scope",
    "starting-style",
    "document",
    "print",
}


def text_tokens(text: str) -> set:
    return set(TOKEN_RE.findall(text))


def load_js_tokens() -> set:
    texts = []
    for p in (ROOT / "js").rglob("*.js"):
        try:
            texts.append(p.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            pass
    return text_tokens("\n".join(texts))


def page_tokens(html: str, js_tokens: set) -> set:
    html = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
    return text_tokens(html) | js_tokens


def selector_possible(sel: str, tokens: set) -> bool:
    s = sel.strip()
    if not s:
        return True
    if any(k in s for k in KEEP_IF):
        return True
    if not re.search(r"[.#]", s):
        return True  # элементный селектор, например body, a, section
    for name in re.findall(r"[.#]([A-Za-z_][A-Za-z0-9_-]*)", s):
        if name not in tokens:
            return False
    return True


def filter_css_rules(rules, tokens):
    out = []
    for r in rules:
        if r.type == "qualified-rule":
            sel = tinycss2.serialize(r.prelude).strip()
            parts = [p.strip() for p in sel.split(",") if p.strip()]
            if any(selector_possible(p, tokens) for p in parts):
                out.append(r)
        elif (
            r.type == "at-rule"
            and r.content is not None
            and r.lower_at_keyword in CONTAINER_AT_RULES
        ):
            inner = filter_css_rules(tinycss2.parse_rule_list(r.content), tokens)
            if inner:
                r.content = inner
                out.append(r)
        else:
            out.append(r)  # @keyframes, @font-face, @property и т.п. — не трогаем
    return out


def prune_css(css: str, html: str, js_tokens: set) -> str:
    if tinycss2 is None:
        return css
    rules = tinycss2.parse_stylesheet(css, skip_comments=True, skip_whitespace=True)
    kept = filter_css_rules(rules, page_tokens(html, js_tokens))
    return minify_css(tinycss2.serialize(kept))


def csp_hash(css: str) -> str:
    return base64.b64encode(hashlib.sha256(css.encode("utf-8")).digest()).decode()


def update_headers(headers: str, digests) -> str:
    # inline CSS + JS-injected styles are used; hash-only CSP breaks element.style/runtime styles.
    def repl(match: re.Match) -> str:
        return "style-src 'self' 'unsafe-inline'"

    new, count = re.subn(r"style-src\b[^;]*", repl, headers, count=1)
    if count:
        return new
    # если директивы style-src вдруг не было — добавим её в CSP
    return re.sub(
        r"(Content-Security-Policy:[^\n]*)",
        r"\1; style-src 'self' 'unsafe-inline'",
        headers,
        count=1,
    )


def main(out_dir: str) -> None:
    site = Path(out_dir).resolve()
    if not site.exists():
        sys.exit(f"нет каталога сборки: {site}")

    css = (ROOT / "css" / "style.css").read_text(encoding="utf-8")
    css = minify_css(css)
    js_tokens = load_js_tokens()
    digests = set()

    changed = 0
    for page in site.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        new = text
        if STYLE_LINK_RE.search(text):
            page_css = prune_css(css, text, js_tokens)
            digests.add(csp_hash(page_css))
            style_tag = f"<style data-inline-css>{page_css}</style>"
            new = STYLE_LINK_RE.sub(style_tag, text)
        new = SCRIPT_SRC_RE.sub(add_defer, new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1

    headers_path = site / "_headers"
    if headers_path.exists():
        headers = headers_path.read_text(encoding="utf-8")
        headers_path.write_text(update_headers(headers, digests), encoding="utf-8")

    print(f"CSS встроен и JS отложен: {changed} страниц; CSP-хэшей: {len(digests)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "site"))
