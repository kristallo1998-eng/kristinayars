#!/usr/bin/env python3
"""Полная пересборка сайта: каталог → страницы товаров → блог → sitemap.

python3 tools/build_all.py            # пересобрать в корне проекта
python3 tools/build_all.py --out site # и собрать готовый сайт в site/
                                      # (нужно для Cloudflare Pages / GitHub Pages)
"""

import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent

SITE_FILES = [
    "index.html",
    "404.html",
    "faq.html",
    "materials.html",
    "sizes.html",
    "rss.xml",
    "robots.txt",
    "sitemap.xml",
    "_headers",
    "site.webmanifest",
    "favicon.ico",
    "favicon.png",
    "pinterest-catalog.csv",
    "pinterest-catalog.tsv",
    "gmc-feed.xml",
    "yml-feed.xml",
]
# файлы подтверждения прав в вебмастерах (по коду из панели)
VERIFY_FILES = sorted(ROOT.glob("google*.html")) + sorted(ROOT.glob("zen*.html"))
SITE_DIRS = [
    "js",
    "css",
    "images",
    "product",
    "category",
    "collections",
    "blog",
    "offer",
    "privacy",
    "personal-data",
    "order",
    "delivery",
    "returns",
    "warranty",
    "reviews",
]


def collect(out: Path):
    """Копирует собранный сайт в отдельный каталог — то, что отдаём хостингу."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name in SITE_FILES:
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, out / name)
    for src in VERIFY_FILES:
        shutil.copy2(src, out / src.name)
    # публичный ключ IndexNow (по нему поисковики проверяют права на отправку)
    # Приоритет: tools/.indexnow-key (если есть); иначе — отслеживаемый корневой файл вида <hex>.txt
    key = ROOT / "tools" / ".indexnow-key"
    key_text = ""
    if key.exists():
        # по спецификации IndexNow в файле должен быть только ключ — без перевода строки
        key_text = key.read_text(encoding="utf-8").strip()
    if not key_text:
        for p in ROOT.glob("*.txt"):
            if re.fullmatch(r"[0-9a-f]+\.txt", p.name):
                key_text = p.stem
                break
    if key_text:
        (out / f"{key_text}.txt").write_text(key_text, encoding="utf-8")
        print(f"Ключ IndexNow в комплекте: {key_text}.txt")
    for name in SITE_DIRS:
        src = ROOT / name
        if src.exists():
            shutil.copytree(
                src, out / name, ignore=shutil.ignore_patterns("__pycache__")
            )
    # Cloudflare Pages Function: приёмник заказов Telegram (/api/tg-webhook)
    fn = TOOLS / "tg-relay" / "tg-webhook.js"
    if fn.exists():
        (out / "functions" / "api").mkdir(parents=True, exist_ok=True)
        shutil.copy2(fn, out / "functions" / "api" / "tg-webhook.js")
    # Cloudflare Pages Function: приёмник заказов VK (/api/vk-callback)
    fn = TOOLS / "vk-relay" / "vk-callback.js"
    if fn.exists():
        (out / "functions" / "api").mkdir(parents=True, exist_ok=True)
        shutil.copy2(fn, out / "functions" / "api" / "vk-callback.js")
    # 301 с *.html на «чистые» URL: canonical, sitemap и внутренние ссылки
    # уже без .html, но Cloudflare Pages отдаёт оба варианта как 200.
    # Иначе поисковики видят дубли, а GA4/Метрика раздваивают статистику.
    rules = ["# Сгенерировано tools/build_all.py: *.html → чистый URL"]
    for html in sorted(out.rglob("*.html")):
        rel = html.relative_to(out).as_posix()
        if rel == "404.html" or rel.startswith(("google", "zen")):
            continue  # служебные файлы должны открываться напрямую
        if rel.endswith("/index.html"):
            dst = "/" + rel[: -len("index.html")]
        elif rel == "index.html":
            dst = "/"
        else:
            dst = "/" + rel[: -len(".html")]
        rules.append(f"/{rel} {dst} 301")
    # старые страницы модалок/превью из GA4 — 404 в поиске и раздвоение статистики
    for legacy in ("preview-modal", "preview-modal-expanded"):
        rules.append(f"/{legacy} / 301")
        rules.append(f"/{legacy}.html / 301")
    (out / "_redirects").write_text("\n".join(rules) + "\n", encoding="utf-8")
    print(f"Редиректы: {len(rules) - 1} правил (*.html → чистый URL)")

    # метка сборки: меняет хэш HTML, поэтому при каждом деплое файлы
    # загружаются заново (Cloudflare Pages пропускает неизменившиеся файлы,
    # а прерванная загрузка оставляет обрезанный файл)
    stamp = f"<!-- build {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} -->"
    for html in out.rglob("*.html"):
        text = html.read_text(encoding="utf-8")
        text = re.sub(r"<!-- build .*? -->\n?", "", text)
        html.write_text(text.replace("</body>", f"{stamp}\n</body>"), encoding="utf-8")

    print(f"Сайт собран в {out.relative_to(ROOT)}/")


def main():
    out = None
    if "--out" in sys.argv:
        i = sys.argv.index("--out")
        if i + 1 < len(sys.argv):
            out = ROOT / sys.argv[i + 1]

    total = time.monotonic()
    for script in (
        # сначала варианты WebP, затем данные: в data.js попадает карта
        # реально существующих ширин для srcset
        "build_variants.py",
        "build_thumbs.py",
        "build_data.py",
        "build_hero.py",
        "build_pages.py",
        "build_home.py",
        "build_pinterest_feed.py",
        "build_gmc_feed.py",
        "build_yml_feed.py",
        "build_og.py",
        "build_vk_previews.py",
        "build_blog.py",
        "build_seo.py",
        "build_collections.py",
        "build_offer.py",
        "build_docs.py",
        "build_legal.py",
        "build_order.py",
        "fix_img_dims.py",
        "sync_versions.py",
        "fix_nav_tree.py",
    ):
        print(f"→ {script}", flush=True)
        t0 = time.monotonic()
        r = subprocess.run([sys.executable, str(TOOLS / script)])
        if r.returncode:
            sys.exit(r.returncode)
        # время этапа видно сразу — сборка не выглядит «зависшей»
        print(f"   {script}: {time.monotonic() - t0:.1f} с", flush=True)
    if out:
        t0 = time.monotonic()
        collect(out)
        # пост-обработка готовой сборки: инлайн минифицированного CSS,
        # defer для внешних скриптов и SHA-256 в CSP
        r = subprocess.run([sys.executable, str(TOOLS / "optimize_site.py"), str(out)])
        if r.returncode:
            sys.exit(r.returncode)
        print(f"   сборка site/: {time.monotonic() - t0:.1f} с", flush=True)
    print(f"Готово за {time.monotonic() - total:.1f} с", flush=True)


if __name__ == "__main__":
    main()
