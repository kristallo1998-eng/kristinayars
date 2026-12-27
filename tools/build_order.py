#!/usr/bin/env python3
"""Страница оплаты заказа /order/.

Позволяет выбрать модель, размер и рост, посчитать сумму (с учётом
индивидуального пошива) и отправить заказ в Telegram или VK.
Реквизиты для перевода и QR-код СБП — в блоке «Как оплатить».

    python3 tools/build_order.py
"""

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import CATS, ROOT as BR  # noqa: E402
from build_pages import esc, site  # noqa: E402

SELLER_FILE = ROOT / "data" / "seller.json"

NAV = [
    ("Каталог", "../#catalog"),
    ("Как купить", "../#how"),
    ("Доставка", "../#delivery"),
    ("Возврат", "../#returns"),
    ("Вопросы", "../faq"),
    ("Блог", "../blog/"),
    ("О бренде", "../#about"),
    ("Контакты", "../#contacts"),
]

# Реквизиты для оплаты (самозанятый, НПД)
PAY = {
    "inn": "180805227872",
    "bank": "СЕВЕРО-ЗАПАДНЫЙ БАНК ПАО СБЕРБАНК",
    "bik": "044030653",
    "corr": "30101810500000000653",
    "account": "40817810255868823475",
    "phone": "+7 (999) 247-39-52",
    "email": "kristinayars@bk.ru",
}


def seller():
    return json.loads(SELLER_FILE.read_text(encoding="utf-8"))


def order_page(s):
    nav = "\n".join(f'      <a href="{href}">{esc(text)}</a>' for text, href in NAV)
    url = site("order/")
    title = "Оплата заказа"
    meta_desc = (
        "Оформить заказ и оплатить одежду KRISTINAYARS: выберите модель, размер и рост, "
        "посчитайте сумму и оплатите по QR через СБП или переводом на счёт."
    )
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Оплата заказа — {esc(s["brand"])}</title>
  <meta name="description" content="Оформить заказ и оплатить одежду KRISTINAYARS: выберите модель, размер и рост, посчитайте сумму и оплатите по QR через СБП или переводом на счёт.">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(s["brand"])}">
  <meta property="og:title" content="Оплата заказа — {esc(s["brand"])}">
  <meta property="og:description" content="Оплата заказа — {esc(s["brand"])}">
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
  <link rel="stylesheet" href="../css/style.css?v=46">
