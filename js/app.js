// KRISTINAYARS — каталог: рендер, фильтры, модальное окно.
// Зависит от brand.js (BRAND, SITE), order.js (заказ), data.js (CATS, COLORS, PRODUCTS).

const $ = id => document.getElementById(id);

const state = {
  cat: "all",
  gender: "all",
  color: "",       // "" = любой цвет
  sort: "default",
  q: "",
};

/* ---------- фильтры ---------- */

function fillSelect(el, items, value) {
  el.innerHTML = "";
  for (const [v, label] of items) {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = label;
    if (v === value) o.selected = true;
    el.appendChild(o);
  }
}

function buildSelects() {
  fillSelect($("f-cats"), [["all", "Все категории"], ...Object.entries(CATS)], state.cat);
  fillSelect($("f-gender"), [["all", "Любой"], ["f", "Женское"], ["m", "Мужское"], ["u", "Унисекс"]], state.gender);
  fillSelect($("f-colors"), [["", "Любой цвет"], ...Object.entries(COLORS).map(([k, c]) => [k, c.name])], state.color);
}

function filtered() {
  let list = PRODUCTS.filter(p =>
    (state.cat === "all" || p.cat === state.cat) &&
    (state.gender === "all" || p.gender === state.gender) &&
    (!state.color || p.colors.includes(state.color)) &&
    (!state.q || p.name.toLowerCase().includes(state.q))
  );
  if (state.sort === "price-asc") list = [...list].sort((a, b) => a.price - b.price);
  if (state.sort === "price-desc") list = [...list].sort((a, b) => b.price - a.price);
  return list;
}

const productUrl = p => `product/${p.id}`;

/* ---------- каталог ---------- */

// Современным браузерам — WebP, остальным — JPEG
const webp = src => src.replace(/\.jpg$/, ".webp");

// Меняем фото в галерее: обновляем и <source>, и <img>
function setPhoto(img, src) {
  const source = img.closest("picture")?.querySelector("source");
  if (source) source.srcset = webp(src);
  img.src = src;
}

function imgTag(p, cls) {
  // Фото берём из выгрузки VK; при отсутствии — цветная заглушка.
  const photos = p.photos || [];
  const src = photos[0] || `images/${p.id}.jpg`;
  return `<div class="${cls}" style="--ph:${COLORS[p.colors[0]]?.hex || "#ddd"}">
    <span class="ph-label">KRISTINAYARS</span>
    <picture>
      <source srcset="${webp(src)}" type="image/webp">
      <img src="${src}" alt="${p.name}" loading="lazy" decoding="async"
           data-photos='${JSON.stringify(photos)}'
           onerror="this.style.display='none'">
    </picture>
    ${photos.length > 1 ? `<span class="pcard-badge">1/${photos.length}</span>` : ""}
  </div>`;
}

