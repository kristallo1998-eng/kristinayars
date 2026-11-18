// KRISTINAYARS — общие элементы интерфейса: кнопки «наверх» и «Назад».
// Подключается на всех страницах сайта.

// Кнопка «Назад»: слева, на одном уровне с «наверх».
// Возвращает на предыдущую страницу, а если истории нет — на главную.
(function () {
  if (document.querySelector(".to-back")) return;

  var btn = document.createElement("button");
  btn.className = "to-back";
  btn.type = "button";
  btn.setAttribute("aria-label", "Назад");
  btn.innerHTML =
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg>' +
    '<span class="to-back-tip">Назад</span>';
  document.body.appendChild(btn);

  btn.addEventListener("click", function () {
    if (window.history.length > 1) window.history.back();
    else window.location.href = "/";
  });
})();

(function () {
  if (document.querySelector(".to-top")) return;

  var btn = document.createElement("button");
  btn.className = "to-top";
  btn.type = "button";
  btn.setAttribute("aria-label", "Наверх");
  btn.innerHTML =
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M12 19V5"/><path d="M5 12l7-7 7 7"/></svg>' +
    '<span class="to-top-tip">Наверх</span>';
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

/* ---------- Свои выпадающие списки с прозрачным фоном ---------- */
/* На десктопе нативный список <select> непрозрачный. Подменяем его своим:
   полупрозрачная панель с размытием, как системный список на телефоне.
   Работает для всех .sel select (фильтры, размер/рост в мини-окне и на
   странице товара). На телефоне (до 760px) оставляем системный список. */

(function () {
  var panel = null;
  var openSelect = null;

  function isMobile() {
    return window.matchMedia && window.matchMedia("(max-width: 760px)").matches;
  }

  function closePanel() {
    if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
    panel = null;
    if (openSelect) openSelect.setAttribute("aria-expanded", "false");
    openSelect = null;
  }

  function place(sel) {
    var r = sel.getBoundingClientRect();
    panel.style.left = Math.round(r.left) + "px";
    panel.style.width = Math.round(r.width) + "px";
    var top = Math.round(r.bottom + 6);
    var h = panel.offsetHeight;
    if (top + h > window.innerHeight - 10) {
      top = Math.max(10, Math.round(r.top - 6 - h));
    }
    panel.style.top = top + "px";
  }

  function openFor(sel) {
    if (isMobile()) return;
    if (openSelect === sel) { closePanel(); return; }
    closePanel();

    panel = document.createElement("div");
    panel.className = "ky-cs-panel";
    panel.setAttribute("role", "listbox");

    for (var i = 0; i < sel.options.length; i++) {
      (function (opt) {
        var item = document.createElement("button");
        item.type = "button";
        item.className = "ky-cs-item" + (opt.selected ? " is-sel" : "");
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", opt.selected ? "true" : "false");
        item.textContent = opt.textContent;
        item.addEventListener("click", function () {
          sel.value = opt.value;
          sel.dispatchEvent(new Event("change", { bubbles: true }));
          closePanel();
          sel.focus({ preventScroll: true });
        });
        panel.appendChild(item);
      })(sel.options[i]);
    }

    document.body.appendChild(panel);
    openSelect = sel;
    sel.setAttribute("aria-haspopup", "listbox");
    sel.setAttribute("aria-expanded", "true");
    place(sel);
  }

  // Открываем свой список вместо нативного
  document.addEventListener("mousedown", function (e) {
    var el = e.target;
    var sel = el && el.closest ? el.closest(".sel select") : null;
    if (!sel || isMobile()) return;
    e.preventDefault();
    openFor(sel);
  }, true);

  // Клавиатура: Enter / пробел / стрелка вниз
  document.addEventListener("keydown", function (e) {
    var el = e.target;
    var sel = el && el.closest ? el.closest(".sel select") : null;
    if (!sel || isMobile()) return;
    if (e.key === "Enter" || e.key === " " || e.key === "ArrowDown") {
      e.preventDefault();
      openFor(sel);
    }
  }, true);

  // Закрытие: клик мимо, Esc, прокрутка, изменение размера
  document.addEventListener("click", function (e) {
    if (!panel) return;
    var el = e.target;
    if (panel.contains(el)) return;
    if (el && el.closest && el.closest(".sel select")) return;
    closePanel();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && panel) {
      var sel = openSelect;
      closePanel();
      if (sel) sel.focus({ preventScroll: true });
    }
  });

  window.addEventListener("scroll", function () { if (panel) closePanel(); }, true);
  window.addEventListener("resize", function () { if (panel) closePanel(); });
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


/* ---------- Прямые чаты: копирование текста заказа + подсказка ---------- */
/* Работает по делегированию: клик по любой ссылке, ведущей в чат бренда
   (t.me/KRISTINAYARS_bot?text=... или vk.me/kristinayars?text=...),
   копирует текст заказа в буфер обмена и показывает подсказку. */

function kyToast(msg) {
  var t = document.getElementById("ky-toast");
  if (!t) {
    t = document.createElement("div");
    t.id = "ky-toast";
    document.body.appendChild(t);
  }
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(kyToast._h);
  kyToast._h = setTimeout(function () { t.classList.remove("show"); }, 7000);
}

function kyFallbackCopy(text, done) {
  try {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
    done();
  } catch (e) {
    /* буфер недоступен — просто открываем чат */
  }
}

window.kyCopyOrder = function (text, msg) {
  var done = function () {
    kyToast(msg || "Текст заказа скопирован в буфер обмена");
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(done, function () {
      kyFallbackCopy(text, done);
    });
  } else {
    kyFallbackCopy(text, done);
  }
};

document.addEventListener("click", function (e) {
  var el = e.target;
  var a = el && el.closest ? el.closest('a[target="_blank"]') : null;
  if (!a) return;
  var h = a.getAttribute("href") || "";
  var isTg = h.indexOf("https://t.me/KRISTINAYARS_bot?text=") === 0;
  var isVk = h.indexOf("https://vk.me/kristinayars") === 0;
  if (!isTg && !isVk) return;
  var i = h.indexOf("?text=");
  var text = i > -1 ? decodeURIComponent(h.slice(i + 6)) : "";
  if (!text) return;
  window.kyCopyOrder(
    text,
    isTg
      ? "Откроется чат с брендом в Telegram — текст заказа подставится в поле сообщения. Если нет — он скопирован в буфер обмена, вставьте его."
      : "Откроются сообщения сообщества VK — текст заказа скопирован в буфер обмена, вставьте его в поле сообщения."
  );
});


// Применение data-атрибутов оформления через DOM API (совместимо со строгим CSP,
// без inline-атрибутов style в HTML). Работает и для динамически добавленных узлов.
(function () {
  function applyOne(el) {
    if (!el || el.nodeType !== 1) return;
    if (el.dataset && el.dataset.ph) el.style.setProperty("--ph", el.dataset.ph);
    if (el.dataset && el.dataset.bg) el.style.background = el.dataset.bg;
    if (el.dataset && el.dataset.span) el.style.setProperty("--span", el.dataset.span);
  }
  function apply(root) {
    root = root || document;
    if (root !== document) applyOne(root);
    var nodes = root.querySelectorAll ? root.querySelectorAll("[data-ph],[data-bg],[data-span]") : [];
    for (var i = 0; i < nodes.length; i++) applyOne(nodes[i]);
  }
  window.kyApplyDataStyles = apply;

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }
  ready(function () { apply(document); });

  // динамический контент (каталог, модалки, карточки)
  if (typeof MutationObserver !== "undefined") {
    var obs = new MutationObserver(function (mutations) {
      for (var m = 0; m < mutations.length; m++) {
        var added = mutations[m].addedNodes;
        for (var j = 0; j < added.length; j++) apply(added[j]);
      }
    });
    ready(function () {
      if (document.body) obs.observe(document.body, { childList: true, subtree: true });
    });
  }
})();
