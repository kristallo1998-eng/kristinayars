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
      if (source) source.srcset = src.replace(/\.jpg$/, ".webp");
      main.src = src;
      thumbs.forEach((t, k) => t.classList.toggle("active", k === idx));
      if (counter) counter.textContent = `${idx + 1}/${photos.length}`;
    };

    thumbs.forEach((t, k) => t.onclick = () => show(k));
    if (prev) prev.onclick = () => show(idx - 1);
    if (next) next.onclick = () => show(idx + 1);

    // клавиатура: стрелки влево/вправо
    document.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") show(idx - 1);
      if (e.key === "ArrowRight") show(idx + 1);
    });

    // свайп по большому фото (мобильные)
    if (box && photos.length > 1) {
      let x0 = null, y0 = null;
      box.addEventListener("touchstart", e => {
        x0 = e.touches[0].clientX;
        y0 = e.touches[0].clientY;
      }, { passive: true });
      box.addEventListener("touchend", e => {
        if (x0 === null) return;
        const dx = e.changedTouches[0].clientX - x0;
        const dy = e.changedTouches[0].clientY - y0;
        if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) show(idx + (dx < 0 ? 1 : -1));
        x0 = null;
        y0 = null;
      }, { passive: true });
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
