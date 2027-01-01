#!/usr/bin/env python3
"""Генератор публичной оферты и реквизитов продавца.

    python3 tools/build_offer.py

Делает:
  1. offer/index.html — публичная оферта на изготовление и продажу одежды
     (обязательна для онлайн-продаж, ч. 2 ГК РФ). Страница оформлена в
     общей стилистике сайта: шапка с навигацией, карточки-резюме, оглавление
     с якорями, разделы и реквизиты продавца;
  2. обновляет подвал всех страниц: строку с реквизитами и ссылку на оферту;
  3. добавляет оферту в sitemap.

Данные продавца — в data/seller.json (заполните ФИО и ИНН).
"""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import ROOT as BR  # noqa: E402  (тот же ROOT)
from build_pages import site  # noqa: E402

SELLER_FILE = ROOT / "data" / "seller.json"

# Навигация сайта — та же, что на главной, но с путём на уровень выше
NAV = [
    ("Каталог", "../#catalog"),
    ("Как купить", "../#how"),
    ("Доставка", "../#delivery"),
    ("Возврат", "../#returns"),
    ("Бонусы", "../#bonus"),
    ("Вопросы", "../#faq"),
    ("Блог", "../blog/"),
    ("Уход", "../#care"),
    ("О бренде", "../#about"),
    ("Контакты", "../#contacts"),
]


