#!/usr/bin/env python3
"""Быстрая проверка собранного сайта (site/) перед деплоем."""
from pathlib import Path
import sys, re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "site")

def resolve_local(page: Path, ref: str):
    ref = ref.split('#', 1)[0].split('?', 1)[0].strip()
    if not ref or ref.startswith(('http://', 'https://', 'mailto:', 'tel:', 'data:', 'javascript:')):
        return None
    if ref.startswith('//'):
        return None
    ref = unquote(ref)
    if ref.startswith('/'):
        target = SITE / ref.lstrip('/')
    else:
        target = page.parent / ref
    try:
        target = target.resolve()
        target.relative_to(SITE.resolve())
    except Exception:
        return None
    return target

def main():
    errs = []
    req = ["index.html", "404.html", "robots.txt", "sitemap.xml", "_headers", "order/index.html"]
    for r in req:
        if not (SITE / r).exists():
            errs.append(f"нет файла: {r}")
    idx = (SITE / "index.html").read_text(encoding="utf-8", errors="ignore") if (SITE / "index.html").exists() else ""
    for needle, msg in [
        ("<title", "нет <title> на главной"),
        ('name="description"', 'нет meta description на главной'),
        ('rel="canonical"', 'нет canonical на главной'),
        ('lang="ru"', 'нет lang=ru на главной'),
    ]:
        if needle not in idx:
            errs.append(msg)
    sm = (SITE / "sitemap.xml").read_text(encoding="utf-8", errors="ignore") if (SITE / "sitemap.xml").exists() else ""
    urls = len(re.findall(r"<loc>", sm))
    if urls < 10:
        errs.append(f"подозрительно мало URL в sitemap: {urls}")
    hdr = (SITE / "_headers").read_text(encoding="utf-8", errors="ignore") if (SITE / "_headers").exists() else ""
    for h in ["X-Content-Type-Options", "Referrer-Policy", "Content-Security-Policy"]:
        if h not in hdr:
            errs.append(f"в _headers нет {h}")

    broken = []
    ref_re = re.compile(r"""(?:href|src|data-src|poster)=["']([^"']+)["']""", re.I)
    for page in SITE.rglob('*.html'):
        try:
            txt = page.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            continue
        for m in ref_re.finditer(txt):
            t = resolve_local(page, m.group(1))
            if t is None:
                continue
            if t.exists():
                continue
            if (t / 'index.html').exists():
                continue
            if t.suffix == '' and (t.parent / (t.name + '.html')).exists():
                continue
            # root-absolute without trailing slash may map to .html
            if t.suffix == '' and Path(str(t) + '.html').exists():
                continue
            broken.append(f"{page.relative_to(SITE)} -> {m.group(1)}")
            if len(broken) >= 20:
                break
        if len(broken) >= 20:
            break
    if broken:
        errs.append("битые локальные ссылки/ресурсы (первые): " + "; ".join(broken[:10]))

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
