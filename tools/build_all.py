#!/usr/bin/env python3
"""Полная пересборка сайта: каталог → страницы товаров → sitemap и разметка.

python3 tools/build_all.py
"""

import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent

for script in ("build_data.py", "build_pages.py", "build_blog.py", "build_seo.py"):
    print(f"→ {script}")
    r = subprocess.run([sys.executable, str(TOOLS / script)])
    if r.returncode:
        sys.exit(r.returncode)
print("Готово.")