def seller():
    return json.loads(SELLER_FILE.read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def offer_sections(s):
    """Разделы оферты: (номер, заголовок, [абзацы]). Текст — юридический, не менять."""
    return [
        (
            "1",
            "Общие положения",
            [
                "1.1. Настоящий документ является публичной офертой (предложением) "
                f"{s['brand']} по продаже товаров и оказанию услуг по изготовлению одежды на заказ.",
                "1.2. Акцептом (принятием) оферты является оплата товара или внесение аванса "
                "в размере 50% от стоимости заказа, а также подтверждение заказа в мессенджере "
                "или в социальной сети, если акцепт оферты не требует оплаты.",
                "1.3. Исполнитель оказывает услуги и продаёт товары лично, в том числе с привлечением "
                "третьих лиц (фотосъёмка, доставка), оставаясь перед покупателем ответственным "
                "за их надлежащее качество и своевременное исполнение.",
                f"1.4. Информация об Исполнителе: {s['name']}, {s['status']}, ИНН {s['inn']}, "
                f"адрес: {s['address']}, телефон: {s['phone']}, e-mail: {s['email']}.",
            ],
        ),
        (
            "2",
            "Предмет договора",
            [
                "2.1. Исполнитель обязуется изготовить и передать покупателю одежду "
                "(костюмы, худи, свитшоты, штаны, верхнюю одежду, жакеты, брюки, юбки и аксессуары) "
                "либо передать готовое изделие, изготовленное под заказ, согласно выбранной модели, цвету и размеру.",
                "2.2. Изделия могут изготавливаться по индивидуальным меркам покупателя. "
                "В этом случае покупатель передаёт Исполнителю мерки (обхват груди, талии и бёдер, "
                "рост) в согласованном виде. Стоимость индивидуального пошива — 2 000 ₽ к цене изделия.",
                "2.3. Характеристики изделия (состав ткани, размерная сетка, мерки модели на фото) "
                "указаны в карточке товара на Сайте.",
            ],
        ),
        (
            "3",
            "Цена и порядок оплаты",
            [
                "3.1. Цена изделия указана в карточке товара на Сайте, включает расходы Исполнителя "
                "на материалы и работу, но не включает стоимость доставки.",
                "3.2. Оплата производится в рублях РФ безналичным способом: через VK Pay, "
                "по системе быстрых платежей (СБП) либо переводом на карту. Перевод на карту "
                "оформляется как оплата самозанятому с выдачей чека в приложении «Мой налог» "
                "по запросу покупателя.",
                "3.3. Предоплата в размере 50% вносится при подтверждении заказа, "
                "оставшаяся часть — при передаче изделия покупателю.",
            ],
        ),
        (
            "4",
            "Сроки изготовления и передачи",
            [
                "4.1. Срок изготовления изделия — 2–3 рабочих дня с момента подтверждения заказа "
                "и получения предоплаты, если изделие не в наличии. Точный срок сообщается "
                "покупателю при оформлении заказа.",
                "4.2. Готовое изделие (при наличии согласованной готовности) передаётся в день, "
                "согласованный с покупателем.",
            ],
        ),
        (
            "5",
            "Доставка и самовывоз",
            [
                "5.1. Доставка осуществляется СДЭК, Почтой России, Яндекс Доставкой (стоимость — "
                "500 рублей, добавляется к сумме заказа), Яндекс-курьером по Санкт-Петербургу и "
                "Ленинградской области (оплачивается отдельно покупателем) либо самовывозом "
                "(стоимость — 0 рублей). Стоимость и сроки зависят от выбранной службы; актуальная "
                "стоимость указана в разделе «Доставка» на Сайте.",
                "5.1.1. Адрес доставки покупатель указывает при оформлении заказа: это может быть адрес "
                "доставки покупателя либо адрес пункта выдачи, в котором покупатель планирует получить заказ.",
                f"5.2. Самовывоз осуществляется по адресу: {s['address']}. Передача изделия "
                "в пункте самовывоза производится по предварительной договорённости.",
                "5.3. Право собственности на изделие переходит к покупателю с момента полной оплаты. "
                "Риск случайной гибели или повреждения изделия несёт покупатель с момента передачи.",
            ],
        ),
        (
            "6",
            "Качество и гарантийные обязательства",
            [
                "6.1. Исполнитель передаёт изделие надлежащего качества, соответствующее карточке "
                "товара, свободное от недостатков.",
                "6.2. Гарантийный срок на изделия — 3 месяца с даты передачи покупателю. Гарантия "
                "не распространяется на последствия механических повреждений, нарушений правил "
                "эксплуатации и ухода, а также на естественный износ ткани.",
                "6.3. Изделия, изготовленные по индивидуальным меркам покупателя, а также изделия "
                "с индивидуальными изменениями (длина, посадка, фурнитура), не подлежат возврату "
                "или обмену по основаниям, предусмотренным статьёй 25 Закона РФ «О защите прав "
                "потребителей», в части, касающейся товаров, изготовленных по меркам покупателя.",
            ],
        ),
        (
            "7",
            "Права потребителя: возврат и обмен",
            [
                "7.1. Покупатель вправе отказаться от товара надлежащего качества в течение 7 дней "
                "с момента получения, если товар не был в использовании, сохранил упаковку, бирки "
                "и ярлыки, а также если у покупателя отсутствуют основания, предусмотренные статьёй 25 "
                "Закона РФ «О защите прав потребителей».",
                "7.2. При отказе от товара покупатель возвращает товар Исполнителю. Денежные средства "
                "возвращаются тем же способом, которым производилась оплата, за вычетом стоимости "
                "обратной пересылки, если она не была оплачена покупателем.",
                "7.3. Товары надлежащего качества, которые нельзя вернуть или обменять, перечислены "
                "в пункте 6.3. Претензии по качеству принимаются в течение гарантийного срока.",
            ],
        ),
        (
            "8",
            "Ответственность сторон",
            [
                "8.1. Исполнитель не несёт ответственности за несоответствие изделия ожиданиям "
                "покупателя, если изделие изготовлено в соответствии с переданными покупателем "
                "мерками и по модели, выбранной покупателем в карточке товара.",
                "8.2. Стороны несут ответственность в соответствии с законодательством "
                "Российской Федерации.",
            ],
        ),
        (
            "9",
            "Персональные данные",
            [
                "9.1. Покупатель предоставляет Исполнителю данные (имя, телефон, e-mail, адрес "
                "доставки, мерки) исключительно для оформления и выполнения заказа.",
                "9.2. Исполнитель обязуется не передавать персональные данные третьим лицам, "
                "за исключением служб доставки и платёжных сервисов в объёме, необходимом "
                "для выполнения заказа, а также случаев, предусмотренных законодательством.",
            ],
        ),
    ]


def offer_page(s):
    url = site("offer/")
    title = "Публичная оферта"
    meta_desc = (
        "Публичная оферта KRISTINAYARS: условия изготовления и продажи одежды "
        "по индивидуальным меркам, сроки, оплата, доставка и реквизиты продавца."
    )
    nav = "\n      ".join(f'<a href="{href}">{label}</a>' for label, href in NAV)
    sections = offer_sections(s)
    toc_items = sections + [("10", "Реквизиты Исполнителя", [])]
    toc = "\n        ".join(
        f'<li><a href="#s{num}">{esc(title)}</a></li>' for num, title, _ in toc_items
    )
    body = "\n".join(
        f'      <section class="offer-sec">\n'
        f'        <h2 class="post-h2" id="s{num}">{num}. {esc(title)}</h2>\n'
        + "\n".join(f'        <p class="post-p">{esc(p)}</p>' for p in paras)
        + "\n      </section>"
        for num, title, paras in sections
    )

    d = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Публичная оферта — {esc(s["brand"])}</title>
  <meta name="description" content="Публичная оферта на изготовление и продажу одежды бренда {esc(s["brand"])}: условия, цены, сроки, доставка, возврат и реквизиты продавца.">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(s["brand"])}">
  <meta property="og:title" content="Публичная оферта — {esc(s["brand"])}">
  <meta property="og:description" content="Публичная оферта — {esc(s["brand"])}">
  <meta property="og:url" content="{esc(url)}">
  <meta property="og:image" content="{esc(site("images/og.jpg"))}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="vk:image" content="{esc(site("images/vk/default.jpg?v=2"))}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)} — {esc(s["brand"])}">
  <meta name="twitter:description" content="{esc(meta_desc)}">
  <meta name="twitter:image" content="{esc(site("images/og.jpg"))}">
  <link rel="icon" href="../images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="../images/favicon.png">
  <link rel="apple-touch-icon" href="../images/apple-touch-icon.png">
  <link rel="manifest" href="../site.webmanifest">
  <link rel="stylesheet" href="../css/style.css?v=95">
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <button class="nav-burger" id="burger" aria-label="Меню" aria-expanded="false">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
        <path d="M5 7.5h14M5 12h14M5 16.5h14"/>
      </svg>
    </button>
    <a class="nav-logo" href="/">KRISTINAYARS</a>
    <nav class="nav-links" id="nav-links">
      <div class="nav-item nav-item-catalog">
        <button type="button" class="nav-catalog-toggle" id="nav-catalog-toggle" aria-expanded="false">Каталог</button>
        <div class="nav-catalog-sub" id="nav-catalog-sub">
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Женское</button>
            <div class="nav-submenu">
              <a class="nav-subitem" data-nav-cat="outer" data-nav-q="пальто" data-nav-gender="f" href="/collections/outerwear.html?cat=outer&q=%D0%BF%D0%B0%D0%BB%D1%8C%D1%82%D0%BE&gender=f&label=%D0%9F%D0%B0%D0%BB%D1%8C%D1%82%D0%BE">Пальто</a>
              <a class="nav-subitem" data-nav-cat="outer" data-nav-q="курт" data-nav-gender="f" href="/collections/outerwear.html?cat=outer&q=%D0%BA%D1%83%D1%80%D1%82&gender=f&label=%D0%9A%D1%83%D1%80%D1%82%D0%BA%D0%B8">Куртки</a>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Классический стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="костюм" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%BA%D0%BE%D1%81%D1%82%D1%8E%D0%BC&gender=f&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="жакет" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%B6%D0%B0%D0%BA%D0%B5%D1%82&gender=f&label=%D0%96%D0%B0%D0%BA%D0%B5%D1%82%D1%8B">Жакеты</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="брюки" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D0%B1%D1%80%D1%8E%D0%BA%D0%B8&gender=f&label=%D0%91%D1%80%D1%8E%D0%BA%D0%B8">Брюки</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-q="юбк" data-nav-gender="f" href="/collections/classic-women.html?cat=classic&q=%D1%8E%D0%B1%D0%BA&gender=f&label=%D0%AE%D0%B1%D0%BA%D0%B8">Юбки</a>
                  <a class="nav-subitem" data-nav-cat="acc" data-nav-gender="f" href="/collections/classic-women.html?cat=acc&gender=f&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Спортивный стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="suits" data-nav-gender="f" href="/collections/sport.html?cat=suits&gender=f&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="f" data-nav-q="худи" href="/collections/sport.html?cat=hoodies&q=%D1%85%D1%83%D0%B4%D0%B8&gender=f&label=%D0%A5%D1%83%D0%B4%D0%B8">Худи</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="f" data-nav-q="свитшот" href="/collections/sport.html?cat=hoodies&q=%D1%81%D0%B2%D0%B8%D1%82%D1%88%D0%BE%D1%82&gender=f&label=%D0%A1%D0%B2%D0%B8%D1%82%D1%88%D0%BE%D1%82%D1%8B">Свитшоты</a>
                  <a class="nav-subitem" data-nav-cat="pants" data-nav-gender="f" href="/collections/sport.html?cat=pants&gender=f&label=%D0%A8%D1%82%D0%B0%D0%BD%D1%8B">Штаны</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Нижнее бельё</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%91%D1%8E%D1%81%D1%82%D0%B3%D0%B0%D0%BB%D1%8C%D1%82%D0%B5%D1%80%D1%8B&q=%D0%B1%D1%8E%D1%81%D1%82">Бюстгальтеры</a>
                  <a class="nav-subitem" data-nav-cat="tops" data-age-gate="18" href="/collections/lingerie.html?cat=tops&label=%D0%A2%D0%BE%D0%BF%D1%8B&q=%D1%82%D0%BE%D0%BF">Топы</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%9F%D0%BE%D1%8F%D1%81%D0%B0+%D0%B4%D0%BB%D1%8F+%D1%87%D1%83%D0%BB%D0%BE%D0%BA&q=%D0%BF%D0%BE%D1%8F%D1%81">Пояса для чулок</a>
                  <a class="nav-subitem" data-nav-cat="panties" data-age-gate="18" href="/collections/lingerie.html?cat=panties&label=%D0%A2%D1%80%D1%83%D1%81%D1%8B&q=%D1%82%D1%80%D1%83%D1%81|%D1%81%D1%82%D1%80%D0%B8%D0%BD%D0%B3">Трусы</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%9A%D0%BE%D1%80%D1%81%D0%B5%D1%82%D1%8B+%D0%B8+%D0%B1%D0%BE%D0%B4%D0%B8&q=%D0%BA%D0%BE%D1%80%D1%81%D0%B5%D1%82|%D0%B1%D0%BE%D0%B4%D0%B8">Корсеты и боди</a>
                  <a class="nav-subitem" data-nav-cat="__none__" data-age-gate="18" href="/collections/lingerie.html?cat=__none__&label=%D0%A7%D1%83%D0%BB%D0%BA%D0%B8&q=%D1%87%D1%83%D0%BB%D0%BA">Чулки</a>
                  <a class="nav-subitem" data-nav-cat="lacc" data-age-gate="18" href="/collections/lingerie-accessories.html?cat=lacc&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
            </div>
          </div>
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Мужское</button>
            <div class="nav-submenu">
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Классический стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="костюм" href="/collections/classic-women.html?cat=classic&q=%D0%BA%D0%BE%D1%81%D1%82%D1%8E%D0%BC&gender=m&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="пиджак" href="/collections/classic-women.html?cat=classic&q=%D0%BF%D0%B8%D0%B4%D0%B6%D0%B0%D0%BA&gender=m&label=%D0%9F%D0%B8%D0%B4%D0%B6%D0%B0%D0%BA%D0%B8">Пиджаки</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="жилет" href="/collections/classic-women.html?cat=classic&q=%D0%B6%D0%B8%D0%BB%D0%B5%D1%82&gender=m&label=%D0%96%D0%B8%D0%BB%D0%B5%D1%82%D1%8B">Жилеты</a>
                  <a class="nav-subitem" data-nav-cat="classic" data-nav-gender="m" data-nav-q="брюки" href="/collections/classic-women.html?cat=classic&q=%D0%B1%D1%80%D1%8E%D0%BA%D0%B8&gender=m&label=%D0%91%D1%80%D1%8E%D0%BA%D0%B8">Брюки</a>
                  <a class="nav-subitem" data-nav-cat="acc" data-nav-gender="m" href="/collections/all.html?cat=acc&gender=m&label=%D0%90%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B">Аксессуары</a>
                </div>
              </div>
              <div class="nav-subgroup nav-subgroup-inner">
                <button type="button" class="nav-sub-toggle" aria-expanded="false">Спортивный стиль</button>
                <div class="nav-submenu">
                  <a class="nav-subitem" data-nav-cat="suits" data-nav-gender="m" href="/collections/sport.html?cat=suits&gender=m&label=%D0%9A%D0%BE%D1%81%D1%82%D1%8E%D0%BC%D1%8B">Костюмы</a>
                  <a class="nav-subitem" data-nav-cat="hoodies" data-nav-gender="m" data-nav-q="худи" href="/collections/sport.html?cat=hoodies&q=%D1%85%D1%83%D0%B4%D0%B8&gender=m&label=%D0%A5%D1%83%D0%B4%D0%B8">Худи</a>
                  <a class="nav-subitem" data-nav-cat="pants" data-nav-gender="m" href="/collections/sport.html?cat=pants&gender=m&label=%D0%A8%D1%82%D0%B0%D0%BD%D1%8B">Штаны</a>
                  <a class="nav-subitem" data-nav-cat="tees" data-nav-gender="m" href="/collections/sport.html?cat=tees&gender=m&label=%D0%A4%D1%83%D1%82%D0%B1%D0%BE%D0%BB%D0%BA%D0%B8">Футболки</a>
                </div>
              </div>
            </div>
          </div>
          <div class="nav-subgroup">
            <button type="button" class="nav-sub-toggle" aria-expanded="false">Интерьер</button>
            <div class="nav-submenu">
              <a class="nav-subitem" data-nav-cat="__none__" href="/collections/interior.html?cat=__none__&label=%D0%98%D0%B3%D1%80%D1%83%D1%88%D0%BA%D0%B8">Игрушки</a>
            </div>
          </div>
        </div>
      </div>
      <a href="/#how">Как купить</a>
      <a href="/#delivery">Доставка</a>
      <a href="/#returns">Возврат</a>
      <a href="/#bonus">Бонусы</a>
      <a href="/#faq">Вопросы</a>
      <a href="/blog/">Блог</a>
      <a href="/#care">Уход</a>
      <a href="/#about">О бренде</a>
      <a href="/#contacts">Контакты</a>
    </nav>
    <div class="nav-actions">
      <button type="button" class="nav-search-btn" id="nav-search-btn" aria-label="Поиск">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>
        </svg>
      </button>
      <input type="search" id="nav-search-input" class="nav-search-input" placeholder="Поиск…" aria-label="Поиск по названию" hidden>
    </div>
  </header>

  <main class="pdp-main post" id="main">
    <nav class="crumbs">
      <a href="../">Главная</a>
      <span>/</span>
      <span class="crumbs-now">Публичная оферта</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">Публичная оферта</h1>
      <p class="post-meta">Редакция от 13 ноября 2026 года · {esc(s["brand"])}</p>

      <div class="offer-sum">
        <div class="card"><h3>Продавец</h3><p>{esc(s["name"])}<br>{esc(s["status"])}<br>ИНН {esc(s["inn"])}</p></div>
        <div class="card"><h3>Срок изготовления</h3><p>2–3 рабочих дня после подтверждения заказа и предоплаты</p></div>
        <div class="card"><h3>Предоплата</h3><p>50% при подтверждении заказа, остаток — при передаче изделия</p></div>
        <div class="card"><h3>Индивидуальный пошив</h3><p>По вашим меркам — +2 000 ₽ к цене изделия</p></div>
        <div class="card">
          <h3>Доставка</h3>
          <ul>
            <li>СДЭК, Почта России, Яндекс Доставка — 500 ₽</li>
            <li>Яндекс-курьер по СПб и ЛО — за счёт покупателя</li>
            <li>Самовывоз — бесплатно</li>
          </ul>
        </div>
        <div class="card"><h3>Возврат и гарантия</h3><p>Возврат 7 дней, гарантия 3 месяца с передачи изделия</p></div>
      </div>

      <nav class="offer-toc" aria-label="Содержание оферты">
        <h2>Содержание</h2>
        <ol>
        {toc}
        </ol>
      </nav>