</head>
<body>
  <a class="skip-link" href="#main">Перейти к содержимому</a>

  <header class="nav">
    <button class="nav-burger" id="burger" aria-label="Меню" aria-expanded="false">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
        <path d="M5 7.5h14M5 12h14M5 16.5h14"/>
      </svg>
    </button>
    <a class="nav-logo" href="#main">KRISTINAYARS</a>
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
      <span class="crumbs-now">Оплата заказа</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">Оплата заказа</h1>
      <p class="post-meta">Одежда на заказ · Санкт-Петербург · доставка по России</p>

      <div class="offer-sum">
        <div class="card">
          <h3>Как это работает</h3>
          <ul>
            <li>1. Выберите модель, размер и рост</li>
            <li>2. Оплатите по QR или переводом</li>
            <li>3. Пришлите заказ в мессенджер</li>
          </ul>
        </div>
        <div class="card"><h3>Под заказ</h3><p>Все изделия шьём после оформления заказа — изготовление 2–3 рабочих дня</p></div>
        <div class="card"><h3>Индивидуальный пошив</h3><p>По вашим меркам — +2 000 ₽ к цене изделия</p></div>
        <div class="card">
          <h3>Доставка</h3>
          <ul>
            <li>СДЭК, Почта России, Яндекс Доставка — 500 ₽</li>
            <li>Яндекс-курьер по СПб и ЛО — за счёт покупателя</li>
            <li>Самовывоз — бесплатно</li>
          </ul>
        </div>
      </div>

      <h2 class="post-h2" id="form">Ваш заказ</h2>
      <div class="order-page">
        <div class="order-page-form">
          <div class="op-list-head">
            <h3 class="op-list-title">Состав заказа</h3>
            <button type="button" class="cart-item-del" id="op-clear" hidden>Очистить корзину</button>
          </div>
          <div id="op-items" class="op-items"></div>
          <div class="op-contacts" id="op-contacts">
            <div class="order-row">
              <label class="sel"><span>Имя</span>
                <input type="text" id="op-name" placeholder="Как к вам обращаться" autocomplete="name">
              </label>
              <label class="sel"><span>Телефон или Telegram</span>
                <input type="text" id="op-contact" value="+7 " placeholder="+7 (___) ___-__-__" autocomplete="tel">
              </label>
            </div>
            <label class="sel"><span>Город доставки</span>
              <input type="text" id="op-city" placeholder="Санкт-Петербург" autocomplete="address-level2">
            </label>

            <div class="op-delivery">
              <span class="op-delivery-label">Способ доставки</span>
              <label class="op-delivery-opt">
                <input type="radio" name="op-delivery" value="carrier" checked>
                <span class="op-delivery-txt">
                  <b>СДЭК, Почта России, Яндекс Доставка</b>
                  <i>500 ₽ — добавляется к сумме заказа</i>
                </span>
              </label>
              <label class="op-delivery-opt">
                <input type="radio" name="op-delivery" value="courier">
                <span class="op-delivery-txt">
                  <b>Яндекс-курьер по СПб и Ленинградской области</b>
                  <i>оплачивается отдельно покупателем</i>
                </span>
              </label>
              <label class="op-delivery-opt">
                <input type="radio" name="op-delivery" value="pickup">
                <span class="op-delivery-txt">
                  <b>Самовывоз</b>
                  <i>бесплатно — Санкт-Петербург, пос. Парголово, ул. Тихоокеанская, д. 1 к. 2</i>
                </span>
              </label>
            </div>

            <label class="sel"><span>Адрес доставки</span>
              <input type="text" id="op-address" placeholder="Ваш адрес или адрес пункта выдачи" autocomplete="street-address">
              <small class="sel-hint" id="op-address-hint">Укажите адрес, куда привезти заказ, или адрес пункта выдачи, в котором получите его.</small>
            </label>

            <div class="op-total">К оплате: <b id="op-sum">—</b></div>
            <p class="op-delivery-note" id="op-delivery-note"></p>

            <label class="order-check order-consent">
              <input type="checkbox" id="op-consent" required>
              <span>Я ознакомился(а) с <a href="../privacy/">Политикой конфиденциальности</a>, <a href="../offer/">публичной офертой</a>, <a href="../returns/">условиями оплаты, доставки и возврата</a> (в том числе <a href="../returns/#s7">отдельными условиями для нижнего белья</a>)
              и <b>даю отдельное согласие</b> на обработку моих персональных данных для оформления,
              исполнения и расчётов по заказу.<a href="../personal-data/">Подробнее</a>.</span>
            </label>
            <label class="order-check order-marketing">
              <input type="checkbox" id="op-marketing">
              <span>Дополнительно согласен(а) получать рекламные рассылки KRISTINAYARS.
              Это необязательно и не влияет на заказ.</span>
            </label>

            <div class="op-actions">
              <a class="btn btn-outline op-tg" id="op-send-tg" target="_blank" rel="noopener noreferrer" aria-disabled="true">Отправить заказ в Telegram</a>
              <a class="btn btn-outline op-vk" id="op-send-vk" target="_blank" rel="noopener noreferrer" aria-disabled="true">Отправить заказ в VK</a>
            </div>
            <p class="order-hint" id="op-consent-hint">Отметьте согласие выше, чтобы отправить заказ.</p>
            <p class="order-hint">Оплата — после подтверждения заказа: вы получите сумму и назначение платежа, QR-код и реквизиты справа. Чек самозанятого формируется сразу после поступления оплаты.</p>
          </div>
        </div>

        <aside class="pay-box">
          <h3 class="pdp-desc-h">Как оплатить</h3>
          <p class="pay-lead">Отсканируйте QR-код в приложении банка — откроется оплата по реквизитам, сумму вводите сами. Или переведите по реквизитам вручную.</p>
          <div class="pay-qr">
            <img src="../images/pay/qr-sbp.jpg" alt="QR-код для оплаты заказа KRISTINAYARS через СБП" width="600" height="600">
            <span class="pay-qr-hint">QR-код СБП → оплата на счёт KRISTINAYARS</span>
          </div>
          <div class="offer-req">
            <div><span>Получатель</span><b>{esc(s["name"])}</b></div>
            <div><span>ИНН</span><b>{PAY["inn"]}</b></div>
            <div><span>Банк</span><b>{esc(PAY["bank"])}</b></div>
            <div><span>БИК</span><b>{PAY["bik"]}</b></div>
            <div><span>Корр. счёт</span><b>{PAY["corr"]}</b></div>
            <div><span>Расчётный счёт</span><b>{PAY["account"]}</b></div>
          </div>
          <p class="pay-note">Назначение платежа: <b>Оплата заказа KRISTINAYARS</b>, номер заказа укажите в комментарии к переводу. Всё переводится на счёт самозанятого — без посредников и комиссий.</p>
        </aside>
      </div>

      <h2 class="post-h2" id="steps">Что будет дальше</h2>
      <ol class="post-list">
        <li>Вы выбираете модель, размер и рост и отправляете заказ в Telegram или VK.</li>
        <li>Мы подтверждаем цвет и детали, присылаем фото/уточнения и итоговую сумму с учётом пошива и доставки.</li>
        <li>Вы оплачиваете по QR или переводом на счёт (или 50% предоплатой, остаток при получении).</li>
        <li>Шьём 2–3 рабочих дня, отправляем или ждём вас в Парголово, выдаём чек самозанятого.</li>
      </ol>

      <h2 class="post-h2" id="faq">Частые вопросы об оплате</h2>
      <div class="faq">
        <div class="faq-item"><h3 class="faq-q">Можно ли оплатить картой?</h3>
          <p class="faq-a">Оплата картой через сайт не проводится: наш сайт не принимает и не хранит данные карт. Оплата идёт по QR через СБП или переводом на расчётный счёт — это быстрее и без комиссий.</p></div>
        <div class="faq-item"><h3 class="faq-q">Нужна ли предоплата?</h3>
          <p class="faq-a">Все изделия шьём под заказ. Обычно — 50% предоплаты при подтверждении заказа, остаток при передаче изделия (условия подтверждаем в сообщении).</p></div>
        <div class="faq-item"><h3 class="faq-q">Безопасна ли оплата по QR?</h3>
          <p class="faq-a">Да. QR ведёт на страницу вашего банка, реквизиты получателя совпадают с указанными на сайте, а чек самозанятого формируется сразу после зачисления. Никто не получает доступ к вашим деньгам «через посредника».</p></div>
        <div class="faq-item"><h3 class="faq-q">Я оплатил, а заказа нет — что делать?</h3>
          <p class="faq-a">Пришлите чек или сообщение об оплате в мессенджер, на который вы оформили заказ: мы подтвердим заказ в течение рабочего дня и сразу сформируем чек самозанятого.</p></div>
      </div>

      <p class="note">Вопросы по заказу: <a href="https://t.me/KRISTINAYARS_bot">Telegram</a> ·
        <a href="https://vk.com/kristinayars">VK</a> · {esc(s["phone"])} · {esc(s["email"])}.
        Условия продажи — в <a href="../offer/">публичной оферте</a>.</p>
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
      <a href="../sitemap.xml">Карта сайта</a>
    </p>
  </footer>

  <script src="../js/brand.js?v=2"></script>
  <script src="../js/analytics.js?v=7"></script>
  <script src="../js/data.js?v=13"></script>
  <script src="../js/cart.js?v=7"></script>
  <script src="../js/pay.js?v=12"></script>
  <script src="../js/ui.js?v=4"></script>
  <script src="../js/nav.js?v=2"></script>
</body>
</html>
"""


def main():
    s = seller()
    (ROOT / "order").mkdir(exist_ok=True)
    (ROOT / "order" / "index.html").write_text(order_page(s), encoding="utf-8")
    print("Страница оплаты → order/index.html")


if __name__ == "__main__":
    main()
