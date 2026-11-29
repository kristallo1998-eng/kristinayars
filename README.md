# KRISTINAYARS — сайт бренда

Статический сайт (HTML + CSS + JS, без сборщика и зависимостей).
Каталог товаров выгружается из VK-маркета и превращается в статические страницы.

## Структура

```
index.html          главная: каталог, фильтры, разделы (о бренде, доставка…)
product/<id>.html   страницы товаров (генерируются)
category/<cat>.html страницы категорий — под длинные запросы (генерируются)
faq.html            вопросы и ответы + разметка FAQPage (генерируется)
404.html            страница «не найдено»
site.webmanifest    PWA-манифест (для «добавить на главный экран»)
js/brand.js         контакты, тексты, домен сайта (SITE.url)
js/order.js         размер, рост, индивидуальный пошив, ссылки «написать»
js/chart.js         просмотр таблицы размеров
js/data.js           каталог (генерируется)
js/schema.js        разметка ItemList для главной (генерируется)
js/app.js            логика главной страницы
js/product.js        логика страницы товара
css/style.css        стили
data/vk-items.json   выгрузка VK-маркета (источник данных)
tools/               скрипты сборки и проверки
sitemap.xml, robots.txt   генерируются
SEO.md              чеклист продвижения: что сделано в коде и что руками
blog/               статьи блога (генерируются)
rss.xml             лента блога для Дзена и агрегаторов
materials.html      материалы: футер, хлопок, шерпа, шерсть
sizes.html          таблица размеров и мерки
```

## Сборка

```bash
python3 tools/build_all.py        # всё: каталог, товары, категории, блог, FAQ, sitemap
python3 tools/build_data.py       # только js/data.js
python3 tools/build_pages.py      # страницы товаров + js/schema.js
python3 tools/build_blog.py       # блог, посадочные страницы, RSS
python3 tools/build_seo.py        # категории, FAQ, 404, манифест, sitemap, robots.txt
python3 tools/build_images.py     # пережать фото и собрать WebP
python3 tools/build_vk_previews.py # превью 1200×630 для ссылок в ВК
python3 tools/seo_check.py        # аудит: title, description, дубли, alt, разметка
python3 tools/indexnow.py         # оповестить поисковики об изменениях (IndexNow)
python3 tools/check_site.py       # проверка сайта снаружи (коды, ссылки, скорость)
python3 tools/yandex_webmaster.py queries 30   # запросы и позиции из Вебмастера
bash tools/deploy.sh user@host    # выкладка на сервер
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
