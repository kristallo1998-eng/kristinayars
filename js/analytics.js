// KRISTINAYARS — Яндекс.Метрика (счётчик 114216743).
// Подключается на всех страницах сайта: вебвизор, карта кликов, цели.

(function (m, e, t, r, i, k, a) {
  m[i] = m[i] || function () { (m[i].a = m[i].a || []).push(arguments) };
  m[i].l = 1 * new Date();
  for (var j = 0; j < document.scripts.length; j++) {
    if (document.scripts[j].src === r) { return; }
  }
  k = e.createElement(t), a = e.getElementsByTagName(t)[0],
    k.async = 1, k.src = r, a.parentNode.insertBefore(k, a)
})(window, document, 'script', 'https://mc.yandex.ru/metrika/tag.js?id=114216743', 'ym');

ym(114216743, 'init', {
  ssr: true,
  webvisor: true,
  clickmap: true,
  ecommerce: "dataLayer",
  referrer: document.referrer,
  url: location.href,
  accurateTrackBounce: true,
  trackLinks: true
});

// Цели: отправляем событие в Метрику (счётчик 114216743).
// Список целей — в целях Метрики: заявка, поиск, смена вида, быстрый просмотр,
// шэринг, сохранение в Pinterest, просмотр товара, ошибка 404.
window.ymGoal = function (goal) {
  try {
    if (typeof ym === "function") ym(114216743, "reachGoal", goal);
  } catch (e) { /* метрика недоступна — не мешаем сайту */ }
};

// Цель «просмотр 404» — на странице ошибки (класс body).
(function () {
  try {
    if (document.body && document.body.classList.contains("nf-page")) {
      window.ymGoal("404_view");
    }
  } catch (e) { /* метрика недоступна */ }
})();
