#!/usr/bin/env python3
"""MCP-сервер «Кабинеты»: инструменты для Яндекс.Вебмастера, Bing, GSC и GA4.

Обёртка над существующими скриптами (tools/yandex_webmaster.py, tools/bing_webmaster.py,
tools/gsc.py, tools/ga4.py) — ключи и service account читаются из tools/.secrets,
env или tools/.ym-token. Запускает stdio-сервер для OpenCode.

    opencode mcp add cabinets -- python3 tools/mcp_cabinets.py
"""

import subprocess
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

ROOT = Path(__file__).resolve().parent.parent


def _run(args):
    p = subprocess.run(
        [sys.executable] + args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = (p.stdout or "").strip() + (p.stderr or "").strip()
    if p.returncode != 0 and not out:
        out = f"Ошибка (exit {p.returncode})"
    return out or "(пустой ответ)"


mcp = MCPServer("cabinets")


@mcp.tool()
def yandex_summary() -> str:
    """Сводка Яндекс.Вебмастера: SQI, страницы, проблемы по сайту."""
    return _run(["tools/yandex_webmaster.py", "summary"])


@mcp.tool()
def yandex_sitemap() -> str:
    """Список сабмитов и попытка добавить sitemap.xml в отправку."""
    return _run(["tools/yandex_webmaster.py", "sitemap"])


@mcp.tool()
def bing_summary() -> str:
    """Сводка Bing Webmaster Tools: подтверждение, sitemap, обход, запросы."""
    return _run(["tools/bing_webmaster.py"])


@mcp.tool()
def bing_sitemap() -> str:
    """Повторная отправка sitemap.xml в Bing (SubmitFeed)."""
    return _run(["tools/bing_webmaster.py", "sitemap"])


@mcp.tool()
def gsc_summary(days: int = 7) -> str:
    """GSC (Google Search Console): показы, клики, CTR, средняя позиция за N дней."""
    return _run(["tools/gsc.py", "summary", str(days)])


@mcp.tool()
def gsc_submit() -> str:
    """Отправить sitemap.xml в Search Console (PUT)."""
    return _run(["tools/gsc.py", "submit"])


@mcp.tool()
def ga4_summary(days: int = 7) -> str:
    """GA4 (Google Analytics): сеансы, пользователи, просмотры за N дней."""
    return _run(["tools/ga4.py", "summary", str(days)])


if __name__ == "__main__":
    mcp.run()
