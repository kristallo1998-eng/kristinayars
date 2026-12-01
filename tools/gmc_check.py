#!/usr/bin/env python3
"""Проверка регистрации GCP и товаров в GMC через Merchant API v1.

Использует существующий сервисный аккаунт из tools/.secrets/gsc-service-account.json
(новые ключи и пароль Google не нужны).

    tools/.gmc-venv/bin/python tools/gmc_check.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREDS = ROOT / "tools" / ".secrets" / "gsc-service-account.json"
ENV = ROOT / "tools" / ".secrets" / "merchant_center.env"
SCOPE = "https://www.googleapis.com/auth/content"


def merchant_id(explicit: str | None) -> str:
    if explicit:
        return explicit.strip()
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if line.startswith("GMC_MERCHANT_ID="):
                return line.split("=", 1)[1].strip().strip("\"'")
    print(
        "Не указан GMC_MERCHANT_ID (файл tools/.secrets/merchant_center.env).",
        file=sys.stderr,
    )
    sys.exit(2)


def access_token() -> str:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
    except ImportError as e:
        print(f"Нужны google-auth и requests: {e}", file=sys.stderr)
        sys.exit(2)
    creds = service_account.Credentials.from_service_account_file(
        str(CREDS), scopes=[SCOPE]
    )
    creds.refresh(Request())
    return creds.token


def get_json(url: str, token: str):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print(f"Ошибка {e.code}: {e.read().decode()[:600]}", file=sys.stderr)
        sys.exit(1)


def main() -> int:
    mid = merchant_id(os.environ.get("GMC_MERCHANT_ID"))
    token = access_token()
    base = "https://merchantapi.googleapis.com"

    reg = get_json(f"{base}/accounts/v1/accounts/{mid}/developerRegistration", token)
    print("GCP в Merchant Center:", ", ".join(reg.get("gcpIds") or []) or "не привязан")

    products: list[dict] = []
    page_token = None
    while True:
        url = f"{base}/products/v1/accounts/{mid}/products?pageSize=2500"
        if page_token:
            url += "&pageToken=" + urllib.parse.quote(page_token)
        data = get_json(url, token)
        products.extend(data.get("products") or [])
        page_token = data.get("nextPageToken")
        if not page_token:
            break

    approved = 0
    for p in products:
        statuses = (p.get("productStatus") or {}).get("destinationStatuses") or []
        if any(
            s.get("reportingContext") == "FREE_LISTINGS"
            and "RU" in (s.get("approvedCountries") or [])
            for s in statuses
        ):
            approved += 1
    print(f"Товаров в GMC: {len(products)}")
    print(f"Одобрены для бесплатных показов в РФ: {approved}")
    return 0 if reg.get("gcpIds") and approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
