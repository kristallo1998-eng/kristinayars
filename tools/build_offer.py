#!/usr/bin/env python3
"""Генератор публичной оферты и реквизитов продавца.

    python3 tools/build_offer.py

Делает:
  1. offer.html — публичная оферта на изготовление и продажу одежды
     (обязательна для онлайн-продаж, ч. 2 ГК РФ);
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


def seller():
    return json.loads(SELLER_FILE.read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def offer_page(s):
    url = site("offer")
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
  <meta property="og:url" content="{esc(url)}">
  <link rel="icon" href="images/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="images/favicon.png">
  <link rel="apple-touch-icon" href="images/apple-touch-icon.png">
  <link rel="manifest" href="site.webmanifest">
  <link rel="stylesheet" href="css/style.css?v=12">
</head>
<body>

  <header class="nav">
    <a class="nav-logo" href="index.html">{esc(s["brand"])}</a>
    <nav class="nav-links">
      <a href="index.html#catalog">Каталог</a>
      <a href="index.html#how">Как купить</a>
      <a href="index.html#delivery">Доставка</a>
      <a href="index.html#returns">Возврат</a>
      <a href="index.html#contacts">Контакты</a>
    </nav>
    <button class="nav-burger" id="burger" aria-label="Меню">☰</button>
  </header>

  <main class="pdp-main post">
    <nav class="crumbs">
      <a href="index.html">Главная</a>
      <span>/</span>
      <span class="crumbs-now">Публичная оферта</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">Публичная оферта</h1>
      <p class="post-meta">Редакция от 13 ноября 2026 года · {esc(s["brand"])}</p>

      <div class="post-p"><b>1. Общие положения</b></div>
      <p class="post-p">1.1. Настоящий документ является публичной офертой
        (предложением) {esc(s["brand"])} по продаже товаров и оказанию услуг по
        изготовлению одежды на заказ.</p>
      <p class="post-p">1.2. Акцептом (принятием) оферты является оплата товара
        или внесение аванса в размере 50% от стоимости заказа, а также
        подтверждение заказа в мессенджере или в социальной сети, если
        акцепт оферты не требует оплаты.</p>
      <p class="post-p">1.3. Исполнитель оказывает услуги и продаёт товары
        лично, в том числе с привлечением третьих лиц (фотосъёмка, доставка),
        оставаясь перед покупателем ответственным за их надлежащее качество
        и своевременное исполнение.</p>
      <p class="post-p">1.4. Информация об Исполнителе: {esc(s["name"])},
        {esc(s["status"])}, ИНН {esc(s["inn"])}, адрес: {esc(s["address"])},
        телефон: {esc(s["phone"])}, e-mail: {esc(s["email"])}.</p>

      <div class="post-p"><b>2. Предмет договора</b></div>
      <p class="post-p">2.1. Исполнитель обязуется изготовить и передать
        покупателю одежду (костюмы, худи, свитшоты, штаны, верхнюю одежду,
        жакеты, брюки, юбки и аксессуары) либо передать готовое изделие из
        наличия, согласно выбранной модели, цвету и размеру.</p>
      <p class="post-p">2.2. Изделия могут изготавливаться по индивидуальным
        меркам покупателя. В этом случае покупатель передаёт Исполнителю
        мерки (обхват груди, талии и бёдер, рост) в согласованном виде.
        Стоимость индивидуального пошива — 2 000 ₽ к цене изделия.</p>
      <p class="post-p">2.3. Характеристики изделия (состав ткани, размерная
        сетка, мерки модели на фото) указаны в карточке товара на Сайте.</p>

      <div class="post-p"><b>3. Цена и порядок оплаты</b></div>
      <p class="post-p">3.1. Цена изделия указана в карточке товара на Сайте,
        включает расходы Исполнителя на материалы и работу, но не включает
        стоимость доставки.</p>
      <p class="post-p">3.2. Оплата производится в рублях РФ безналичным
        способом: через VK Pay, по системе быстрых платежей (СБП) либо
        переводом на карту. Перевод на карту оформляется как оплата
        самозанятому с выдачей чека в приложении «Мой налог» по запросу
        покупателя.</p>
      <p class="post-p">3.3. Предоплата в размере 50% вносится при подтверждении
        заказа, оставшаяся часть — при передаче изделия покупателю.</p>

      <div class="post-p"><b>4. Сроки изготовления и передачи</b></div>
      <p class="post-p">4.1. Срок изготовления изделия — 2–3 рабочих дня с
        момента подтверждения заказа и получения предоплаты, если изделие не
        в наличии. Точный срок сообщается покупателю при оформлении заказа.</p>
      <p class="post-p">4.2. Готовые изделия из наличия передаются в день
        оформления заказа либо в день, согласованный с покупателем.</p>

      <div class="post-p"><b>5. Доставка и самовывоз</b></div>
      <p class="post-p">5.1. Доставка осуществляется СДЭК, Почтой России,
        Яндекс Доставкой либо курьерской службой за счёт покупателя. Стоимость
        и сроки зависят от выбранной службы; актуальная стоимость указана
        в разделе «Доставка» на Сайте.</p>
      <p class="post-p">5.2. Самовывоз осуществляется по адресу:
        {esc(s["address"])}. Передача изделия в пункте самовывоза производится
        по предварительной договорённости.</p>
      <p class="post-p">5.3. Право собственности на изделие переходит к
        покупателю с момента полной оплаты. Риск случайной гибели или
        повреждения изделия несёт покупатель с момента передачи.</p>

      <div class="post-p"><b>6. Качество и гарантийные обязательства</b></div>
      <p class="post-p">6.1. Исполнитель передаёт изделие надлежащего
        качества, соответствующее карточке товара, свободное от недостатков.</p>
      <p class="post-p">6.2. Гарантийный срок на изделия — 3 месяца с даты
        передачи покупателю. Гарантия не распространяется на последствия
        механических повреждений, нарушений правил эксплуатации и ухода,
        а также на естественный износ ткани.</p>
      <p class="post-p">6.3. Изделия, изготовленные по индивидуальным меркам
        покупателя, а также изделия с индивидуальными изменениями (длина,
        посадка, фурнитура), не подлежат возврату или обмену по основаниям,
        предусмотренным статьёй 25 Закона РФ «О защите прав потребителей»,
        в части, касающейся товаров, изготовленных по меркам покупателя.</p>

      <div class="post-p"><b>7. Права потребителя: возврат и обмен</b></div>
      <p class="post-p">7.1. Покупатель вправе отказаться от товара надлежащего
        качества в течение 7 дней с момента получения, если товар не был
        в использовании, сохранил упаковку, бирки и ярлыки, а также если
        у покупателя отсутствуют основания, предусмотренные статьёй 25
        Закона РФ «О защите прав потребителей».</p>
      <p class="post-p">7.2. При отказе от товара покупатель возвращает
        товар Исполнителю. Денежные средства возвращаются тем же способом,
        которым производилась оплата, за вычетом стоимости обратной
        пересылки, если она не была оплачена покупателем.</p>
      <p class="post-p">7.3. Товары надлежащего качества, которые нельзя
        вернуть или обменять, перечислены в пункте 6.3. Претензии по
        качеству принимаются в течение гарантийного срока.</p>

      <div class="post-p"><b>8. Ответственность сторон</b></div>
      <p class="post-p">8.1. Исполнитель не несёт ответственности за
        несоответствие изделия ожиданиям покупателя, если изделие изготовлено
        в соответствии с переданными покупателем мерками и по модели,
        выбранной покупателем в карточке товара.</p>
      <p class="post-p">8.2. Стороны несут ответственность в соответствии
        с законодательством Российской Федерации.</p>

      <div class="post-p"><b>9. Персональные данные</b></div>
      <p class="post-p">9.1. Покупатель предоставляет Исполнителю данные
        (имя, телефон, e-mail, адрес доставки, мерки) исключительно для
        оформления и выполнения заказа.</p>
      <p class="post-p">9.2. Исполнитель обязуется не передавать персональные
        данные третьим лицам, за исключением служб доставки и платёжных
        сервисов в объёме, необходимом для выполнения заказа, а также
        случаев, предусмотренных законодательством.</p>

      <div class="post-p"><b>10. Реквизиты Исполнителя</b></div>
      <p class="post-p">
        {esc(s["name"])}<br>
        {esc(s["status"])}<br>
        ИНН: {esc(s["inn"])}<br>
        Адрес: {esc(s["address"])}<br>
        Телефон: {esc(s["phone"])}<br>
        E-mail: {esc(s["email"])}<br>
        Сайт: <a href="{esc(s["site"])}">{esc(s["site"])}</a>
      </p>

      <p class="note">Вопросы по заказу: напишите в <a href="https://vk.com/kristinayars">VK</a>
        или <a href="https://t.me/kristinayars">Telegram</a> — отвечаем ежедневно.</p>
    </article>
  </main>

  <footer class="footer">
    <p>{esc(s["brand"])} · EST 2018 · Санкт-Петербург</p>
    <p><a href="https://vk.com/kristinayars" target="_blank" rel="noopener">VK</a> ·
       <a href="https://t.me/kristinayars" target="_blank" rel="noopener">Telegram</a> ·
       <a href="https://t.me/KRISTINAYARS_bot" target="_blank" rel="noopener">Бот</a></p>
    <p class="footer-links">
      {esc(s["name"])}, {esc(s["status"])}, ИНН {esc(s["inn"])} ·
      <a href="offer">Публичная оферта</a> ·
      <a href="index.html#catalog">Каталог</a> ·
      <a href="index.html#contacts">Контакты</a>
    </p>
  </footer>

  <script src="js/brand.js?v=1"></script>
  <script src="js/analytics.js?v=1"></script>
  <script>
    document.getElementById("burger").onclick = () =>
      document.querySelector(".nav-links").classList.toggle("open");
  </script>
</body>
</html>
"""
    return d


