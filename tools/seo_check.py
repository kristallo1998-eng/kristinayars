#!/usr/bin/env python3
"""SEO-аудит статического сайта: мета-теги, разметка, ссылки, дубли.

    python3 tools/seo_check.py            # отчёт
    python3 tools/seo_check.py --strict   # ненулевой код возврата при ошибках

Проверяет все страницы: index.html, faq.html, 404.html, category/*.html, product/*.html.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TITLE_MIN, TITLE_MAX = 30, 70
DESC_MIN, DESC_MAX = 70, 160


def pages():
    out = [
        ROOT / "index.html", ROOT / "faq.html", ROOT / "404.html",
        ROOT / "materials.html", ROOT / "sizes.html",
    ]
    out += sorted((ROOT / "category").glob("*.html"))
    out += sorted((ROOT / "product").glob("*.html"))
    out += sorted((ROOT / "blog").glob("*.html"))
    return [p for p in out if p.exists()]


def one(pattern, text, flags=re.S):
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else ""


def audit(path):
    s = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT)
    issues = []

    title = one(r"<title>(.*?)</title>", s)
    desc = one(r'<meta name="description" content="([^"]*)"', s)
    canonical = one(r'<link rel="canonical" href="([^"]*)"', s)
    robots = one(r'<meta name="robots" content="([^"]*)"', s)
    h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    imgs = re.findall(r"<img\b[^>]*>", s)
    no_alt = [i for i in imgs if "alt=" not in i]
    ld = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)

    if path.name != "404.html":
        if not title:
            issues.append("нет <title>")
        elif not (TITLE_MIN <= len(title) <= TITLE_MAX):
            issues.append(f"длина title {len(title)} (норма {TITLE_MIN}–{TITLE_MAX})")
        if not desc:
            issues.append("нет description")
        elif not (DESC_MIN <= len(desc) <= DESC_MAX):
            issues.append(
                f"длина description {len(desc)} (норма {DESC_MIN}–{DESC_MAX})"
            )
        if not canonical:
            issues.append("нет canonical")
        elif "kristinayars.ru" not in canonical:
            issues.append(f"canonical указывает на другой домен: {canonical}")
        if len(h1) != 1:
            issues.append(f"h1 на странице: {len(h1)} (нужен 1)")
        if "noindex" in robots:
            issues.append("страница закрыта от индексации (noindex)")
    if no_alt:
        issues.append(f"изображений без alt: {len(no_alt)}")
    for block in ld:
        try:
            json.loads(block)
        except json.JSONDecodeError as e:
            issues.append(f"битая JSON-LD разметка: {e}")

    return {
        "path": str(rel),
        "title": title,
        "desc": desc,
        "canonical": canonical,
        "issues": issues,
        "h1": len(h1),
        "imgs": len(imgs),
        "ld": len(ld),
    }


def main():
    strict = "--strict" in sys.argv
    rows = [audit(p) for p in pages()]

    titles = Counter(r["title"] for r in rows if r["title"])
    descs = Counter(r["desc"] for r in rows if r["desc"])

    print(f"Страниц: {len(rows)}\n")
    problems = 0
    for r in rows:
        if r["issues"]:
            problems += 1
            print(f"⚠ {r['path']}")
            for i in r["issues"]:
                print(f"    - {i}")
    for t, n in titles.items():
        if n > 1:
            problems += 1
            print(f"⚠ дублирующийся title ({n} раз): {t[:70]}")
    for d, n in descs.items():
        if n > 1:
            problems += 1
            print(f"⚠ дублирующийся description ({n} раз): {d[:70]}")

    total_issues = sum(len(r["issues"]) for r in rows)
    print(
        f"\nИтого: страниц {len(rows)}, страниц с замечаниями {problems}, "
        f"замечаний {total_issues}"
    )
    print(
        f"Проверено: title {len(titles)}, description {len(descs)}, "
        f"JSON-LD блоков {sum(r['ld'] for r in rows)}, изображений {sum(r['imgs'] for r in rows)}"
    )
    if not problems:
        print("Ошибок не найдено.")

    if strict and total_issues:
        sys.exit(1)


if __name__ == "__main__":
    main()
