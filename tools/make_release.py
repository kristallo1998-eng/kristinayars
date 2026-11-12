#!/usr/bin/env python3
"""Сборка релиза: готовый архив сайта для загрузки через панель хостинга.

    python3 tools/make_release.py

Результат: dist/kristinayars-YYYYMMDD-HHMM.zip — только файлы сайта
(без .git, tools, data и служебных файлов). Загрузить через
«Управление → Файловый менеджер» и распаковать в корень сайта.
"""

import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

SKIP_DIRS = {".git", "tools", "data", "dist", "__pycache__", ".ruff_cache"}
SKIP_FILES = {"README.md", "SEO.md", "promo-todo.md", ".gitignore"}


def main():
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_all.py")],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    DIST.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    archive = DIST / f"kristinayars-{stamp}.zip"

    count = 0
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(ROOT.rglob("*")):
            rel = path.relative_to(ROOT)
            if rel.parts and rel.parts[0] in SKIP_DIRS:
                continue
            if path.name in SKIP_FILES or path.suffix == ".zip":
                continue
            if path.is_dir():
                continue
            z.write(path, rel.as_posix())
            count += 1

    size = archive.stat().st_size / 1048576
    print(f"Архив: {archive.relative_to(ROOT)}")
    print(f"Файлов: {count}, размер: {size:.1f} МБ")
    print(
        "Загрузить через «Управление → Файловый менеджер» и распаковать в корень сайта."
    )


if __name__ == "__main__":
    main()
