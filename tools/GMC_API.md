# Синхронизация каталога с Google Merchant Center по API

Скрипт: `tools/gmc_sync.py`  
Источник данных: `js/data.js` (58 товаров). Отправляет товары в Merchant Center через **Content API for Shopping (v2.1)**.

> Примечание: бесплатные показы товаров Google (Free listings) в РФ могут быть недоступны/ограничены. Настройка API возможна, но гарантии показов нет.

## 1. Подготовка в Google Merchant Center
1. Создайте/войдите в аккаунт: https://merchants.google.com/
2. Укажите сайт `https://www.kristinayars.ru` и **подтвердите + заявите права** на него (проще через тот же Google-аккаунт, где подключён Google Search Console).
3. Заполните данные бизнеса, **доставку** и **возврат** в соответствии с сайтом/офертой:
   - СДЭК, Почта России, Яндекс Доставка — 500 ₽ (по России)
   - Яндекс-курьер по СПб и ЛО — оплачивается отдельно покупателем
   - Самовывоз — бесплатно (Парголово, СПб)
4. Узнайте **Merchant ID**: в GMC справа вверху/в настройках аккаунта (числовой ID).

## 2. Доступ к API (Google Cloud)
1. Откройте https://console.cloud.google.com/ и создайте проект (или выберите существующий).
2. Включите API: «APIs & Services» → «Enable APIs» → найдите и включите **Content API for Shopping** (для новых проектов также доступен Merchant API; скрипт использует Content API v2.1).
3. Создайте сервисный аккаунт: «IAM & Admin» → «Service accounts» → «Create». Роль в Google Cloud можно не назначать.
4. Создайте ключ: сервисный аккаунт → «Keys» → «Add key» → «Create new key» → **JSON**. Скачанный файл сохраните локально, например `tools/.gmc-sa.json` (этот путь уже в `.gitignore`, в git не попадёт).
5. Дайте сервисному аккаунту доступ в GMC: Merchant Center → «Settings» → «People & access» (или «Users») → добавьте **email сервисного аккаунта** с правами на управление товарами/фидами.

## 3. Зависимости
В проекте уже подготовлено окружение:
```bash
tools/.gmc-venv/bin/python tools/gmc_sync.py --help
```
Если окружения нет — создайте и установите зависимости:
```bash
python3 -m venv tools/.gmc-venv
tools/.gmc-venv/bin/pip install google-api-python-client google-auth
```

## 4. Запуск синхронизации

### Проверка (ничего не отправляет)
```bash
tools/.gmc-venv/bin/python tools/gmc_sync.py --list
tools/.gmc-venv/bin/python tools/gmc_sync.py --limit 3          # dry-run по 3 товарам
tools/.gmc-venv/bin/python tools/gmc_sync.py --limit 1 --json   # посмотреть payload
```

### Реальная отправка в GMC
```bash
export GMC_MERCHANT_ID="ВАШ_MERCHANT_ID"
export GMC_CREDENTIALS="tools/.gmc-sa.json"

tools/.gmc-venv/bin/python tools/gmc_sync.py --apply            # все товары
tools/.gmc-venv/bin/python tools/gmc_sync.py --apply --limit 3  # пробная отправка 3 товаров
```
Параметры можно передать и флагами: `--merchant-id ... --credentials ...`

## 5. Что передаётся
- `offerId` = id товара, ссылка `https://www.kristinayars.ru/product/{id}`
- Название (модель + цвет), описание, фото (основное + дополнительные), цена RUB, бренд `KRISTINAYARS`
- `availability: preorder`, `condition: new`, `ageGroup: adult`, пол, цвет
- Для одежды (кроме аксессуаров): размеры 38–58, `sizeSystem: RU`
- `identifierExists: false` (у изделий нет GTIN/MPN — типично для уникального пошива)
- Базовая доставка по РФ 500 ₽ (точные правила/исключения лучше сверить и настроить в GMC)

## 6. Повторный запуск
`insert` обновляет товар с тем же `offerId`, поэтому скрипт можно запускать повторно после изменения цен/описаний/фото (сначала обновите данные в `js/data.js` и при необходимости пересоберите сайт).

## 7. Возможные проблемы
- **Ошибки валидации GMC:** проверьте совпадение цен/доступности с сайтом, корректность доставки/возврата в настройках аккаунта, требования к одежде (размер/цвет/пол).
- **`403/401`:** сервисный аккаунт не добавлен в пользователи GMC или неверный ключ/права API.
- **Нет показов:** убедитесь, что в GMC включены бесплатные программы и аккаунт прошёл проверки (и что программа доступна для вашего региона).