{body}

      <section class="offer-sec">
        <h2 class="post-h2" id="s10">10. Реквизиты Исполнителя</h2>
        <div class="offer-req">
          <div><span>ФИО</span><b>{esc(s["name"])}</b></div>
          <div><span>Статус</span><b>{esc(s["status"])}</b></div>
          <div><span>ИНН</span><b>{esc(s["inn"])}</b></div>
          <div><span>Адрес</span><b>{esc(s["address"])}</b></div>
          <div><span>Телефон</span><b><a href="tel:{esc(s["phone"].replace(" ", "").replace("(", "").replace(")", ""))}">{esc(s["phone"])}</a></b></div>
          <div><span>E-mail</span><b><a href="mailto:{esc(s["email"])}">{esc(s["email"])}</a></b></div>
          <div><span>Сайт</span><b><a href="{esc(s["site"])}">{esc(s["site"])}</a></b></div>
        </div>
      </section>

      <p class="note">Вопросы по заказу: напишите в <a href="https://vk.com/kristinayars">VK</a>
        или <a href="https://t.me/KRISTINAYARS_bot">Telegram</a> — отвечаем ежедневно.</p>
    </article>
  </main>

  <footer class="footer">
    <p>{esc(s["brand"])} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener noreferrer">VK</a> ·
       <a href="https://t.me/kristinayarss1" target="_blank" rel="noopener noreferrer">Telegram-канал</a> ·
       <a href="https://dzen.ru/kristinayars" target="_blank" rel="noopener noreferrer">Дзен</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener noreferrer">Бот</a> ·
       <a href="https://ru.pinterest.com/KRISTINAYARS1/" target="_blank" rel="noopener noreferrer">Pinterest</a></p>
    <p class="footer-links">
      <a href="../#catalog">Каталог</a> ·
      <a href="../blog/">Блог</a> ·
      <a href="../faq">Вопросы и ответы</a> ·
      <a href="../reviews/">Отзывы</a> ·
      <a href="../sitemap.xml">Карта сайта</a>
    </p>
  </footer>

  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/ui.js?v=4"></script>
  <script src="../js/nav.js?v=3"></script>
