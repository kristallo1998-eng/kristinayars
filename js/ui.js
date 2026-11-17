// KRISTINAYARS — общие элементы интерфейса: кнопка «наверх».
// Подключается на всех страницах сайта.

(function () {
  if (document.querySelector(".to-top")) return;

  var btn = document.createElement("button");
  btn.className = "to-top";
  btn.type = "button";
  btn.setAttribute("aria-label", "Наверх");
  btn.title = "Наверх";
  btn.innerHTML =
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M12 19V5"/><path d="M5 12l7-7 7 7"/></svg>';
  document.body.appendChild(btn);

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  btn.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    // фокус наверх — для клавиатуры и скринридеров
    var skip = document.getElementById("top");
    if (skip) {
      skip.setAttribute("tabindex", "-1");
      skip.focus({ preventScroll: true });
    }
  });

  function update() {
    btn.classList.toggle("is-visible", window.pageYOffset > 400);
  }
  // без requestAnimationFrame: обновление класса и так дешёвое,
  // а в headless-режиме rAF может не сработать
  window.addEventListener("scroll", update, { passive: true });
  update();
})();

// Битые изображения прячем без inline-обработчиков onerror:
// так страницы работают при строгом Content-Security-Policy.
(function () {
  window.addEventListener(
    "error",
    function (e) {
      var el = e.target;
      if (el && el.tagName === "IMG") {
        el.classList.add("broken-image");
        el.style.display = "none";
      }
    },
    true
  );
})();
