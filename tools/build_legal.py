#!/usr/bin/env python3
"""Генерация юридических страниц: политика конфиденциальности и обработка ПД.

    python3 tools/build_legal.py

Делает:
  1. privacy/index.html — Политика конфиденциальности (ст. 152.1 ГК РФ);
  2. personal-data/index.html — Обработка персональных данных (ФЗ-152, ПП РФ № 1119);
  3. ссылки на обе страницы — в подвал всех страниц сайта;
  4. страницы — в sitemap.

Оформление — в общей стилистике сайта (как публичная оферта): шапка с навигацией,
карточки-резюме, оглавление с якорями, разделы и реквизиты.
"""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_pages import site  # noqa: E402

SELLER_FILE = ROOT / "data" / "seller.json"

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


def esc(s):
    return html.escape(str(s), quote=True)


def seller():
    return json.loads(SELLER_FILE.read_text(encoding="utf-8"))


s = seller()  # реквизиты оператора для подстановки в тексты


def tel_href(phone):
    return "tel:" + phone.replace(" ", "").replace("(", "").replace(")", "")


# ---------------------------------------------------------------- тексты

PRIVACY = [
    (
        "1",
        "Общие положения",
        [
            "1.1. Настоящая Политика конфиденциальности (далее — Политика) разработана в "
            "соответствии с Федеральным законом от 27.07.2006 № 152-ФЗ «О персональных данных», "
            "Федеральным законом от 13.03.2006 № 38-ФЗ «О рекламе» и иными применимыми "
            "нормативными правовыми актами Российской Федерации.",
            "1.2. Политика определяет порядок обработки и защиты персональных данных "
            f"пользователей сайта {s['site']} (далее — Сайт), принадлежащего "
            f"{s['brand']} — самозанятой {s['name']} (далее — Оператор).",
            "1.3. Используя Сайт и отправляя данные через формы обратной связи, мессенджеры "
            "и социальные сети, посетитель подтверждает ознакомление с настоящей Политикой; "
            "согласие на аналитику, рассылки и обработку персональных данных запрашивается "
            "отдельно там, где это требуется.",
            "1.4. Политика действует в отношении всей информации, которую Оператор может получить "
            "о посетителе Сайта, а также о любых посетителях сайта как субъектах персональных данных.",
        ],
    ),
    (
        "2",
        "Какие данные обрабатываются",
        [
            "2.1. Оператор обрабатывает данные, которые посетитель предоставляет добровольно, "
            "а также технические данные, собираемые автоматически при посещении Сайта.",
            "2.2. Данные, предоставляемые посетителем: имя (по желанию), контактные данные "
            "(номер телефона, адрес электронной почты, аккаунт в мессенджере или социальной сети), "
            "город и адрес доставки, сведения о заказе (модель, размер, цвет, рост), а при "
            "индивидуальном пошиве — мерки (обхват груди, талии и бёдер, рост).",
            "2.3. Технические данные: IP-адрес, тип и версия браузера и устройства, разрешение "
            "экрана, источник перехода на Сайт, просмотренные страницы и источник заказа "
            "(в том числе с помощью сервисов веб-аналитики Яндекс.Метрика, Google Tag Manager и Google Analytics 4).",
            "2.4. Специальные категории персональных данных и биометрические данные Оператор "
            "не собирает. Сведения о мерках обрабатываются исключительно с письменного согласия "
            "заказчика и используются только для пошива изделия.",
            "2.5. Данные несовершеннолетних лиц Оператор намеренно не собирает.",
        ],
    ),
    (
        "3",
        "Цели обработки",
        [
            "3.1. Обработка персональных данных осуществляется в следующих целях: оформление и "
            "выполнение заказа, изготовление изделия (в том числе по индивидуальным меркам); "
            "связь с посетителем по вопросам заказа, согласования цвета, наличия, сроков и "
            "способов доставки; приём оплаты и передача заказа в доставку; информирование о "
            "новых моделях, акциях и условиях работы бренда; обратная связь по обращениям.",
            "3.2. Данные не используются в целях, не указанных в настоящей Политике.",
        ],
    ),
    (
        "4",
        "Правовые основания обработки",
        [
            "4.1. Обработка осуществляется на основании: письменного согласия посетителя "
            "(пункт 1 части 1 статьи 9 Федерального закона № 152-ФЗ); заключения и исполнения "
            "договора, стороной которого является посетитель; исполнения возложенных на Оператора "
            "обязанностей законодательством Российской Федерации.",
            "4.2. Согласие может быть выражено в любой форме, позволяющей подтвердить его "
            "получение, — при оформлении заказа, в переписке в мессенджере или социальной сети, "
            "при заполнении формы на Сайте.",
            "4.3. Согласие может быть отозвано в любой момент путём обращения к Оператору "
            "по контактам из раздела 10. Отзыв согласия не влияет на законность обработки, "
            "осуществлённой до его отзыва.",
        ],
    ),
    (
        "5",
        "Файлы cookie и аналитика",
        [
            "5.1. Сайт использует технические файлы cookie для работы сайта, а также отдельные "
            "сервисы веб-аналитики при согласии посетителя: Яндекс.Метрика "
            "(сервис ООО «Яндекс» / АО «ЯБР», ИНН 7736207543), Google Tag Manager и "
            "Google Analytics 4 (Google LLC) для сбора статистики посещений и анализа "
            "удобства работы с Сайтом. Аналитические скрипты не загружаются и события "
            "аналитики не отправляются до отдельного согласия; согласие можно отозвать.",
            "5.2. Cookie — небольшие текстовые файлы, которые Сайт сохраняет в браузере "
            "посетителя. Технические cookie нужны для работы сайта; через аналитические "
            "cookie сервисы получают IP-адрес, сведения об устройстве и браузере, источник "
            "перехода, просмотренные страницы, события и cookie-идентификаторы. Данные не "
            "обязательно обезличены и могут быть персональными при возможности идентификации.",
            "5.3. Яндекс.Метрика может работать с функцией вебвизор (запись действий на сайте) "
            "при согласии; отзыв согласия отключает дальнейшую отправку аналитики, но не "
            "удаляет уже сохранённые данные.",
            "5.4. Пользователь может отозвать согласие на аналитику, запретить использование "
            "cookie в настройках браузера или удалить их. Ограничение cookie может повлиять "
            "на работу отдельных функций Сайта (например, запомнить выбор согласия), но не "
            "ограничивает просмотр каталога и оформление заказа через мессенджер после выбора.",
            "5.5. Длительность cookie определяется настройками сайта и соответствующих сервисов; "
            "выбор посетителя хранится локально в браузере.",
        ],
    ),
    (
        "6",
        "Переход на сторонние сервисы",
        [
            "6.1. Сайт содержит ссылки на сторонние ресурсы и сервисы: социальную сеть VK, "
            "Telegram, Pinterest, сервисы доставки (СДЭК, Почта России, Яндекс Доставка), "
            "а также платёжные системы; хостинг и CDN (Cloudflare Pages), зеркало (GitHub Pages); Яндекс.Метрика и Google при согласии на аналитику.",
            "6.2. При переходе по таким ссылкам посетитель переходит на сайт другого оператора, "
            "который обрабатывает данные на своих условиях. Оператор не несёт ответственности "
            "за обработку данных сторонними сервисами и рекомендует ознакомиться с их "
            "политиками конфиденциальности.",
            "6.3. Оформление заказа и оплата, как правило, завершаются в мессенджере "
            "или на стороне сервиса доставки и платёжной системы — в этом случае данные "
            "обрабатываются их правилами, а ответственность за их сохранность несёт соответствующий сервис.",
        ],
    ),
    (
        "7",
        "Сроки хранения",
        [
            "7.1. Данные, связанные с исполнением заказа (в том числе контактные данные и мерки), "
            "хранятся не дольше, чем этого требуют цели обработки, а также сроки, "
            "установленные законодательством о бухгалтерском и налоговом учёте, "
            "но не более 5 лет с момента последнего взаимодействия.",
            "7.2. Данные, направленные на маркетинговые рассылки и уведомления, хранятся "
            "до отзыва согласия или до 3 лет с момента последнего обращения.",
            "7.3. Данные веб-аналитики хранятся в агрегированном виде в течение не более 12 месяцев.",
        ],
    ),
    (
        "8",
        "Меры защиты персональных данных",
        [
            "8.1. Оператор принимает необходимые правовые, организационные и технические меры "
            "для защиты данных от неправомерного доступа, уничтожения, изменения, блокирования, "
            "копирования и распространения.",
            "8.2. Обработка данных ведётся на устройствах Оператора, доступ к которым "
            "ограничен, в том числе паролем; данные передаются в мессенджерах и почте "
            "по защищённым каналам связи.",
            "8.3. Оператор не передаёт данные третьим лицам, за исключением случаев, "
            "предусмотренных законодательством, привлечения обработчиков и сервисов "
            "в объёме, необходимом для целей обработки, передачи заказа, доставки, оплаты, "
            "аналитики при согласии и рассылок при отдельном согласии. Отдельным пунктом "
            "оформления заказа посетитель подтверждает согласие на обработку данных "
            "для заказа и расчётов.",
            "8.4. Данные могут передаваться обработчикам/сервисам, использующим инфраструктуру "
            "вне Российской Федерации (в том числе Cloudflare, GitHub, Google и Яндекс "
            "в соответствующих функциях), на условиях соответствующих сервисов и законодательства "
            "РФ. Не сообщайте Оператору данные, которые не нужны для заказа.",
        ],
    ),
    (
        "9",
        "Права посетителя",
        [
            "9.1. Посетитель имеет право: получить сведения об обработке своих персональных данных; "
            "требовать уточнения, блокирования или уничтожения данных, если они неполны, "
            "неточны или получены незаконно; отозвать согласие на обработку; обжаловать действия "
            "Оператора в Роскомнадзоре или в судебном порядке.",
            "9.2. Запрос направляется на адрес {email} или по телефону {phone}. Ответ "
            "предоставляется в срок, не превышающий 30 календарных дней с момента получения запроса.",
            "9.3. Если посетитель обнаружил недостоверность своих данных или их использование "
            "с нарушением законодательства, он вправе обратиться в Роскомнадзор "
            "или суд для защиты своих прав.",
        ],
    ),
    (
        "10",
        "Изменение условий и контакты",
        [
            "10.1. Оператор вправе вносить изменения в настоящую Политику. Актуальная редакция "
            "всегда размещена на Сайте по адресу {site}/privacy/. Дата редакции указана "
            "в начале страницы.",
            "10.2. Вопросы по обработке персональных данных: {email}, {phone}, "
            "адрес: {address}.",
        ],
    ),
]

