# KRISTINAYARS — сайт бренда

Статический сайт (HTML + CSS + JS, без сборщика и зависимостей).
Каталог товаров выгружается из VK-маркета и превращается в статические страницы.

## Структура

```
index.html          главная: каталог, фильтры, разделы (о бренде, доставка…)
product/<id>.html   страницы товаров (генерируются)
js/brand.js         контакты, тексты, домен сайта (SITE.url)
js/order.js         размер, рост, индивидуальный пошив, ссылки «написать»
js/chart.js         просмотр таблицы размеров
js/data.js           каталог (генерируется)
js/schema.js        разметка ItemList для главной (генерируется)
js/app.js            логика главной страницы
js/product.js        логика страницы товара
css/style.css        стили
data/vk-items.json   выгрузка VK-маркета (источник данных)
tools/               скрипты сборки
sitemap.xml, robots.txt   генерируются
```

## Сборка

```bash
python3 tools/build_all.py        # каталог + страницы товаров + sitemap + разметка
python3 tools/build_data.py       # только js/data.js
python3 tools/build_pages.py      # только страницы товаров, sitemap, robots.txt, schema.js
```

Сборка воспроизводима: `js/data.js` и страницы товаров всегда одинаковые
для одних и тех же данных.

## Обновление каталога из VK

1. Открыть VK-маркет группы → DevTools → Network → «Save all as HAR».
2. `python3 tools/import_har.py "путь/к/файлу.har"` — скачает фото в `images/`
   и обновит `data/vk-items.json`.
3. `python3 tools/build_all.py`.

## Домен

Домен сайта задан один раз — в `js/brand.js` (`SITE.url`). Оттуда его берут
`tools/build_pages.py` (canonical, sitemap, robots) и `js/app.js`
(подставляет canonical и og:url в `<head>`).

## Заказ

Выбор размера, роста и опции «индивидуальный пошив» формируют готовый текст
заказа для VK и Telegram. Выбранные параметры запоминаются в localStorage
и подставляются в следующий заказ.

## Проверка

```bash
python3 -m http.server 8000     # локальный просмотр
```
