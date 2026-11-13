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

  var ticking = false;
  function update() {
    btn.classList.toggle("is-visible", window.pageYOffset > 400);
    ticking = false;
  }
  window.addEventListener("scroll", function () {
    if (!ticking) {
      window.requestAnimationFrame(update);
      ticking = true;
    }
  }, { passive: true });
  update();
})();