PERSONAL = [
    (
        "1",
        "Общие положения и термины",
        [
            "1.1. Настоящая Политика обработки персональных данных (далее — Политика) "
            "определяет порядок обработки персональных данных и меры по обеспечению их "
            "безопасности при использовании сайта {site} и связана с Политикой "
            "конфиденциальности.",
            "1.2. В Политике используются термины: «персональные данные» — любая информация, "
            "относящаяся прямо или косвенно к определённому или определяемому физическому лицу; "
            "«обработка» — любое действие с персональными данными; «оператор» — {name}, "
            "осуществляющая обработку; «субъект персональных данных» — посетитель Сайта; "
            "«информационная система персональных данных» — совокупность средств, "
            "в которых обрабатываются персональные данные.",
            "1.3. Политика разработана в соответствии с Федеральным законом от 27.07.2006 № 152-ФЗ "
            "«О персональных данных», Постановлением Правительства РФ от 01.11.2012 № 1119 "
            "«Об утверждении требований и порядка обработки персональных данных…» "
            "и иными применимыми нормативными правовыми актами.",
        ],
    ),
    (
        "2",
        "Сведения об операторе",
        [
            "2.1. Оператор персональных данных: {name}, статус — {status}, "
            "ИНН {inn}, адрес: {address}, телефон: {phone}, e-mail: {email}, сайт: {site}.",
            "2.2. Ответственным за обработку персональных данных является {name} "
            "лично, включая вопросы, связанные с обращениями субъектов персональных данных.",
        ],
    ),
    (
        "3",
        "Категории субъектов и перечень персональных данных",
        [
            "3.1. Оператор обрабатывает персональные данные следующих категорий субъектов: "
            "посетители Сайта (покупатели и потенциальные покупатели), заказчики индивидуального "
            "пошива, подписчики на новости и рассылки, представители субъектов, "
            "обращающиеся через мессенджеры и социальные сети.",
            "3.2. Перечень обрабатываемых персональных данных: фамилия, имя (при предоставлении "
            "покупателем); номер телефона, адрес электронной почты, аккаунт в мессенджере "
            "или социальной сети; адрес доставки и город; сведения о заказе (наименование "
            "изделия, размер, цвет, рост, количество); мерки тела при индивидуальном пошиве; "
            "IP-адрес, сведения об устройстве и браузере, источник перехода, "
            "просмотренные страницы и cookie-идентификаторы.",
            "3.3. Специальные категории персональных данных и биометрические данные "
            "не обрабатываются. Сведения о мерках (обхват груди, талии и бёдер, рост) "
            "обрабатываются с письменного согласия субъекта только для изготовления изделия "
            "и не передаются третьим лицам, за исключением службы доставки в объёме адреса.",
        ],
    ),
    (
        "4",
        "Цели и правовые основания обработки",
        [
            "4.1. Цели обработки: заключение и исполнение договора на изготовление и продажу "
            "изделия (включая приём заказа, согласование мерок, изготовление, оплату, доставку "
            "и возврат); регистрация обращения и обратная связь; информирование о моделях, "
            "условиях работы бренда и специальных предложениях; сбор статистики посещений "
            "для улучшения работы Сайта.",
            "4.2. Правовые основания: согласие субъекта персональных данных; заключение "
            "и исполнение договора, стороной которого является субъект; исполнение возложенных "
            "на Оператора обязанностей законодательством Российской Федерации.",
            "4.3. Обработка специальных категорий и трансграничная передача персональных данных "
            "не осуществляется.",
        ],
    ),
    (
        "5",
        "Порядок и условия обработки",
        [
            "5.1. Обработка осуществляется с использованием средств автоматизации и без их "
            "использования (вручную). Обработка ведётся на территории Российской Федерации.",
            "5.2. Перечень действий с персональными данными: сбор, запись, систематизация, "
            "накопление, хранение, уточнение (обновление, изменение), извлечение, использование, "
            "передача (предоставление, доступ) таким третьим лицам, как служба доставки "
            "и платёжный сервис — в объёме, необходимом для исполнения заказа, "
            "обезличивание, блокирование, удаление, уничтожение.",
            "5.3. Обработка прекращается при достижении целей обработки, по отзыву согласия, "
            "по истечении сроков хранения, а также при прекращении деятельности Оператора.",
            "5.4. Согласие субъекта может быть получено в письменной форме, устно в переписке "
            "в мессенджере или социальной сети, а также путём подтверждения заказа. "
            "Согласие может быть отозвано в любой момент.",
            "5.5. Источником данных является непосредственно субъект (посетитель Сайта). "
            "Обработка данных, находящихся в открытых источниках, не производится, "
            "за исключением опубликованных самим брендом фотографий изделий на товарах.",
        ],
    ),
    (
        "6",
        "Меры по обеспечению безопасности персональных данных",
        [
            "6.1. Меры включают: определение прав и обязанностей Оператора при обработке данных; "
            "ограничение доступа к данным (в том числе парольная защита устройств, "
            "на которых выполняется обработка); шифрование каналов передачи данных "
            "при обмене сообщениями; соблюдение условий доступа в аккаунты в мессенджерах "
            "и социальных сетях; регулярный контроль соблюдения требований к обработке.",
            "6.2. Обеспечение безопасности персональных данных при их обработке на Сайте "
            "осуществляется с использованием HTTPS, настроек доступа, согласия на аналитику "
            "и технических ограничений сервисов; аналитика не загружается без согласия.",
        ],
    ),
    (
        "7",
        "Сроки обработки и хранения",
        [
            "7.1. Данные, связанные с заказом, хранятся не дольше, чем этого требуют цели "
            "обработки, а также сроки, установленные законодательством о бухгалтерском "
            "и налоговом учёте, но не более 5 лет.",
            "7.2. Данные для маркетинговых коммуникаций хранятся до отзыва согласия "
            "или до 3 лет с момента последнего обращения.",
            "7.3. Данные веб-аналитики — в агрегированном виде не более 12 месяцев.",
            "7.4. По достижении целей обработки или по истечении сроков хранения данные "
            "уничтожаются или обезличиваются.",
        ],
    ),
    (
        "8",
        "Передача третьим лицам",
        [
            "8.1. Передача персональных данных третьим лицам не осуществляется, за исключением: "
            "служб доставки (СДЭК, Почта России, Яндекс Доставка, курьерская служба) — "
            "в объёме, необходимом для доставки заказа (имя получателя, контактный телефон, "
            "адрес); платёжных сервисов — в объёме, необходимом для проведения оплаты; "
            "обработчиков/сервисов хостинга и CDN (Cloudflare Pages), зеркала (GitHub Pages), "
            "аналитики (Яндекс.Метрика, Google Tag Manager/Google Analytics 4 при согласии) "
            "и мессенджеров — в необходимом объёме; органов государственной власти — в случаях, предусмотренных законом.",
            "8.2. Передача данных за пределы Российской Федерации может осуществляться "
            "обработчикам/сервисам вне РФ (в том числе Cloudflare, GitHub, Google и Яндекс "
            "в соответствующих функциях) на условиях соответствующих сервисов и законодательства РФ; "
            "аналитика включается только при согласии посетителя. Не сообщайте данные, которые не нужны для заказа.",
        ],
    ),
    (
        "9",
        "Права субъекта персональных данных",
        [
            "9.1. Субъект вправе: получить сведения об обработке своих персональных данных; "
            "требовать уточнения, блокирования или уничтожения данных, если они неполны, "
            "неточны или обрабатываются с нарушением законодательства; отозвать согласие; "
            "обжаловать действия Оператора в Роскомнадзоре или в суде.",
            "9.2. Запрос направляется на {email} или по телефону {phone}. Оператор рассматривает "
            "запрос в срок, не превышающий 30 календарных дней, и при наличии оснований "
            "предоставляет информацию в письменной форме.",
        ],
    ),
    (
        "10",
        "Ответственность и изменения",
        [
            "10.1. Оператор несёт ответственность за нарушение требований законодательства "
            "в соответствии с действующим законодательством Российской Федерации.",
            "10.2. Оператор вправе вносить изменения в настоящую Политику. Актуальная редакция "
            "размещена на Сайте по адресу {site}/personal-data/. Дата редакции указана "
            "в начале страницы.",
        ],
    ),
]


