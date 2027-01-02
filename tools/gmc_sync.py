#!/usr/bin/env python3
"""Синхронизация каталога с Google Merchant Center через Content API (products).

По умолчанию работает в режиме dry-run: показывает, какие товары будут
отправлены, но ничего не меняет в GMC. Для реальной отправки добавьте --apply.

Требования:
  - Аккаунт Merchant Center с подтверждённым сайтом www.kristinayars.ru
  - Проект Google Cloud с включённым Merchant API / Content API for Shopping
  - Сервисный аккаунт (JSON-ключ), добавленный пользователем в Merchant Center

Зависимости (уже установлены в tools/.gmc-venv, если вы запускали установку):
  tools/.gmc-venv/bin/python tools/gmc_sync.py ...
или:
  pip install --user google-api-python-client google-auth

Примеры:
  GMC_MERCHANT_ID=123456789 GMC_CREDENTIALS=tools/.gmc-sa.json \\
    tools/.gmc-venv/bin/python tools/gmc_sync.py            # dry-run
  ... python tools/gmc_sync.py --apply                      # отправить
  ... python tools/gmc_sync.py --limit 3 --apply            # первые 3
  ... python tools/gmc_sync.py --list                       # только список

Примечание: бесплатные показы GMC в РФ могут быть недоступны — API может
работать технически, но показы не гарантируются.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.kristinayars.ru"
BRAND = "KRISTINAYARS"
SIZES = ["38", "40", "42", "44", "46", "48", "50", "52", "54", "56", "58"]
CATS_RU = {
    "suits": "Спортивные костюмы",
    "hoodies": "Худи и свитшоты",
    "pants": "Спортивные штаны",
    "outer": "Верхняя одежда",
    "classic": "Классика: жакеты, брюки, юбки",
    "tees": "Футболки",
    "acc": "Аксессуары",
}
GENDER = {"f": "female", "m": "male"}


def load_catalog() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Читает PRODUCTS и COLORS из js/data.js через Node (надёжный парсинг JS)."""
    node = r"""
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = { console, window: {} };
vm.createContext(ctx);
vm.runInContext(src + "\n;this.__out={PRODUCTS: typeof PRODUCTS!=='undefined'?PRODUCTS:null, COLORS: typeof COLORS!=='undefined'?COLORS:null};", ctx);
process.stdout.write(JSON.stringify(ctx.__out || {}));
"""
    r = subprocess.run(
        ["node", "-e", node, str(ROOT / "js" / "data.js")],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        print(
            "Не удалось прочитать js/data.js через node:",
            r.stderr.strip(),
            file=sys.stderr,
        )
        sys.exit(2)
    data = json.loads(r.stdout)
    if not data.get("PRODUCTS"):
        print("В js/data.js не найдены PRODUCTS/COLORS.", file=sys.stderr)
        sys.exit(2)
    return data["PRODUCTS"], data.get("COLORS") or {}


def abs_url(path: str) -> str:
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return SITE.rstrip("/") + "/" + path.lstrip("/")


def plain_desc(desc: str, limit: int = 4500) -> str:
    text = (desc or "").replace("\r", "").strip()
    # GMC допускает до 5000 символов; оставляем читаемый текст
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def build_product(p: dict[str, Any], colors: dict[str, Any]) -> dict[str, Any]:
    pid = str(p["id"])
    color_key = (p.get("colors") or [None])[0]
    color_name = (colors.get(color_key) or {}).get("name") if color_key else None
    name = p.get("name") or ""
    title = f"{name} — {color_name}" if color_name else name
    if len(title) > 150:
        title = title[:147].rstrip() + "…"

    photos = p.get("photos") or []
    image = abs_url(photos[0]) if photos else None
    additional = [abs_url(x) for x in photos[1:11]] if len(photos) > 1 else []
    cat = CATS_RU.get(p.get("cat"), "")

    body: dict[str, Any] = {
        "offerId": pid,
        "title": title,
        "description": plain_desc(p.get("desc", "")),
        "link": f"{SITE}/product/{pid}",
        "contentLanguage": "ru",
        "targetCountry": "RU",
        "channel": "online",
        "availability": "in stock" if p.get("no_custom") else "preorder",
        "condition": "new",
        "price": {"value": str(p.get("price", "")), "currency": "RUB"},
        "brand": BRAND,
        "ageGroup": "adult",
        "identifierExists": False,  # у изделий нет GTIN/MPN
    }
    if not p.get("no_custom"):
        # Для preorder Merchant Center требует дату готовности к отправке.
        # На сайте указано «под заказ, 2–3 рабочих дня» — берём +3 дня.
        # Для in stock дату не указываем.
        body["availabilityDate"] = (date.today() + timedelta(days=3)).isoformat()
    if image:
        body["imageLink"] = image
    if additional:
        body["additionalImageLinks"] = additional
    g = GENDER.get(p.get("gender"))
    if g:
        body["gender"] = g
    if color_name:
        body["color"] = color_name
    # Одежда отшивается под заказ в размерном ряду 38–58.
    # Content API принимает только одно значение size на товар.
    if p.get("cat") not in ("acc",):
        body["sizes"] = [f"{SIZES[0]}-{SIZES[-1]}"]
        # GMC не принимает код RU в size_system (только US/UK/EU/...),
        # поэтому вместо неверного значения оставляем атрибут незаполненным.
    if cat:
        body["productTypes"] = [f"Одежда > {cat}"]

    # Базовая доставка (дублирует настройки аккаунта; можно скорректировать в GMC)
    body["shipping"] = [
        {
            "country": "RU",
            "service": "Доставка по России",
            "price": {"value": "500", "currency": "RUB"},
        }
    ]
    return body


def get_service(credentials_path: str):
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except Exception as e:
        print(
            "Не найдены библиотеки Google API.\n"
            "Установите: pip install google-api-python-client google-auth\n"
            "или используйте venv: tools/.gmc-venv/bin/python tools/gmc_sync.py ...\n"
            f"Детали: {e}",
            file=sys.stderr,
        )
        sys.exit(2)
    creds = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=["https://www.googleapis.com/auth/content"],
    )
    return build("content", "v2.1", credentials=creds, cache_discovery=False)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Синхронизация товаров с Google Merchant Center (Content API)"
    )
    ap.add_argument(
        "--merchant-id",
        default=os.environ.get("GMC_MERCHANT_ID"),
        help="ID аккаунта Merchant Center (или env GMC_MERCHANT_ID)",
    )
    ap.add_argument(
        "--credentials",
        default=os.environ.get("GMC_CREDENTIALS"),
        help="Путь к JSON-ключу сервисного аккаунта (или env GMC_CREDENTIALS)",
    )
    ap.add_argument(
        "--apply",
        action="store_true",
        help="Реально отправить товары в GMC (иначе dry-run)",
    )
    ap.add_argument(
        "--list", action="store_true", help="Показать список товаров и выйти"
    )
    ap.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Отправить/показать только первые N товаров",
    )
    ap.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Вывести подготовленные payload'ы в JSON (dry-run)",
    )
    args = ap.parse_args()

    products, colors = load_catalog()
    if args.limit and args.limit > 0:
        products = products[: args.limit]
    bodies = [build_product(p, colors) for p in products]

    if args.list or (not args.apply and not args.as_json):
        mode = "СПИСОК" if args.list else "DRY-RUN (ничего не отправлено)"
        print(f"{mode}: {len(bodies)} товаров")
        for b in bodies:
            print(
                f" - {b['offerId']}: {b['title']} | {b['price']['value']} {b['price']['currency']} | {b['link']}"
            )
        if not args.apply and not args.list:
            print(
                "\nДля реальной отправки добавьте --apply и укажите --merchant-id и --credentials."
            )
        if args.as_json:
            print(json.dumps(bodies, ensure_ascii=False, indent=2))
        return 0

    if args.as_json and not args.apply:
        print(json.dumps(bodies, ensure_ascii=False, indent=2))
        return 0

    if not args.merchant_id or not args.credentials:
        print(
            "Для --apply нужны --merchant-id (или GMC_MERCHANT_ID) и --credentials (или GMC_CREDENTIALS).",
            file=sys.stderr,
        )
        return 2
    if not Path(args.credentials).exists():
        print(f"Файл ключа не найден: {args.credentials}", file=sys.stderr)
        return 2

    service = get_service(args.credentials)
    ok = 0
    fail = 0
    for b in bodies:
        last = None
        for attempt in range(6):
            try:
                res = (
                    service.products()
                    .insert(merchantId=args.merchant_id, body=b)
                    .execute()
                )
                oid = res.get("id") or res.get("offerId") or b["offerId"]
                print(f"OK  {b['offerId']} -> {oid}")
                ok += 1
                last = None
                break
            except Exception as e:
                last = e
                # Legacy Content API иногда отдаёт 410 content_api_sunset точечно;
                # короткий повтор обычно проходит без миграции на Merchant API.
                if "content_api_sunset" in str(e) or " 410 " in str(e):
                    time.sleep(0.5 * (attempt + 1))
                    continue
                break
        if last is not None:
            print(f"ERR {b['offerId']}: {last}", file=sys.stderr)
            fail += 1
    print(f"\nГотово: отправлено {ok}, ошибок {fail} из {len(bodies)}")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
