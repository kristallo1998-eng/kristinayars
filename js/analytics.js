// KRISTINAYARS — аналитика: Яндекс.Метрика (114216743) и Google Analytics 4
// (G-L5W9HV5979). Подключается на всех страницах: вебвизор, карта кликов, цели.
//
// Важно: сами скрипты (GTM и tag.js) загружаются не сразу, а после первого
// кадра/простоя или первого действия пользователя — они не тормозят
// отрисовку и LCP. Очереди (dataLayer и ym.a) работают с первой секунды,
// поэтому цели, отправленные до загрузки, не теряются.

// --- Google Tag Manager (GTM-5H4ZL74C) --------------------------------------
// Контейнер GTM уже содержит GA4 G-L5W9HV5979 и расширенные события,
// поэтому отдельный gtag.js не загружаем — только один тег Google на страницу.
(function () {
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
})();

// --- Яндекс.Метрика: очередь + параметры счётчика ---------------------------
(function (m, i) {
  m[i] = m[i] || function () { (m[i].a = m[i].a || []).push(arguments); };
  m[i].l = 1 * new Date();
  m[i](114216743, 'init', {
    ssr: true,
    webvisor: true,
    clickmap: true,
    ecommerce: "dataLayer",
    referrer: document.referrer,
    url: location.href,
    accurateTrackBounce: true,
    trackLinks: true
  });
})(window, 'ym');

// --- Отложенная загрузка самих счётчиков ------------------------------------
var analyticsStarted = false;

function startAnalytics() {
  if (analyticsStarted) return;
  analyticsStarted = true;

  // GTM: стандартный старт контейнера
  window.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
  var first = document.getElementsByTagName('script')[0];
  var g = document.createElement('script');
  g.async = 1;
  g.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-5H4ZL74C';
  if (first && first.parentNode) first.parentNode.insertBefore(g, first);
  else (document.head || document.documentElement).appendChild(g);

  // Метрика: tag.js подхватит очередь ym.a вместе с init
  var y = document.createElement('script');
  y.async = 1;
  y.src = 'https://mc.yandex.ru/metrika/tag.js?id=114216743';
  (document.head || document.documentElement).appendChild(y);
}

function scheduleAnalytics() {
  if ('requestIdleCallback' in window) {
    window.requestIdleCallback(startAnalytics, { timeout: 6000 });
  } else {
    window.setTimeout(startAnalytics, 6000);
  }
}

if (document.readyState === 'complete') scheduleAnalytics();
else window.addEventListener('load', scheduleAnalytics, { once: true });

// Первое действие пользователя — аналитика нужна сразу
['pointerdown', 'keydown', 'touchstart', 'scroll'].forEach(function (evt) {
  window.addEventListener(evt, startAnalytics, { once: true, passive: true });
});

// Цели: событие уходит в Метрику и в GA4 с одинаковыми параметрами.
// Параметры (товар, категория, цена, фильтр и т.д.) нужны, чтобы видеть
// не только факт клика, но и какой товар/фильтр привёл к заявке.
window.trackEvent = function (goal, params) {
  var p = params || {};
  try {
    if (typeof ym === "function") ym(114216743, "reachGoal", goal, p);
  } catch (e) { /* метрика недоступна — не мешаем сайту */ }
  try {
    if (typeof window.gtag === "function") {
      // beacon помогает доставить событие перед переходом на t.me / vk.me
      window.gtag("event", goal, Object.assign({}, p, { transport_type: "beacon" }));
    }
  } catch (e) { /* GA4 недоступна — не мешаем сайту */ }
};
window.ymGoal = window.trackEvent;

// Сводные параметры карточки: один вызов — везде одинаковые названия полей.
window.productParams = function (p) {
  if (!p) return {};
  return {
    product_id: String(p.id || ""),
    product_name: p.name || "",
    category: p.cat || "",
    gender: p.gender || "",
    price: Number(p.price || 0),
    currency: "RUB",
  };
};

// Цель «просмотр 404» — на странице ошибки (класс body).
(function () {
  try {
    if (document.body && document.body.classList.contains("nf-page")) {
      window.ymGoal("404_view");
    }
  } catch (e) { /* метрика недоступна */ }
})();