# ---------------------------------------------------------------- страница


def build_page(
    s,
    title,
    h1,
    meta_desc,
    slug,
    sections,
    summary,
    updated,
    requisites=True,
    note=None,
):
    nav = "\n".join(f'      <a href="{href}">{esc(text)}</a>' for text, href in NAV)
    toc = "\n".join(
        f'        <li><a href="#s{num}">{esc(name)}</a></li>'
        for num, name, _ in sections
    )
    body = []
    for num, name, paras in sections:
        body.append(f'      <section class="offer-sec">')
        body.append(f'        <h2 class="post-h2" id="s{num}">{num}. {esc(name)}</h2>')
        for para in paras:
            body.append(f"        <p>{para}</p>")
        body.append("      </section>")
    body = "\n".join(body)
    sum_cards = "\n".join(
        f'        <div class="card"><h3>{esc(h)}</h3><p>{esc(t)}</p></div>'
        for h, t in summary
    )
    url = f"{s['site']}/{slug}/"
    req_block = (
        f"""
      <section class="offer-sec">
        <h2 class="post-h2" id="s11">Реквизиты Оператора</h2>
        <div class="offer-req">
          <div><span>ФИО</span><b>{esc(s["name"])}</b></div>
          <div><span>Статус</span><b>{esc(s["status"])}</b></div>
          <div><span>ИНН</span><b>{esc(s["inn"])}</b></div>
          <div><span>Адрес</span><b>{esc(s["address"])}</b></div>
          <div><span>Телефон</span><b><a href="{esc(tel_href(s["phone"]))}">{esc(s["phone"])}</a></b></div>
          <div><span>E-mail</span><b><a href="mailto:{esc(s["email"])}">{esc(s["email"])}</a></b></div>
          <div><span>Сайт</span><b><a href="{esc(s["site"])}">{esc(s["site"])}</a></b></div>
        </div>
      </section>
"""
        if requisites
        else ""
    )
    note_html = note or (
        f"Вопросы по обработке данных: {esc(s['email'])} · {esc(s['phone'])} —\n"
        "        отвечаем ежедневно. Связанные документы: "
        '<a href="../offer/">публичная оферта</a>, '
        '<a href="../privacy/">политика конфиденциальности</a>.'
    )
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)} — {esc(s["brand"])}</title>
  <meta name="description" content="{esc(meta_desc)}">
  <meta name="theme-color" content="#2E2D2B">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(s["brand"])}">
  <meta property="og:title" content="{esc(title)} — {esc(s["brand"])}">
  <meta property="og:description" content="{esc(title)} — {esc(s["brand"])}">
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
      <span class="crumbs-now">{esc(h1)}</span>
    </nav>

    <article class="post-body">
      <h1 class="pdp-name">{esc(h1)}</h1>
      <p class="post-meta">Редакция от {esc(updated)} года · {esc(s["brand"])}</p>

      <div class="offer-sum">
{sum_cards}
      </div>

      <nav class="offer-toc" aria-label="Содержание">
        <h2>Содержание</h2>
        <ol>
{toc}
        </ol>
      </nav>

