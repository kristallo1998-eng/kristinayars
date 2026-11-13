// KRISTINAYARS — переключение вида каталога: плитка 1×1 … 6×6 или списком.
// Отдельный файл, чтобы выбор вида работал независимо от кеша app.js.

(function () {
  var VIEWS = ["1", "2", "3", "4", "5", "6", "list"];

  // Иконка текущего вида: сетка плиток или полоски списка
  function viewIcon(view) {
    if (view === "list") {
      return '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<rect x="3" y="5" width="18" height="3" rx="1.5"/>' +
        '<rect x="3" y="10.5" width="18" height="3" rx="1.5"/>' +
        '<rect x="3" y="16" width="18" height="3" rx="1.5"/></svg>';
    }
    var n = Math.min(parseInt(view, 10) || 2, 6);
    var gap = 1.6;
    var cell = (24 - gap * (n + 1)) / n;
    var rects = "";
    for (var r = 0; r < n; r++) {
      for (var c = 0; c < n; c++) {
        rects += '<rect x="' + (gap + c * (cell + gap)).toFixed(2) +
          '" y="' + (gap + r * (cell + gap)).toFixed(2) +
          '" width="' + cell.toFixed(2) + '" height="' + cell.toFixed(2) + '" rx="1"/>';
      }
    }
    return '<svg viewBox="0 0 24 24" aria-hidden="true">' + rects + '</svg>';
  }

  function applyView(view) {
    if (VIEWS.indexOf(view) === -1) view = "2";
    var grid = document.getElementById("grid");
    if (grid) {
      grid.classList.remove("view-1", "view-2", "view-3", "view-4", "view-5", "view-6", "view-list");
      grid.classList.add(view === "list" ? "view-list" : "view-" + view);
    }
    var sel = document.getElementById("f-view");
    if (sel && sel.value !== view) sel.value = view;
    var ico = document.getElementById("view-ico");
    if (ico) ico.innerHTML = viewIcon(view);
    try { localStorage.setItem("catalogView", view); } catch (err) {}
  }

  function init() {
    var sel = document.getElementById("f-view");
    if (!sel) return;
    var handler = function () { applyView(this.value); };
    sel.onchange = handler;
    sel.oninput = handler;
    var saved = "2";
    try { saved = localStorage.getItem("catalogView") || "2"; } catch (err) {}
    applyView(saved);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
