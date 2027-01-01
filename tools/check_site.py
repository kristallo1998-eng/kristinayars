#!/usr/bin/env python3
"""Быстрая проверка собранного сайта (site/) перед деплоем."""

from pathlib import Path
import json, sys, re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "site")


def resolve_local(page: Path, ref: str):
    raw = ref.strip()
    ref_path = raw.split("#", 1)[0].split("?", 1)[0].strip()
    frag = raw.split("#", 1)[1] if "#" in raw else None
    if not ref_path and frag is not None:
        # same-page anchor
        return page, frag
    if not ref_path or ref_path.startswith(
        ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")
    ):
        return None
    if ref_path.startswith("//"):
        return None
    ref_path = unquote(ref_path)
    if ref_path.startswith("/"):
        target = SITE / ref_path.lstrip("/")
    else:
        target = page.parent / ref_path
    try:
        target = target.resolve()
        target.relative_to(SITE.resolve())
    except Exception:
        return None
    return target, frag


def has_id(html: str, frag: str) -> bool:
    if not frag:
        return True
    f = re.escape(frag)
    return (
        re.search(rf'\bid=["\']{f}["\']', html) is not None
        or re.search(rf'\bname=["\']{f}["\']', html) is not None
    )


def main():
    errs = []
    req = [
        "index.html",
        "404.html",
        "robots.txt",
        "sitemap.xml",
        "_headers",
        "order/index.html",
    ]
    for r in req:
        if not (SITE / r).exists():
            errs.append(f"нет файла: {r}")
    idx = (
        (SITE / "index.html").read_text(encoding="utf-8", errors="ignore")
        if (SITE / "index.html").exists()
        else ""
    )
    for needle, msg in [
        ("<title", "нет <title> на главной"),
        ('name="description"', "нет meta description на главной"),
        ('rel="canonical"', "нет canonical на главной"),
        ('lang="ru"', "нет lang=ru на главной"),
    ]:
        if needle not in idx:
            errs.append(msg)
    sm = (
        (SITE / "sitemap.xml").read_text(encoding="utf-8", errors="ignore")
        if (SITE / "sitemap.xml").exists()
        else ""
    )
    # карта ширин фото: браузер не должен получать несуществующие варианты
    data_js = (
        (SITE / "js" / "data.js").read_text(encoding="utf-8", errors="ignore")
        if (SITE / "js" / "data.js").exists()
        else ""
    )
    m = re.search(r"window\.PHOTO_WIDTHS = (\{.*?\});\n", data_js, re.S)
    if not m:
        errs.append("нет window.PHOTO_WIDTHS в js/data.js")
    else:
        try:
            widths = json.loads(m.group(1))
        except ValueError as e:
            errs.append(f"PHOTO_WIDTHS: некорректный JSON ({e})")
            widths = {}
        for key, info in widths.items():
            for w in info.get("v", []):
                if not (SITE / f"{key}_{w}.webp").exists():
                    errs.append(f"PHOTO_WIDTHS: нет файла {key}_{w}.webp")
    urls = len(re.findall(r"<loc>", sm))
    if urls < 10:
        errs.append(f"подозрительно мало URL в sitemap: {urls}")
    # фид Google Merchant Center: валидный XML, товары совпадают с каталогом
    feed_path = SITE / "gmc-feed.xml"
    if feed_path.exists():
        try:
            import xml.etree.ElementTree as ET

            G = "{http://base.google.com/ns/1.0}"
            root = ET.parse(feed_path).getroot()
            items = root.findall(".//item")
            n_prod = len(list((SITE / "product").glob("*.html")))
            # в фиде могут быть варианты одного товара (id вида 99000004-20)
            base_ids = set()
            for it in items:
                gid = (it.findtext(f"{G}id") or "").strip()
                base_ids.add(gid.rsplit("-", 1)[0] if "-" in gid else gid)
            page_ids = {p.stem for p in (SITE / "product").glob("*.html")}
            if base_ids != page_ids:
                missing = sorted(page_ids - base_ids)
                extra = sorted(base_ids - page_ids)
                if missing:
                    errs.append(f"gmc-feed.xml: нет товаров для страниц {missing[:5]}")
                if extra:
                    errs.append(f"gmc-feed.xml: есть товары без страниц {extra[:5]}")
            elif len(items) != n_prod:
                # допустимо: варианты одного товара
                pass
            for it in items:
                for tag in (
                    "id",
                    "title",
                    "description",
                    "link",
                    "image_link",
                    "condition",
                    "availability",
                    "price",
                    "brand",
                ):
                    if (
                        it.find(f"{G}{tag}") is None
                        or not (it.find(f"{G}{tag}").text or "").strip()
                    ):
                        errs.append(f"gmc-feed.xml: у товара нет {tag}")
                        break
                img = it.find(f"{G}image_link")
                if img is not None and img.text and not img.text.startswith("https://"):
                    errs.append(
                        f"gmc-feed.xml: image_link не https ({it.findtext(f'{G}id')})"
                    )
        except ET.ParseError as e:
            errs.append(f"gmc-feed.xml: не разбирается как XML: {e}")
    else:
        errs.append("нет файла: gmc-feed.xml")

    hdr = (
        (SITE / "_headers").read_text(encoding="utf-8", errors="ignore")
        if (SITE / "_headers").exists()
        else ""
    )
    for h in ["X-Content-Type-Options", "Referrer-Policy", "Content-Security-Policy"]:
        if h not in hdr:
            errs.append(f"в _headers нет {h}")

    broken = []
    bad_anchor = []
    ref_re = re.compile(r"""(?:href|src|data-src|poster)=["']([^"']+)["']""", re.I)
    html_cache = {}
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        html_cache[page.resolve()] = txt
        for m in ref_re.finditer(txt):
            res = resolve_local(page, m.group(1))
            if res is None:
                continue
            t, frag = res
            # find target file
            target_file = t
            if t.exists() and t.is_dir():
                target_file = t / "index.html"
            elif not t.exists():
                if t.suffix == "" and (t.parent / (t.name + ".html")).exists():
                    target_file = t.parent / (t.name + ".html")
                elif t.suffix == "" and Path(str(t) + ".html").exists():
                    target_file = Path(str(t) + ".html")
                elif (t / "index.html").exists():
                    target_file = t / "index.html"
            if not target_file.exists():
                broken.append(f"{page.relative_to(SITE)} -> {m.group(1)}")
                if len(broken) >= 20:
                    break
                continue
            if frag:
                try:
                    th = html_cache.get(target_file.resolve()) or target_file.read_text(
                        encoding="utf-8", errors="ignore"
                    )
                    html_cache[target_file.resolve()] = th
                except Exception:
                    th = ""
                if not has_id(th, frag):
                    bad_anchor.append(f"{page.relative_to(SITE)} -> {m.group(1)}")
                    if len(bad_anchor) >= 20:
                        break
        if len(broken) >= 20 and len(bad_anchor) >= 20:
            break
    if broken:
        errs.append(
            "битые локальные ссылки/ресурсы (первые): " + "; ".join(broken[:10])
        )
    if bad_anchor:
        errs.append("битые якоря (первые): " + "; ".join(bad_anchor[:10]))

    # исполняемые inline-скрипты и inline-атрибуты ломают строгий CSP — их быть не должно
    inline_scripts = []
    inline_handlers = []
    inline_styles = []
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in re.finditer(
            r"<script(?![^>]*\bsrc=)(?![^>]*\btype=)[^>]*>(.*?)</script>", txt, re.S
        ):
            if m.group(1).strip():
                inline_scripts.append(f"{page.relative_to(SITE)}")
        for m in re.finditer(r'\son[a-z]+\s*=\s*["\']', txt):
            inline_handlers.append(f"{page.relative_to(SITE)}")
        for m in re.finditer(r'\sstyle\s*=\s*["\']', txt):
            inline_styles.append(f"{page.relative_to(SITE)}")
    if inline_scripts:
        errs.append(
            f"исполняемые inline-скрипты (ломают CSP): {len(inline_scripts)} — {sorted(set(inline_scripts))[:5]}"
        )
    if inline_handlers:
        errs.append(
            f"inline-обработчики on* (ломают CSP): {len(inline_handlers)} — {sorted(set(inline_handlers))[:5]}"
        )
    if inline_styles:
        errs.append(
            f"inline-атрибуты style (ломают CSP): {len(inline_styles)} — {sorted(set(inline_styles))[:5]}"
        )

    # внешние скрипты в HTML: без SRI их сложнее защитить (кроме динамически
    # подключаемых локальным кодом). Фиксируем для контроля.
    ext_scripts = []
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in re.finditer(
            r'<script\b[^>]*\bsrc=["\'](https?://[^"\']+)["\'][^>]*>', txt, re.I
        ):
            tag = m.group(0)
            if "integrity=" not in tag:
                ext_scripts.append(f"{page.relative_to(SITE)} -> {m.group(1)}")
    if ext_scripts:
        errs.append(
            "внешние <script> без SRI (integrity): "
            + "; ".join(sorted(set(ext_scripts))[:5])
        )

    # крупные изображения (производительность)
    large_imgs = []
    warn_imgs = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.gif", "*.svg"):
        for f in SITE.rglob(ext):
            try:
                sz = f.stat().st_size
            except Exception:
                continue
            if sz > 1_000_000:
                large_imgs.append(f"{f.relative_to(SITE)} ({sz // 1024} KB)")
            elif sz > 400_000:
                warn_imgs.append(f"{f.relative_to(SITE)} ({sz // 1024} KB)")
    if large_imgs:
        errs.append(
            "очень крупные изображения >1 MB: " + "; ".join(sorted(large_imgs)[:8])
        )
    if warn_imgs:
        print("ПРЕДУПРЕЖДЕНИЯ (не блокируют):")
        for w in sorted(warn_imgs)[:12]:
            print(" - крупное изображение >400 KB:", w)
        if len(warn_imgs) > 12:
            print(f" - ... и ещё {len(warn_imgs) - 12}")

    # <img> без width/height (CLS)
    no_dims = 0
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for im in re.finditer(r"<img\b[^>]*>", txt, re.I):
            tag = im.group(0)
            if not (
                re.search(r"\bwidth\s*=", tag, re.I)
                and re.search(r"\bheight\s*=", tag, re.I)
            ):
                no_dims += 1
    if no_dims:
        errs.append(f"<img> без width/height: {no_dims}")

    # валидность JSON-LD (микроразметка)
    bad_jsonld = []
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in re.finditer(
            r'<script type="application/ld\+json">(.*?)</script>', txt, re.S
        ):
            try:
                json.loads(m.group(1))
            except Exception:
                bad_jsonld.append(str(page.relative_to(SITE)))
                break
    if bad_jsonld:
        errs.append(f"невалидный JSON-LD в: {sorted(set(bad_jsonld))[:5]}")

    # img alt (простая проверка: img без alt)
    no_alt = 0
    for page in SITE.rglob("*.html"):
        try:
            txt = page.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for im in re.finditer(r"<img\b[^>]*>", txt, re.I):
            tag = im.group(0)
            if re.search(r"\balt\s*=", tag, re.I) is None:
                no_alt += 1
    if no_alt:
        errs.append(f"img без alt: {no_alt} (рекомендуется добавить alt)")

    for pat in [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}"]:
        for f in SITE.rglob("*"):
            if f.is_dir():
                continue
            try:
                txt = f.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if re.search(pat, txt):
                errs.append(f"возможно утёк токен в {f.relative_to(SITE)}")
                break

    if errs:
        print("ПРОБЛЕМЫ:")
        for e in errs:
            print(" -", e)
        return 1
    print(f"OK: {SITE} (sitemap URL: {urls})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
