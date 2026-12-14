#!/usr/bin/env python3
"""Ключевые события (конверсии) GA4 через Admin API.

Использует тот же сервисный аккаунт, что и tools/ga4.py, без новых ключей.
Роль «Редактор» на ресурсе и включённый Google Analytics Admin API обязательны.

    .venv/bin/python tools/ga4_admin.py list
    .venv/bin/python tools/ga4_admin.py setup     # добавить нужные, убрать демо
    .venv/bin/python tools/ga4_admin.py add order_tg
    .venv/bin/python tools/ga4_admin.py remove qualify_lead
"""

import json
import sys
import urllib.error
import urllib.request

from ga4 import property_id, token

API = "https://analyticsadmin.googleapis.com/v1beta/properties/"
EDIT_SCOPE = "https://www.googleapis.com/auth/analytics.edit"

# События сайта, которые считаем полезными действиями (конверсиями).
KEY_EVENTS = [
    "product_view",  # просмотр страницы товара
    "quicklook",  # открытие быстрого просмотра в каталоге
    "order_start",  # переход к оформлению/оплате
    "order_submit",  # отправка заказа в Telegram/VK
    "cart_add",  # добавление в корзину
    "order_tg",  # заявка в Telegram
    "order_vk",  # заявка в VK
]
DEMO_EVENTS = [
    "close_convert_lead",
    "qualify_lead",
]  # демо GA4, на сайте не срабатывают

# Параметры событий, которые регистрируем как пользовательские размерности,
# чтобы они были доступны в стандартных отчётах GA4.
CUSTOM_DIMENSIONS = {
    "product_id": "Product ID",
    "product_name": "Product Name",
    "category": "Product Category",
    "gender": "Product Gender",
    "filter": "Filter",
    "filter_value": "Filter Value",
    "size": "Order Size",
    "height": "Order Height",
    "delivery": "Delivery",
    "search_term": "Search Term",
}


def call(path, method="GET", body=None):
    url = API + property_id() + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": "Bearer " + token(EDIT_SCOPE),
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"GA4 Admin HTTP {e.code}: {e.read()[:400].decode('utf-8', 'ignore')}")


def current():
    return {k["eventName"]: k for k in call("/keyEvents").get("keyEvents", [])}


def add(name):
    if name in current():
        print(f"  уже есть: {name}")
        return
    call("/keyEvents", "POST", {"eventName": name})
    print(f"  добавлено: {name}")


def remove(name):
    item = current().get(name)
    if not item:
        print(f"  нет ключевого события: {name}")
        return
    call("/keyEvents/" + item["name"].split("/")[-1], "DELETE")
    print(f"  удалено: {name}")


def dimensions():
    have = {
        d["parameterName"]
        for d in call("/customDimensions").get("customDimensions", [])
    }
    for param, label in CUSTOM_DIMENSIONS.items():
        if param in have:
            print(f"  уже есть: {param}")
            continue
        call(
            "/customDimensions",
            "POST",
            {
                "parameterName": param,
                "displayName": label,
                "scope": "EVENT",
            },
        )
        print(f"  добавлено: {param}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    names = sys.argv[2:]
    if cmd == "list":
        for name, item in sorted(current().items()):
            print(f"{name:24} {item.get('name')}")
    elif cmd == "setup":
        print("Ключевые события GA4:")
        for name in KEY_EVENTS:
            add(name)
        print("Удаление демо-событий:")
        for name in DEMO_EVENTS:
            remove(name)
        print("Пользовательские размерности:")
        dimensions()
    elif cmd == "dimensions":
        dimensions()
    elif cmd == "add":
        for name in names or KEY_EVENTS:
            add(name)
    elif cmd == "remove":
        for name in names:
            remove(name)
    else:
        sys.exit("Команды: list, setup, dimensions, add [имена], remove <имена>")