</body>
</html>
"""
    return d


REQS = """<p class="footer-req">Продавец: {name}, {status}, ИНН {inn} ·
      <a href="{link}">Публичная оферта</a> ·
      <a href="{site}#contacts">Контакты</a></p>"""


def patch_footers(s):
    """Добавляет строку с реквизитами в подвал всех страниц (без дублей)."""
    changed = []
    for path in sorted(
        list(ROOT.glob("*.html"))
        + list(ROOT.glob("offer/*.html"))
        + list(ROOT.glob("product/*.html"))
        + list(ROOT.glob("category/*.html"))
        + list(ROOT.glob("blog/*.html"))
    ):
        rel = path.relative_to(ROOT)
        depth = len(rel.parts) - 1
        prefix = "../" * depth
        # блок «Контакты» есть только на главной — остальные страницы
        # ведут на неё относительной ссылкой (работает и на зеркалах)
        if rel == Path("index.html"):
            contacts_href = "#contacts"
        elif depth == 0:
            contacts_href = "./#contacts"
        else:
            contacts_href = f"{prefix}#contacts"
        text = path.read_text(encoding="utf-8")

        # убираем любые прежние строки с реквизитами (в т.ч. со старыми
        # плейсхолдерами и с другим классом) — чтобы не копить дубли
        def drop_req(m):
            block = m.group(0)
            return "" if "ИНН" in block else block

        text = re.sub(
            r'\n\s*<p class="footer-(?:req|links)">.*?</p>', drop_req, text, flags=re.S
        )
        indent = "    " if depth == 0 else "        "
        block = (
            f'{indent}<p class="footer-req">{esc(s["name"])}, {esc(s["status"])}, '
            f'ИНН {esc(s["inn"])} · <a href="{prefix}offer/">Публичная оферта</a> · '
            f'<a href="{contacts_href}">Контакты</a></p>\n'
        )
        if '<p class="footer-links">' in text:
            text = text.replace(
                '<p class="footer-links">', block + '<p class="footer-links">', 1
            )
        else:
            text = text.replace("  </footer>", block + "  </footer>", 1)
        path.write_text(text, encoding="utf-8")
        changed.append(str(rel))
    return changed


def main():
    s = seller()
    (ROOT / "offer").mkdir(exist_ok=True)
    (ROOT / "offer" / "index.html").write_text(offer_page(s), encoding="utf-8")
    print("Оферта → offer/index.html")
    changed = patch_footers(s)
    print(f"Реквизиты добавлены в подвал: {len(changed)} страниц")
    if not s.get("name") or not s.get("inn"):
        print("⚠ Заполните ФИО и ИНН в data/seller.json и пересоберите сайт.")


if __name__ == "__main__":
    main()
