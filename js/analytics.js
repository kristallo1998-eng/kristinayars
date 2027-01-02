// KRISTINAYARS — аналитика после отдельного согласия.
// Яндекс.Метрика (114216743) + Google Tag Manager/Google Analytics 4.
// Скрипты аналитики НЕ загружаются и события НЕ отправляются,
// пока посетитель не выберет «Принять аналитику».

var ANALYTICS_CONSENT_KEY = 'ky_analytics_consent';
var COOKIE_CHOICE_KEY = 'ky_cookie_choice';
var analyticsStarted = false;

// --- Google Tag Manager (GTM-5H4ZL74C) --------------------------------------
// Контейнер GTM уже содержит GA4 G-L5W9HV5979 и расширенные события,
// поэтому отдельный gtag.js не загружаем — только один тег Google на страницу.
window.dataLayer = window.dataLayer || [];
window.gtag = function () {
  if (analyticsStarted && analyticsConsented()) window.dataLayer.push(arguments);
};

function analyticsConsented() {
  try {
    return window.localStorage.getItem(ANALYTICS_CONSENT_KEY) === '1';
  } catch (e) {
    return false;
  }
}

function initAnalyticsQueues() {
  window.dataLayer = window.dataLayer || [];

  // --- Яндекс.Метрика: очередь + параметры счётчика -------------------------
  var m = window, i = 'ym';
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
}

function startAnalytics() {
  if (analyticsStarted || !analyticsConsented()) return;
  analyticsStarted = true;
  initAnalyticsQueues();

  // GTM: стандартный старт контейнера
  window.gtag('js', new Date());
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

// Попытка запуска также после действия пользователя — но только после согласия.
['pointerdown', 'keydown', 'touchstart', 'scroll'].forEach(function (evt) {
  window.addEventListener(evt, startAnalytics, { once: true, passive: true });
});
window.addEventListener('ky:analytics-consent', startAnalytics);

function cookieBannerPrefix() {
  var script = document.currentScript ||
    document.querySelector('script[src*="analytics.js"]');
  if (!script || !script.src) return '/';
  return script.src.replace(/js\/analytics\.js.*$/, '');
}

function rememberCookieChoice(ok) {
  try {
    window.localStorage.setItem(COOKIE_CHOICE_KEY, ok ? 'analytics' : 'essential');
    window.localStorage.setItem(ANALYTICS_CONSENT_KEY, ok ? '1' : '0');
  } catch (e) { /* localStorage недоступен */ }
  window.dispatchEvent(new Event('ky:analytics-consent'));
}

function initCookieBanner() {
  if (!document.body) return;
  if (document.getElementById('ky-cookie-banner')) return;

  var hasChoice = false;
  try { hasChoice = !!window.localStorage.getItem(COOKIE_CHOICE_KEY); } catch (e) {}
  if (hasChoice) return;

  var prefix = cookieBannerPrefix();
  var banner = document.createElement('div');
  banner.id = 'ky-cookie-banner';
  banner.className = 'ky-cookie';
  banner.setAttribute('role', 'region');
  banner.setAttribute('aria-label', 'Файлы cookie');
  banner.innerHTML =
    '<p>Сайт использует технические файлы cookie. ' +
    'С вашего отдельного согласия используются Яндекс.Метрика и Google Analytics для статистики. ' +
    '<a href="' + prefix + 'privacy/#s5">Подробнее</a></p>' +
    '<div class="ky-cookie-actions">' +
    '<button type="button" id="ky-cookie-accept">Принять аналитику</button>' +
    '<button type="button" id="ky-cookie-reject">Только нужные</button>' +
    '</div>';
  document.body.appendChild(banner);

  document.getElementById('ky-cookie-accept').addEventListener('click', function () {
    rememberCookieChoice(true);
    if (banner.parentNode) banner.parentNode.removeChild(banner);
    startAnalytics();
  });
  document.getElementById('ky-cookie-reject').addEventListener('click', function () {
    rememberCookieChoice(false);
    if (banner.parentNode) banner.parentNode.removeChild(banner);
  });
}

// Разрешает пользователю изменить решение (вызов из консоли/своей ссылки).
window.kyCookieSettings = function () {
  try {
    window.localStorage.removeItem(COOKIE_CHOICE_KEY);
    window.localStorage.removeItem(ANALYTICS_CONSENT_KEY);
  } catch (e) {}
  initCookieBanner();
};

function bindCookieSettingsButton() {
  var btn = document.getElementById('ky-cookie-settings');
  if (btn && !btn.dataset.kyCookieBound) {
    btn.dataset.kyCookieBound = '1';
    btn.addEventListener('click', window.kyCookieSettings);
  }
}

// Цели: событие уходит в Метрику и в GA4 с одинаковыми параметрами.
// Параметры (товар, категория, цена, фильтр и т.д.) нужны, чтобы видеть
// не только факт клика, но и какой товар/фильтр привёл к заявке.
window.trackEvent = function (goal, params) {
  if (!analyticsStarted || !analyticsConsented()) return;
  var p = params || {};
  try {
    if (typeof window.ym === "function") window.ym(114216743, "reachGoal", goal, p);
  } catch (e) { /* метрика недоступна — не мешаем сайту */ }
  try {
    // beacon помогает доставить событие перед переходом на t.me / vk.me
    window.gtag("event", goal, Object.assign({}, p, { transport_type: "beacon" }));
  } catch (e) { /* GA4 недоступна — не мешаем сайту */ }
};
window.ymGoal = window.trackEvent;

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', function () {
    initCookieBanner();
    bindCookieSettingsButton();
    startAnalytics();
  });
} else {
  initCookieBanner();
  bindCookieSettingsButton();
  startAnalytics();
}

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
