#!/usr/bin/env python3
"""Заменяет шапку <header class="nav">...</header> на общую (с деревом каталога)
во всех HTML-файлах, у которых нет nav-catalog-toggle (nav-catalog-toggle).

Общая нав берётся из tools/nav_html.py (NAV). Ссылок в ней абсолютные ("/#how" и т.п.),
что корректно для всех страниц, т.к. сайт доступен с корня домена.
"""
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent

sys.path.insert(0, str(TOOLS))
from nav_html import NAV  # noqa: E402

NAV_RE = re.compile(r"<header class=\"nav\">.*?</header>", re.S)


def main():
    changed = []
    for p in ROOT.rglob("*.html"):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in ("site", "tools", "node_modules") or rel.parts[0].startswith("."):
            continue
        try:
            s = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if "nav-catalog-toggle" in s or "<header class=\"nav\">" not in s:
            continue
        new, n = NAV_RE.subn(NAV, s, count=1)
        if n:
            p.write_text(new, encoding="utf-8")
            changed.append(str(rel))
    print(f"fix_nav_tree: заменено {len(changed)} файлов")
    for c in changed:
        print(" ", c)


if __name__ == "__main__":
    main()
