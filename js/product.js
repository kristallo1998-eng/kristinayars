// KRISTINAYARS — страница товара: галерея, заказ, таблица размеров.
// Данные товара лежат в <script type="application/json" id="product-data">.

(function () {
  const raw = document.getElementById("product-data");
  if (!raw) return;
  const p = JSON.parse(raw.textContent);

  // Галерея: клик по миниатюре меняет главное фото
  const main = document.getElementById("pdp-main");
  if (main) {
    for (const t of document.querySelectorAll(".thumbs img")) {
      t.onclick = () => {
        main.src = t.dataset.src;
        for (const o of document.querySelectorAll(".thumbs img")) o.classList.remove("active");
        t.classList.add("active");
      };
    }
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