{body}

{req_block}
      <p class="note">{note_html}</p>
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


LEGAL_LINKS = (
    ' · <a href="{p}delivery/">Доставка</a>'
    ' · <a href="{p}returns/">Возврат</a>'
    ' · <a href="{p}warranty/">Гарантия</a>'
    ' · <a href="{p}privacy/">Политика конфиденциальности</a>'
    ' · <a href="{p}personal-data/">Обработка персональных данных</a>'
    ' · <a href="{p}order/">Оплата заказа</a>'
    ' · <button type="button" id="ky-cookie-settings" class="ky-cookie-settings">Cookie</button>'
)


def patch_footers(s):
    """Добавляет ссылки на юридические страницы в подвал всех страниц."""
    changed = []
    for path in sorted(
        list(ROOT.glob("*.html"))
        + list(ROOT.glob("offer/*.html"))
        + list(ROOT.glob("privacy/*.html"))
        + list(ROOT.glob("personal-data/*.html"))
        + list(ROOT.glob("delivery/*.html"))
        + list(ROOT.glob("returns/*.html"))
        + list(ROOT.glob("warranty/*.html"))
        + list(ROOT.glob("product/*.html"))
        + list(ROOT.glob("category/*.html"))
        + list(ROOT.glob("blog/*.html"))
    ):
        rel = path.relative_to(ROOT)
        depth = len(rel.parts) - 1
        prefix = "../" * depth
        text = path.read_text(encoding="utf-8")
        links = LEGAL_LINKS.format(p=prefix)
        # блок перегенерируем целиком: состав ссылок меняется, и старый
        # вариант с «уже проставлено» не давал добавить новые страницы
        m = re.search(r'<p class="footer-req">.*?</p>', text, flags=re.S)
        if m:
            contacts = "./#contacts" if depth == 0 else f"{prefix}#contacts"
            block = (
                f'<p class="footer-req">{esc(s["name"])}, {esc(s["status"])}, '
                f'ИНН {esc(s["inn"])} · <a href="{prefix}offer/">Публичная оферта</a>'
                f' · <a href="{contacts}">Контакты</a>{links}</p>'
            )
            if block != m.group(0):
                text = text.replace(m.group(0), block, 1)
        else:
            indent = "    " if depth == 0 else "        "
            contacts = "./#contacts" if depth == 0 else f"{prefix}#contacts"
            text = text.replace(
                '<p class="footer-links">',
                f'{indent}<p class="footer-req">{esc(s["name"])}, {esc(s["status"])}, '
                f'ИНН {esc(s["inn"])} · <a href="{prefix}offer/">Публичная оферта</a>'
                f' · <a href="{contacts}">Контакты</a>'
                f'{links}</p>\n<p class="footer-links">',
                1,
            )
        path.write_text(text, encoding="utf-8")
        changed.append(str(rel))
    return changed


