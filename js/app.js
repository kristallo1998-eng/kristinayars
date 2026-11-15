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
      ymGoal("quicklook");
      openModal(+el.dataset.id);
    };

  bindHoverGallery();
}

/* Прокрутка фото в карточке: наведение мыши (десктоп) и свайп (телефон) */
function bindHoverGallery() {
  for (const card of $("grid").querySelectorAll(".pcard")) {
    const img = card.querySelector(".pcard-img img");
    const badge = card.querySelector(".pcard-badge");
    let photos = [];
    try { photos = JSON.parse(img?.dataset.photos || "[]"); } catch { }
    if (!img || photos.length < 2) continue;

    let i = 0, timer = null;
    const set = (n) => {
      i = (n + photos.length) % photos.length;
      setPhoto(img, photos[i]);
      if (badge) badge.textContent = `${i + 1}/${photos.length}`;
    };

    card.addEventListener("mouseenter", () => {
      timer = setInterval(() => set(i + 1), 1200);
    });
    card.addEventListener("mouseleave", () => {
      clearInterval(timer);
      timer = null;
      set(0);
    });

    // свайп по фото в карточке — листаем фото, не открывая окно
    let x0 = null, y0 = null, swiped = false;
    const im = card.querySelector(".pcard-img");
    im.addEventListener("touchstart", e => {
      x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; swiped = false;
    }, { passive: true });
    im.addEventListener("touchend", e => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      const dy = e.changedTouches[0].clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) {
        swiped = true;
        set(dx < 0 ? i + 1 : i - 1);
      }
      x0 = null; y0 = null;
    }, { passive: true });
    card.addEventListener("click", e => {
      if (swiped) { e.stopPropagation(); e.preventDefault(); }
    }, true);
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

  const mNav = photos.length > 1 ? `
          <button class="pdp-nav pdp-nav-prev" type="button" aria-label="Предыдущее фото">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
          </button>
          <button class="pdp-nav pdp-nav-next" type="button" aria-label="Следующее фото">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>
          </button>
          <span class="pdp-counter" id="m-counter">1/${photos.length}</span>` : "";

  $("modal-body").innerHTML = `
    <div class="modal-grid">
      <div>
        <div class="modal-img" id="modal-img" style="--ph:${COLORS[p.colors[0]]?.hex || "#ddd"}">
          <span class="ph-label">KRISTINAYARS</span>
          <picture>
            <source srcset="${webp(photos[0] || "")}" type="image/webp">
            <img src="${photos[0] || ""}" alt="${p.name}" decoding="async" onerror="this.style.display='none'">
          </picture>
          ${mNav}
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

  // галерея: клик по миниатюре, стрелки и свайп/драг меняют главное фото
  const main = $("modal-img").querySelector("img");
  const mThumbs = Array.from($("modal-body").querySelectorAll(".thumbs img"));
  const mCounter = $("m-counter");
  const mPrev = $("modal-body").querySelector(".pdp-nav-prev");
  const mNext = $("modal-body").querySelector(".pdp-nav-next");
  let mIdx = 0;
  const mShow = (n) => {
    if (!photos.length) return;
    mIdx = (n + photos.length) % photos.length;
    setPhoto(main, photos[mIdx]);
    mThumbs.forEach((o, k) => o.classList.toggle("active", k === mIdx));
    if (mCounter) mCounter.textContent = `${mIdx + 1}/${photos.length}`;
  };
  mThumbs.forEach((t, k) => t.onclick = () => mShow(k));
  if (mPrev) mPrev.onclick = (e) => { e.preventDefault(); e.stopPropagation(); mShow(mIdx - 1); };
  if (mNext) mNext.onclick = (e) => { e.preventDefault(); e.stopPropagation(); mShow(mIdx + 1); };

  const mBox = $("modal-img");
  if (mBox && photos.length > 1) {
    let x0 = null, y0 = null, pid = null;
    const isNav = (t) => t && t.closest && t.closest(".pdp-nav");
    const start = (e) => {
      if (isNav(e.target)) { x0 = null; return; }
      if (e.pointerType === "mouse" && e.button !== 0) return;
      x0 = e.clientX; y0 = e.clientY; pid = e.pointerId ?? null;
      try { if (mBox.setPointerCapture && e.pointerId != null) mBox.setPointerCapture(e.pointerId); } catch (_) {}
    };
    const end = (e) => {
      if (x0 === null) return;
      if (pid != null && e.pointerId != null && e.pointerId !== pid) return;
      const dx = e.clientX - x0, dy = e.clientY - y0;
      if (Math.abs(dx) > 30 && Math.abs(dx) > Math.abs(dy)) mShow(mIdx + (dx < 0 ? 1 : -1));
      x0 = null; y0 = null; pid = null;
    };
    if (window.PointerEvent) {
      mBox.addEventListener("pointerdown", start);
      mBox.addEventListener("pointerup", end);
      mBox.addEventListener("pointercancel", () => { x0 = null; pid = null; });
    } else {
      mBox.addEventListener("touchstart", (e) => { const t = e.touches[0]; if (!isNav(e.target)) { x0 = t.clientX; y0 = t.clientY; } }, { passive: true });
      mBox.addEventListener("touchend", (e) => {
        if (x0 === null) return;
        const t = e.changedTouches[0];
        const dx = t.clientX - x0, dy = t.clientY - y0;
        if (Math.abs(dx) > 30 && Math.abs(dx) > Math.abs(dy)) mShow(mIdx + (dx < 0 ? 1 : -1));
        x0 = null; y0 = null;
      }, { passive: true });
      mBox.addEventListener("touchcancel", () => { x0 = null; }, { passive: true });
    }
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

$("f-search").oninput = e => { state.q = e.target.value.trim().toLowerCase(); render(); ymGoal("search"); };
$("f-search-btn").onclick = () => {
  const w = $("search-wrap"), i = $("f-search");
  const open = !w.classList.contains("open");
  w.classList.toggle("open", open);
  i.hidden = !open;
  if (open) i.focus();
};

// Пришли по ссылке «Найти» со страницы 404: /?q=текст — подставляем в поиск
(function () {
  const q = new URLSearchParams(location.search).get("q");
  if (!q) return;
  const input = $("f-search");
  state.q = q.trim().toLowerCase();
  input.value = q;
  $("search-wrap").classList.add("open");
  input.hidden = false;
  render();
})();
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


buildSelects();
renderStatic();
render();
syncMeta();
injectSchema();
