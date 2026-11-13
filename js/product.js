// KRISTINAYARS — страница товара: галерея, заказ, таблица размеров.
// Данные товара лежат в <script type="application/json" id="product-data">.

(function () {
  const raw = document.getElementById("product-data");
  if (!raw) return;
  const p = JSON.parse(raw.textContent);

  /* ---------- галерея фото ---------- */
  const main = document.getElementById("pdp-main");
  if (main) {
    const box = document.getElementById("pdp-img");
    const source = main.closest("picture")?.querySelector("source");
    const thumbs = Array.from(document.querySelectorAll(".thumbs img"));
    const counter = document.getElementById("pdp-counter");
    const prev = document.querySelector(".pdp-nav-prev");
    const next = document.querySelector(".pdp-nav-next");

    const photos = thumbs.length
      ? thumbs.map(t => t.dataset.src)
      : [main.getAttribute("src")];
    let idx = 0;

    const show = (n) => {
      idx = (n + photos.length) % photos.length;
      const src = photos[idx];
      // меняем и <source> (WebP), и <img> — иначе браузер оставит первое фото
      if (source) source.srcset = src.replace(/\.jpg$/i, ".webp");
      main.src = src;
      thumbs.forEach((t, k) => t.classList.toggle("active", k === idx));
      if (counter) counter.textContent = `${idx + 1}/${photos.length}`;
    };

    thumbs.forEach((t, k) => t.addEventListener("click", () => show(k)));
    if (prev) prev.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); show(idx - 1); });
    if (next) next.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); show(idx + 1); });

    // клавиатура: стрелки влево/вправо
    document.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") show(idx - 1);
      if (e.key === "ArrowRight") show(idx + 1);
    });

    // свайп по большому фото (мобильные)
    if (box && photos.length > 1) {
      let x0 = null, y0 = null, moved = false;
      const start = (e) => {
        const t = e.touches ? e.touches[0] : e;
        x0 = t.clientX; y0 = t.clientY; moved = false;
      };
      const move = (e) => {
        if (x0 === null) return;
        const t = e.touches ? e.touches[0] : e;
        const dx = t.clientX - x0, dy = t.clientY - y0;
        if (Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) moved = true;
      };
      const end = (e) => {
        if (x0 === null) return;
        const t = (e.changedTouches && e.changedTouches[0]) || e;
        const dx = t.clientX - x0, dy = t.clientY - y0;
        if (Math.abs(dx) > 35 && Math.abs(dx) > Math.abs(dy)) {
          show(idx + (dx < 0 ? 1 : -1));
        }
        x0 = null; y0 = null; moved = false;
      };
      box.addEventListener("touchstart", start, { passive: true });
      box.addEventListener("touchmove", move, { passive: true });
      box.addEventListener("touchend", end, { passive: true });
      box.addEventListener("touchcancel", () => { x0 = null; y0 = null; }, { passive: true });
    }

    show(0);
  }

  // Заказ: размер, рост, индивидуальный пошив
  const orderBox = document.getElementById("pdp-order");
  if (orderBox) {
    orderBox.innerHTML = orderBlockHtml(p, "pdp");
    mountOrder(orderBox, p);
  }

  // Таблица размеров
  const tile = document.querySelector(".chart-tile");
  if (tile) tile.onclick = () => openChart(tile.dataset.chart);

  // Мобильное меню
  const burger = document.getElementById("burger");
  if (burger) {
    burger.onclick = () => document.querySelector(".nav-links").classList.toggle("open");
  }
})();