def main():
    fmt = {
        "{brand}": s["brand"],
        "{name}": s["name"],
        "{status}": s["status"],
        "{inn}": s["inn"],
        "{address}": s["address"],
        "{phone}": s["phone"],
        "{email}": s["email"],
        "{site}": s["site"],
    }

    def sub(text):
        for k, v in fmt.items():
            text = text.replace(k, v)
        return text

    privacy_sections = [(n, t, [sub(p) for p in ps]) for n, t, ps in PRIVACY]
    personal_sections = [(n, t, [sub(p) for p in ps]) for n, t, ps in PERSONAL]

    (ROOT / "privacy").mkdir(exist_ok=True)
    (ROOT / "personal-data").mkdir(exist_ok=True)

    (ROOT / "privacy" / "index.html").write_text(
        build_page(
            s,
            "Политика конфиденциальности",
            "Политика конфиденциальности",
            "Как KRISTINAYARS обрабатывает персональные данные посетителей сайта: "
            "какие данные собираются, зачем, как защищаются и как отозвать согласие.",
            "privacy",
            privacy_sections,
            [
                ("Оператор данных", f"{s['name']}, {s['status']}, ИНН {s['inn']}"),
                (
                    "Что собираем",
                    "Контакты, сведения о заказе, мерки по согласию, технические данные",
                ),
                (
                    "Срок хранения",
                    "До 5 лет для заказов, до 3 лет для рассылок, до 12 месяцев для аналитики",
                ),
                (
                    "Аналитика",
                    "После согласия: Яндекс.Метрика + Google Analytics; cookie",
                ),
                ("Ваши права", "Уточнить, заблокировать, удалить, отозвать согласие"),
                ("Ответ на запрос", "В течение 30 календарных дней"),
            ],
            "16 ноября 2026",
        ),
        encoding="utf-8",
    )
    print("Политика конфиденциальности → privacy/index.html")

    (ROOT / "personal-data" / "index.html").write_text(
        build_page(
            s,
            "Обработка персональных данных",
            "Обработка персональных данных",
            "Порядок обработки персональных данных KRISTINAYARS: перечень данных, цели, "
            "правовые основания, меры защиты, сроки хранения и права субъекта данных.",
            "personal-data",
            personal_sections,
            [
                ("Оператор", f"{s['name']}, ИНН {s['inn']}"),
                ("Правовая основа", "152-ФЗ, ПП РФ № 1119"),
                ("Данные", "Контакты, заказ, мерки (с согласия), технические"),
                (
                    "Передача третьим лицам",
                    "Службы доставки; хостинг/CDN; GitHub Pages; Яндекс.Метрика/Google при согласии; обработчики",
                ),
                (
                    "Сроки хранения",
                    "До 5 лет (заказы), до 3 лет (рассылки), до 12 месяцев (аналитика)",
                ),
                (
                    "Права субъекта",
                    "Сведения, уточнение, удаление, отзыв согласия, жалоба в РКН",
                ),
            ],
            "16 ноября 2026",
        ),
        encoding="utf-8",
    )
    print("Обработка персональных данных → personal-data/index.html")

    changed = patch_footers(s)
    print(f"Ссылки на документы добавлены в подвал: {len(changed)} страниц")


if __name__ == "__main__":
    main()
