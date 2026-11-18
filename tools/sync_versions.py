#!/usr/bin/env python3
"""Синхронизирует версии кеш-бастинга (?v=N) во всех html сайта с index.html.

index.html — источник правды: при изменении css/js поднимайте версию в нём,
этот скрипт разнесёт её на все страницы (товары, категории, блог, юридические…).

    python3 tools/sync_versions.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSET_RE = re.compile(r"((?:css|js)/[A-Za-z0-9_.-]+\?v=)(\d+)")


def main():
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    # карта «файл → версия» из index.html (css/style.css?v=54, js/app.js?v=37 …)
    versions = {m.group(1).split("/")[-1]: m.group(2) for m in ASSET_RE.finditer(index)}

    changed = 0
    for html in ROOT.rglob("*.html"):
        rel = html.relative_to(ROOT)
        if rel.parts[0] in ("site", "tools", "node_modules") or rel.parts[0].startswith(
            "."
        ):
            continue
        text = html.read_text(encoding="utf-8")
        new, n = ASSET_RE.subn(
            lambda m: m.group(1) + versions.get(m.group(1).split("/")[-1], m.group(2)),
            text,
        )
        if n and new != text:
            html.write_text(new, encoding="utf-8")
            changed += 1
    print(
        f"sync_versions: версии выровнены в {changed} файлах (по index.html: {versions})"
    )


if __name__ == "__main__":
    main()