function render() {
  const list = filtered();
  $("count").textContent = `Найдено: ${list.length} из ${PRODUCTS.length}`;
  $("empty").hidden = list.length > 0;

  $("grid").innerHTML = list.map(p => `
    <article class="pcard" data-id="${p.id}">
      ${imgTag(p, "pcard-img")}
      <div class="pcard-info">
        <div class="pcard-cat">${CATS[p.cat]}</div>
        <div class="pcard-name">${p.name}</div>
        <div class="pcard-bottom">
          <span class="pcard-price">${fmtPrice(p.price)}</span>
          <span class="pcard-dots">${p.colors.map(c =>
            `<i style="background:${COLORS[c]?.hex || "#ddd"}"></i>`).join("")}</span>
        </div>
        <a class="pcard-more" href="${productUrl(p)}">Страница товара \u2197\uFE0E</a>
      </div>
    </article>
  `).join("");

  for (const el of $("grid").querySelectorAll(".pcard"))
    el.onclick = e => {
      if (e.target.closest("a")) return;   // ссылки внутри карточки не открывают модалку
      openModal(+el.dataset.id);
    };

  bindHoverGallery();
}

/* Прокрутка фото в карточке при наведении мыши */
function bindHoverGallery() {
  for (const card of $("grid").querySelectorAll(".pcard")) {
    const img = card.querySelector(".pcard-img img");
    const badge = card.querySelector(".pcard-badge");
    let photos = [];
    try { photos = JSON.parse(img?.dataset.photos || "[]"); } catch { }
    if (!img || photos.length < 2) continue;

    let i = 0, timer = null;
    card.addEventListener("mouseenter", () => {
      timer = setInterval(() => {
        i = (i + 1) % photos.length;
        setPhoto(img, photos[i]);
        if (badge) badge.textContent = `${i + 1}/${photos.length}`;
      }, 1200);
    });
    card.addEventListener("mouseleave", () => {
      clearInterval(timer);
      timer = null;
      i = 0;
      setPhoto(img, photos[0]);
      if (badge) badge.textContent = `1/${photos.length}`;
    });
  }
}

/* ---------- модальное окно ---------- */

function openModal(id) {
  const p = PRODUCTS.find(x => x.id === id);
  if (!p) return;
  const photos = p.photos || [];
  const chart = p.chart || [];
  const lines = (p.desc || "").split("\n").map(l => l.trim()).filter(Boolean);
  const bullets = lines.filter(l => l.startsWith("•")).map(l => `<li>${l.replace(/^•\s*/, "")}</li>`).join("");
  const rest = lines.filter(l => !l.startsWith("•")).map(l => `<b>${l}</b>`).join("<br>");
  const descHtml = (bullets ? `<ul class="desc-list">${bullets}</ul>` : "") +
                   (rest ? `<p class="modal-desc">${rest}</p>` : "");

  $("modal-body").innerHTML = `
    <div class="modal-grid">
      <div>
        <div class="modal-img" id="modal-img" style="--ph:${COLORS[p.colors[0]]?.hex || "#ddd"}">
          <span class="ph-label">KRISTINAYARS</span>
          <picture>
            <source srcset="${webp(photos[0] || "")}" type="image/webp">
            <img src="${photos[0] || ""}" alt="${p.name}" decoding="async" onerror="this.style.display='none'">
          </picture>
        </div>
        ${photos.length > 1 ? `<div class="thumbs">${photos.map((src, i) =>
            `<picture><source srcset="${webp(src)}" type="image/webp">
              <img src="${src}" alt="" class="${i === 0 ? "active" : ""}" data-src="${src}"></picture>`).join("")}</div>` : ""}
        ${chart.length ? `
          <div class="chart-box">
            <button class="chart-tile" type="button" data-chart="${chart[0]}">
              <img src="${chart[0]}" alt="Таблица размеров">
              <span class="chart-hint">Таблица размеров — открыть полностью</span>
            </button>
          </div>` : ""}
      </div>
      <div>
        <div class="modal-cat">${CATS[p.cat]} · ${p.gender === "m" ? "Мужское" : p.gender === "f" ? "Женское" : "Унисекс"}</div>
        <div class="modal-name">${p.name}</div>
        <div class="modal-price">${fmtPrice(p.price)}</div>
        ${descHtml}
        <div class="modal-specs">
          <div>Размеры: 38–58 · Рост: 152–190 см</div>
          <div>Изготовление: 2–3 дня</div>
          <div>Индивидуальный пошив: +2 000 ₽</div>
          <div>Цвет: ${p.colors.map(c => COLORS[c]?.name).join(", ")}</div>
        </div>
        ${orderBlockHtml(p, "modal")}
        <div class="modal-actions">
          <a class="btn btn-outline" target="_blank" rel="noopener"
             href="${p.url || "https://vk.com/market/product/"}">Карточка в VK</a>
          ${p.pin ? `<a class="btn btn-outline" target="_blank" rel="noopener"
             href="${p.pin}">Смотреть в Pinterest</a>` : ""}
          <a class="btn btn-outline" href="${productUrl(p)}">Страница товара</a>
        </div>
      </div>
    </div>`;

  // галерея: клик по миниатюре меняет главное фото
  const main = $("modal-img").querySelector("img");
  for (const t of $("modal-body").querySelectorAll(".thumbs img")) {
    t.onclick = () => {
      setPhoto(main, t.dataset.src);
      for (const o of $("modal-body").querySelectorAll(".thumbs img")) o.classList.remove("active");
      t.classList.add("active");
    };
  }

  // таблица размеров открывается отдельно поверх
  const tile = $("modal-body").querySelector(".chart-tile");
  if (tile) {
    tile.onclick = () => openChart(tile.dataset.chart);
  }

  // блок заказа: размер, рост, индивидуальный пошив
  mountOrder($("modal-body"), p);

  $("modal").hidden = false;
  document.body.style.overflow = "hidden";
}

function closeModal() {
  $("modal").hidden = true;
  document.body.style.overflow = "";
}

/* ---------- инфо-разделы ---------- */

function renderStatic() {
  $("about-text").textContent = BRAND.about;
  $("about-founder").textContent = BRAND.founder;
  $("contacts-list").innerHTML = `
    <li>${icon("phone")}<span><a href="tel:${BRAND.phone.replace(/[^+\d]/g, "")}">${BRAND.phone}</a></span></li>
    <li>${icon("mail")}<span><a href="mailto:${BRAND.email}">${BRAND.email}</a></span></li>
    <li>${icon("vk")}<span>VK: <a href="${BRAND.vk}" target="_blank" rel="noopener">vk.com/kristinayars</a>
        · <a href="${BRAND.market}" target="_blank" rel="noopener">маркет</a></span></li>
    <li>${icon("telegram")}<span>Telegram: <a href="${BRAND.tg}" target="_blank" rel="noopener">@kristinayars</a>
        · <a href="${BRAND.bot}" target="_blank" rel="noopener">бот заказов</a></span></li>
    <li>${icon("pin")}<span>${BRAND.address}</span></li>
    <li>${icon("pinterest")}<span><a href="${BRAND.pinterest}" target="_blank" rel="noopener">Pinterest</a> — идеи образов, подборки и новинки</span></li>
    <li>${icon("mail")}<span><a href="/offer/">Публичная оферта</a> — условия продажи, доставки и возврата</span></li>`;
}

/* ---------- SEO ---------- */

// Домен берём из brand.js — мета-теги не расходятся с SITE.url.
function syncMeta() {
  const base = siteUrl("/");
  const set = (sel, attr, value) => {
    const el = document.querySelector(sel);
    if (el) el.setAttribute(attr, value);
  };
  set('link[rel="canonical"]', "href", base);
  set('meta[property="og:url"]', "content", base);
  set('meta[property="og:image"]', "content", siteUrl("images/cover.jpg"));
  set('meta[name="twitter:image"]', "content", siteUrl("images/cover.jpg"));
}

// Разметка каталога (ItemList) — генерируется при сборке в js/schema.js.
function injectSchema() {
  if (typeof SCHEMA === "undefined" || !SCHEMA) return;
  const s = document.createElement("script");
  s.type = "application/ld+json";
  s.textContent = JSON.stringify(SCHEMA);
  document.head.appendChild(s);
}

/* ---------- init ---------- */

$("f-search").oninput = e => { state.q = e.target.value.trim().toLowerCase(); render(); };
$("f-search-btn").onclick = () => {
  const w = $("search-wrap"), i = $("f-search");
  const open = !w.classList.contains("open");
  w.classList.toggle("open", open);
  i.hidden = !open;
  if (open) i.focus();
};
$("f-search").onkeydown = e => {
  if (e.key === "Escape") { $("f-search-btn").click(); $("f-search").value = ""; state.q = ""; render(); }
};
$("f-sort").onchange = e => { state.sort = e.target.value; render(); };
$("f-cats").onchange = e => { state.cat = e.target.value; render(); };
$("f-gender").onchange = e => { state.gender = e.target.value; render(); };
$("f-colors").onchange = e => { state.color = e.target.value; render(); };
$("f-reset").onclick = () => {
  state.cat = "all"; state.gender = "all"; state.color = "";
  state.sort = "default"; state.q = "";
  $("f-search").value = ""; $("f-sort").value = "default";
  $("search-wrap").classList.remove("open");
  $("f-search").hidden = true;
  buildSelects(); render();
};
$("modal-close").onclick = closeModal;
$("modal-x").onclick = closeModal;
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (isChartOpen()) return;   // таблицу размеров закрывает chart.js
  closeModal();
});

const navLinks = document.querySelector(".nav-links");
const closeMenu = () => navLinks && navLinks.classList.remove("open");

$("burger").onclick = (e) => {
  e.stopPropagation();
  navLinks.classList.toggle("open");
};
navLinks.addEventListener("click", e => {
  if (e.target.closest("a")) closeMenu();
});
document.addEventListener("click", e => {
  if (!navLinks.classList.contains("open")) return;
  if (!e.target.closest(".nav")) closeMenu();
});
window.addEventListener("scroll", closeMenu, { passive: true });

const VIEWS = ["1", "2", "3", "4", "5", "6", "list"];

/* Иконка текущего вида: сетка плиток или список */
function viewIcon(view) {
  if (view === "list") {
    return `<svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="3" y="5" width="18" height="3" rx="1.5"/>
      <rect x="3" y="10.5" width="18" height="3" rx="1.5"/>
      <rect x="3" y="16" width="18" height="3" rx="1.5"/>
    </svg>`;
  }
  const n = Math.min(parseInt(view, 10) || 2, 6);
  const cols = n <= 2 ? n : n;
  const rows = n;
  const gap = 1.6;
  const cell = (24 - gap * (cols + 1)) / cols;
  let rects = "";
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      rects += `<rect x="${(gap + c * (cell + gap)).toFixed(2)}" y="${(gap + r * (cell + gap)).toFixed(2)}" width="${cell.toFixed(2)}" height="${cell.toFixed(2)}" rx="1"/>`;
    }
  }
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${rects}</svg>`;
}

function applyView(view) {
  const grid = $("grid");
  if (!grid) return;
  grid.classList.remove("view-1", "view-2", "view-3", "view-4", "view-5", "view-6", "view-list");
  grid.classList.add(view === "list" ? "view-list" : "view-" + view);
  const sel = $("f-view");
  if (sel) sel.value = view;
  const ico = $("view-ico");
  if (ico) ico.innerHTML = viewIcon(view);
  try { localStorage.setItem("catalogView", view); } catch (e) {}
}

let savedView = "2";
try { savedView = localStorage.getItem("catalogView") || "2"; } catch (e) {}
if (!VIEWS.includes(savedView)) savedView = "2";
const viewSel = $("f-view");
if (viewSel) viewSel.onchange = e => applyView(e.target.value);
applyView(savedView);

buildSelects();
renderStatic();
render();
syncMeta();
injectSchema();