REQS = """<p class="footer-req">Продавец: {name}, {status}, ИНН {inn} ·
      <a href="{link}">Публичная оферта</a> ·
      <a href="{site}#contacts">Контакты</a></p>"""


def patch_footers(s):
    """Добавляет строку с реквизитами в подвал всех страниц."""
    site_link = s["site"].replace("https://www.", "")
    reqs = REQS.format(
        name=esc(s["name"]),
        status=esc(s["status"]),
        inn=esc(s["inn"]),
        link="offer",
        site=site_link,
    )
    # относительный путь к оферте зависит от глубины страницы
    targets = {
        "index.html": "offer",
        "offer.html": "offer",
        "product": "../offer",
        "category": "../offer",
        "blog": "../offer",
    }
    changed = []
    for path in (
        list(ROOT.glob("*.html"))
        + list(ROOT.glob("product/*.html"))
        + list(ROOT.glob("category/*.html"))
        + list(ROOT.glob("blog/*.html"))
    ):
        rel = path.relative_to(ROOT)
        depth = len(rel.parts) - 1
        prefix = "../" * depth
        text = path.read_text(encoding="utf-8")
        if "footer-req" in text:
            continue
        block = (
            f'    <p class="footer-links">{esc(s["name"])}, {esc(s["status"])}, '
            f'ИНН {esc(s["inn"])} · <a href="{prefix}offer">Публичная оферта</a> · '
            f'<a href="{prefix}#contacts">Контакты</a></p>\n'
        )
        if '<p class="footer-links">' in text:
            text = re.sub(r'(<p class="footer-links">)', block + r"\1", text, count=1)
        else:
            text = text.replace("  </footer>", block + "  </footer>", 1)
        path.write_text(text, encoding="utf-8")
        changed.append(str(rel))
    return changed


def main():
    s = seller()
    (ROOT / "offer.html").write_text(offer_page(s), encoding="utf-8")
    print("Оферта → offer.html")
    changed = patch_footers(s)
    print(f"Реквизиты добавлены в подвал: {len(changed)} страниц")
    print("⚠ Заполните ФИО и ИНН в data/seller.json и пересоберите сайт.")


if __name__ == "__main__":
    main()
