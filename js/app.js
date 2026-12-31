// KRISTINAYARS — каталог: рендер, фильтры, модальное окно.
// Зависит от brand.js (BRAND, SITE), order.js (заказ), data.js (CATS, COLORS, PRODUCTS).

const $ = id => document.getElementById(id);

const state = {
  cat: "all",
  cats: null,      // null = не задано; массив = мультифильтр (для плиток)
  gender: "all",
  color: "",       // "" = любой цвет
  sort: "default",
  q: "",
  menuLabel: "",
};

/* ---------- фильтры ---------- */

function filtered() {
  let list = PRODUCTS.filter(p => {
    const catOk = state.cats
      ? state.cats.includes(p.cat)
      : (state.cat === "all" || state.cat === "__none__" ? (state.cat === "__none__" ? false : true) : p.cat === state.cat);
    return catOk &&
      (state.gender === "all" || p.gender === state.gender) &&
      (!state.color || p.colors.includes(state.color)) &&
      (!state.q || p.name.toLowerCase().includes(state.q));
  });
  if (state.sort === "price-asc") list = [...list].sort((a, b) => a.price - b.price);
  if (state.sort === "price-desc") list = [...list].sort((a, b) => b.price - a.price);
  return list;
}

const productUrl = p => `product/${p.id}`;
const cardPrice = p => (p.price_options
  ? "от " + fmtPrice(Math.min(...Object.values(p.price_options)))
  : fmtPrice(p.price));

/* ---------- каталог ---------- */

// Современным браузерам — WebP, остальным — JPEG
const webp = src => src.replace(/\.jpg(\?|$)/, ".webp$1");
// PHOTO_WIDTHS генерируется tools/build_data.py: реальная ширина каждого фото
// и только те варианты 640/960/1280, которые существуют на диске. Иначе браузер
// выбирал несуществующий файл (фото VK шириной 533 px) и картинка не грузилась.
const photoInfo = src => {
  const m = (src || "").match(/^(.*)\.jpg(\?.*)?$/i);
  if (!m) return null;
  const key = m[1].replace(/^(\.\.\/|\.\/|\/)+/, "");
  const info = (window.PHOTO_WIDTHS || {})[key];
  return { base: m[1], q: m[2] || "", info };
};
const srcsetFor = src => {
  const found = photoInfo(src);
  if (!found) return webp(src);
  const { base, q, info } = found;
  if (!info) return `${base}.webp${q}`;
  const list = (info.v || []).map(w => `${base}_${w}.webp${q} ${w}w`);
  list.push(`${base}.webp${q} ${info.w}w`);
  return list.join(", ");
};
const thumbWebp = src => (src||"").replace(/\.jpg(\?.*)?$/i, "_t.webp$1");
const thumbJpg = src => (src||"").replace(/\.jpg(\?.*)?$/i, "_t.jpg$1");

// Уменьшенная копия для плитки каталога (создаётся tools/build_thumbs.py)
const thumb = src => src.replace(/\.jpg(\?|$)/, "_t.jpg$1");

// Меняем фото в галерее: обновляем и <source>, и <img>
function setPhoto(img, src) {
  const source = img.closest("picture")?.querySelector("source");
  if (source) source.srcset = srcsetFor(src);
  img.removeAttribute("srcset");
  img.removeAttribute("sizes");
  img.src = src;
}

function imgTag(p, cls, eager) {
  // Фото берём из выгрузки VK; при отсутствии — цветная заглушка.
  const photos = p.photos || [];
  const src = photos[0] || `images/${p.id}.jpg`;
  const t = thumb(src);
  const loading = eager ? "eager" : "lazy";
  const fetch = eager ? ' fetchpriority="high"' : "";
  return `<div class="${cls}" data-ph="${COLORS[p.colors[0]]?.hex || "#ddd"}">
    <span class="ph-label">KRISTINAYARS</span>
    <picture>
      <source srcset="${webp(t)}" type="image/webp">
      <img src="${t}" alt="${p.name}" loading="${loading}" decoding="async"${fetch}
           width="400" height="480" data-photos='${JSON.stringify(photos)}'>
    </picture>
    ${photos.length > 1 ? `<span class="pcard-badge">1/${photos.length}</span>` : ""}
  </div>`;
}

function render() {
  const list = filtered();
  const gridEl = $("grid"); if (gridEl) gridEl.hidden = false;
  $("count").textContent = `Найдено: ${list.length} из ${PRODUCTS.length}`;
  $("empty").hidden = list.length > 0;

  $("grid").innerHTML = list.map((p, i) => `
    <article class="pcard" data-id="${p.id}">
      ${imgTag(p, "pcard-img", i < 6)}
      <div class="pcard-info">
        <div class="pcard-cat">${CATS[p.cat]}</div>
        <div class="pcard-name">${p.name}</div>
        <div class="pcard-status">Под заказ · 2–3 дня</div>
        <div class="pcard-bottom">
          <span class="pcard-price">${cardPrice(p)}</span>
          <span class="pcard-dots">${p.colors.map(c =>
            `<i data-bg="${COLORS[c]?.hex || "#ddd"}"></i>`).join("")}</span>
        </div>
        <a class="pcard-more" href="${productUrl(p)}">Страница товара \u2197\uFE0E</a>
        <div class="pcard-links">
          <button type="button" class="pcard-cart" data-cart-add="${p.id}">В корзину</button>
        </div>
      </div>
    </article>
  `).join("");

  bindCards();
}

/* Навешиваем обработчики на уже готовые карточки (серверные или js-карточки).
   Вынесено отдельно, чтобы при загрузке страницы не перерисовывать весь каталог:
   в HTML уже есть все 58 карточек, а их замена давала CLS 0.62. */
function bindCards() {
  for (const el of document.querySelectorAll("#grid .pcard, #top-grid .pcard")) {
    if (el.dataset.bound) continue;   // блок «Часто смотрят» не перерисовывается
    el.dataset.bound = "1";
    const p = PRODUCTS.find(x => x.id === +el.dataset.id);
    const more = el.querySelector(".pcard-more");
    if (more) more.onclick = () => ymGoal("product_open", productParams(p));
    el.onclick = e => {
      if (e.target.closest("a")) return;   // ссылки внутри карточки не открывают модалку
      ymGoal("quicklook", productParams(p));
      openModal(+el.dataset.id);
    };
  }

  bindHoverGallery();
}

/* Прокрутка фото в карточке: наведение мыши (десктоп) и свайп (телефон) */
function bindHoverGallery() {
  for (const card of document.querySelectorAll("#grid .pcard, #top-grid .pcard")) {
    if (card.dataset.gallery) continue;
    card.dataset.gallery = "1";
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

/* ---------- описание по разделам (Детали / Состав ткани / О модели) ---------- */

const DESC_LABELS = ["Детали", "Состав ткани", "О модели", "Как выбрать размер",
  "Пожелание под крылышком", "Размеры и стоимость", "Материал"];

function descSections(desc) {
  const out = [];
  let title = null, items = [];
  (desc || "").split("\n").forEach(raw => {
    const line = raw.trim();
    if (!line) return;
    if (line.startsWith("•")) {
      items.push(line.replace(/^•\s*/, ""));
    } else if (DESC_LABELS.includes(line)) {
      if (title !== null || items.length) out.push({ title, items });
      title = line; items = [];
    } else {
      items.push(line);
    }
  });
  if (title !== null || items.length) out.push({ title, items });
  return out;
}

/* Характеристики лентой под ценой — как и на странице товара */
function specStrip(p) {
  const color = (p.colors || []).map(c => COLORS[c]?.name).filter(Boolean).join(", ");
  const cells = p.gift
    ? [
        `Размеры ${Object.keys(p.price_options || {}).join(" / ")}`,
        "Мягкий флис · синтепон",
        "Пожелание под крылышком",
      ]
    : [
        "Размеры 38–58",
        "Рост 152–190 см",
        `Цвет ${color || "уточним в сообщении"}`,
        "Индивидуальный пошив +2 000 ₽",
      ];
  return `<ul class="pdp-trust pdp-spec">${cells.map(x => `<li>${x}</li>`).join("")}</ul>`;
}

/* «Читать полностью»: кнопка появляется только если описание действительно обрезано */
function initDescMore(btnId, clampId) {
  const btn = document.getElementById(btnId);
  const clamp = document.getElementById(clampId);
  if (!btn || !clamp) return { open() {} };

  const setOpen = (open) => {
    clamp.classList.toggle("open", open);
    btn.setAttribute("aria-expanded", String(open));
    btn.textContent = open ? "Свернуть" : "Читать полностью";
    if (!open) { clamp.scrollTop = 0; sync(); }
  };
  const sync = () => {
    if (clamp.classList.contains("open")) { btn.hidden = false; return; }
    btn.hidden = clamp.classList.contains("clamp-fill")
      ? false
      : clamp.scrollHeight <= clamp.clientHeight + 1;
  };

  btn.addEventListener("click", () => setOpen(!clamp.classList.contains("open")));
  requestAnimationFrame(sync);
  window.addEventListener("resize", sync, { passive: true });
  return { open: () => { if (!btn.hidden) setOpen(true); } };
}

/* Логотип Pinterest: красный круг с белой «P» */
const PIN_LOGO = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">' +  '<circle cx="12" cy="12" r="12" fill="#E60023"/>' +
  '<path fill="#fff" d="M9.3 19.9c.2-1 .4-2 .6-2.9l1.2-5.2H9.2c-.3 0-.5-.2-.4-.5l.6-2.7h1.7' +
  'c-.1-2.2 1.2-4 3.6-4 1.2 0 2.1.4 2.6 1.1.4.6.4 1.4.3 2.2l-.6 2.7c-.2.9.2 1.3 1 1.3' +
  '1.2 0 2.1-1.3 2.1-3.2 0-2.7-1.9-4.6-4.8-4.6-3.3 0-5.2 2.4-5.2 4.9 0 1 .4 1.9.8 2.4' +
  '.1.2.1.3 0 .5l-.3 1.3c-.1.3-.3.4-.6.2-1.2-.6-1.9-2.2-1.9-3.6C4.6 11.4 6.8 8 12.1 8' +
  'c4.4 0 7.2 3 7.2 6.4 0 4.4-2.5 7.6-6.1 7.6-1.2 0-2.3-.6-2.7-1.4l-.8 2.9' +
  'c-.3 1.1-.9 2.3-1.4 3.4z"/></svg>';

/* Логотип VK: синий квадрат с белыми буквами */
const VK_LOGO = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">' +
  '<rect x="0" y="0" width="24" height="24" rx="3" fill="#4a76a8"/>' +
  '<text x="12" y="16.5" text-anchor="middle" font-size="10" font-weight="700" fill="#fff" font-family="Arial, sans-serif">VK</text></svg>';

/* Похожие модели для мини-окна: 5 карточек в один ряд */
function relatedBlock(p) {
  const rel = PRODUCTS.filter(x => x.cat === p.cat && x.id !== p.id).slice(0, 5);
  if (!rel.length) return "";
  const cards = rel.map(x => {
    const photo = (x.photos || [])[0] || "";
    const ph = COLORS[x.colors[0]]?.hex || "#ddd";
    const img = photo
      ? `<picture><source srcset="${webp(photo)}" type="image/webp">
         <img src="${photo}" alt="${x.name}" decoding="async"></picture>`
      : "";
    return `<a class="modal-rel-card" href="product/${x.id}">
        <span class="modal-rel-img" data-ph="${ph}">${img}</span>
        <span class="modal-rel-name">${x.name}</span>
        <span class="modal-rel-price">${cardPrice(x)}</span>
      </a>`;
  }).join("");
  return `<div class="modal-rel">
      <h4 class="pdp-desc-h">Похожие модели</h4>
      <div class="modal-rel-row">${cards}</div>
    </div>`;
}

/* ---------- модальное окно ---------- */

function openModal(id) {
  const p = PRODUCTS.find(x => x.id === id);
  if (!p) return;
  const photos = p.photos || [];
  const chart = p.chart || [];
  const sections = descSections(p.desc || "");
  const descNav = sections.some(s => s.title)
    ? `<ul class="pdp-trust pdp-desc-nav">${sections.map((s, i) => s.title
        ? `<li><a href="#md${i}" data-md="${i}">${s.title}</a></li>` : "").join("")}</ul>`
    : "";
  const descHtml = sections.map((s, i) => s.items.length
    ? `<ul class="desc-list desc-group" id="md${i}">${s.items.map(x => `<li>${x}</li>`).join("")}</ul>`
    : "").join("");

  const mNav = photos.length > 1 ? `
          <button class="pdp-nav pdp-nav-prev" type="button" aria-label="Предыдущее фото">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
          </button>
          <button class="pdp-nav pdp-nav-next" type="button" aria-label="Следующее фото">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>
          </button>
          <span class="pdp-counter" id="m-counter">1/${photos.length}</span>` : "";

  $("modal-body").innerHTML = `
    <div class="vA">
      <div class="vA-top">
        <div class="vA-photo">
          <div class="modal-img" id="modal-img" data-ph="${COLORS[p.colors[0]]?.hex || "#ddd"}">
            <span class="ph-label">KRISTINAYARS</span>
            <picture>
              <source srcset="${srcsetFor(photos[0] || "")}" sizes="(max-width: 900px) 100vw, 534px" type="image/webp">
              <img src="${photos[0] || ""}" alt="${p.name}" sizes="(max-width: 900px) 100vw, 534px" fetchpriority="high" decoding="async">
            </picture>
            ${mNav}
          </div>
          ${photos.length > 1 ? `<div class="thumbs">${photos.map((src, i) =>
              `<picture><source srcset="${thumbWebp(src)}" type="image/webp">
                <img src="${thumbJpg(src)}" alt="${p.name} — фото ${i + 1}" loading="lazy" decoding="async" class="${i === 0 ? "active" : ""}" data-src="${src}"></picture>`).join("")}</div>` : ""}
        </div>
        <div class="vA-info">
          <div class="modal-cat">${CATS[p.cat]} · ${p.gender === "m" ? "Мужское" : p.gender === "f" ? "Женское" : "Унисекс"}</div>
          <div class="modal-name">${p.name}</div>
          <div class="vA-price" data-price-id="${p.id}">${priceLabel(p)}</div>
          ${specStrip(p)}
          ${descNav}
          <div class="desc-clamp clamp-fill" id="m-desc-clamp">${descHtml}</div>
        </div>
      </div>
      <div class="vA-photo-actions">
        ${chart.length ? `
        <button class="chart-link" type="button" data-chart="${chart[0]}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
               stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
            <rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 4v16"/>
          </svg>
          Таблица размеров — открыть полностью
        </button>` : ""}
        <button class="desc-more" type="button" id="m-desc-more"
                aria-controls="m-desc-clamp" aria-expanded="false" hidden>Читать полностью</button>
      </div>
      <div class="vA-bar">
        ${orderBlockHtml(p, "modal", true, "")}
        <div class="modal-actions">
          <a class="btn btn-outline" target="_blank" rel="noopener noreferrer"
             href="${p.url || "https://vk.com/market/product/"}">${VK_LOGO} Смотреть в VK</a>
          ${p.pin ? `<a class="btn btn-outline" target="_blank" rel="noopener noreferrer"
             href="${p.pin}">${PIN_LOGO} Смотреть в Pinterest</a>` : ""}
          <a class="btn btn-outline" href="${productUrl(p)}">Страница товара</a>
        </div>
      </div>
      ${relatedBlock(p)}
    </div>`;

  const mDescToggle = initDescMore("m-desc-more", "m-desc-clamp");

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

  // якорная строка описания: прокручиваем мини-окно к нужному разделу
  $("modal-body").querySelectorAll(".pdp-desc-nav a").forEach(a => {
    a.onclick = (e) => {
      e.preventDefault();
      mDescToggle.open();
      const t = $("modal-body").querySelector(a.getAttribute("href"));
      if (t) t.scrollIntoView({ behavior: "smooth", block: "start" });
    };
  });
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
  const tile = $("modal-body").querySelector(".chart-tile, .chart-link");
  if (tile) {
    tile.onclick = () => {
      ymGoal("size_table_open", productParams(p));
      openChart(tile.dataset.chart);
    };
  }

  // блок заказа: размер, рост, индивидуальный пошив
  mountOrder($("modal-body"), p, "");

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

  const social = (ico, href, label) =>
    `<li>${icon(ico)}<a href="${href}" target="_blank" rel="noopener noreferrer">${label}</a></li>`;

  $("contacts-list").innerHTML = `
    <div class="contacts-col">
      <ul class="contacts-list">
        <li>${icon("phone")}<span><small>Телефон</small><a href="tel:${BRAND.phone.replace(/[^+\d]/g, "")}">${BRAND.phone}</a></span></li>
        <li>${icon("mail")}<span><small>Почта</small><a href="mailto:${BRAND.email}">${BRAND.email}</a></span></li>
        <li>${icon("pin")}<span><small>Адрес</small><span class="contact-value">${BRAND.address}</span></span></li>
        <li>${icon("doc")}<span><small>Документы</small><a href="/offer/">Публичная оферта</a></span></li>
      </ul>
    </div>
    <div class="contacts-col">
      <ul class="contacts-list">
        ${social("vk", BRAND.vk, "Группа ВК")}
        ${social("vk", BRAND.market, "Маркет")}
        ${social("telegram", BRAND.tg, "Группа Telegram")}
        ${social("telegram", BRAND.bot, "Бот Telegram")}
        ${social("dzen", BRAND.dzen, "Дзен")}
        ${social("avito", BRAND.avito, "Авито")}
        ${social("pinterest", BRAND.pinterest, "Pinterest")}
      </ul>
    </div>`;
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

let searchTimer = 0;
let searchSent = "";
$("f-search").oninput = e => {
  state.q = e.target.value.trim().toLowerCase();
  if (!state.q && state.cat === "all" && !state.menuLabel) { renderHome(); return; }
  render();
  // событие поиска — с дебаунсом: не на каждое нажатие, а один раз на запрос.
  // search_term — стандартный параметр GA4 для отчёта «Поиск на сайте».
  clearTimeout(searchTimer);
  const q = state.q;
  if (!q) return;
  searchTimer = setTimeout(() => {
    if (q === searchSent) return;
    searchSent = q;
    ymGoal("search", {
      search_term: q.slice(0, 100),
      search_term_length: q.length,
      results: filtered().length,
    });
    // стандартное событие GA4 — наполняет встроенный отчёт «Поиск на сайте»
    if (window.gtag) {
      window.gtag("event", "view_search_results", {
        search_term: q.slice(0, 100),
        results: filtered().length,
      });
    }
  }, 700);
};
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
  if (e.key === "Escape") {
    $("f-search-btn").click(); $("f-search").value = ""; state.q = "";
    state.cat = "all"; state.menuLabel = "";
    if (state.cat === "all" && !state.menuLabel) renderHome(); else render();
  }
};
const filterUsed = (filter, value) => ymGoal("filter_use", { filter: filter, filter_value: String(value), results: filtered().length });

function syncCatalogActive() {
  const box = $("catalog-active");
  const label = $("catalog-active-label");
  if (!box || !label) return;
  const active = state.menuLabel || (state.cat !== "all" && state.cat !== "__none__");
  if (active && state.menuLabel) {
    box.hidden = false;
    label.textContent = state.menuLabel;
  } else {
    box.hidden = true;
    label.textContent = "";
  }
}

const HOME_IDS = ["14473589","14473673","14473619","14473645","14473580"];
const HOME_ID_SET = new Set(HOME_IDS);
let homeHTML = "";

function buildHomeHTML() {
  const grid = $("grid");
  if (!grid) return "";
  const byId = new Map();
  grid.querySelectorAll(".pcard[data-id]").forEach(c => byId.set(c.dataset.id, c.outerHTML));
  const picked = HOME_IDS.filter(id => byId.has(id)).map(id => byId.get(id));
  if (picked.length) return picked.join("\n");
  return grid.innerHTML;
}

function renderHome() {
  const grid = $("grid");
  if (!grid) return;
  if (homeHTML) grid.innerHTML = homeHTML;
  bindCards();
  const n = grid.querySelectorAll(".pcard").length;
  $("count").textContent = `Найдено: ${n} из ${n}`;
  // в режиме плиток товары скрыты до выбора плитки/фильтра
  if (document.getElementById('catalog-tiles')) { grid.hidden = true; const e=$("empty"); if(e) e.hidden=true; }
}

function resetCatalog() {
  state.cat = "all"; state.cats = null; state.gender = "all"; state.color = "";
  state.sort = "default"; state.q = ""; state.menuLabel = "";
  const s = $("f-search");
  if (s) s.value = "";
  const ns = $("nav-search-input");
  if (ns) { ns.value = ""; ns.hidden = true; }
  $("search-wrap").classList.remove("open");
  if (s) s.hidden = true;
  document.querySelectorAll(".cmenu-btn.is-active,.cmenu-item.is-active,.catalog-tile.is-active").forEach(el => el.classList.remove("is-active"));
  document.querySelectorAll(".cmenu.open").forEach(el => el.classList.remove("open"));
  document.body.classList.remove("catalog-view");
  const section = $("catalog"); if (section) section.style.display = "";
  const grid = $("grid"); if (grid) grid.hidden = true;
  const empty = $("empty"); if (empty) empty.hidden = true;
  syncCatalogActive();
  renderHome();
}

const catReset = $("catalog-reset");
if (catReset) catReset.onclick = resetCatalog;

(function initTiles(){
  const root = document.getElementById('catalog-tiles');
  if (!root) return;
  root.addEventListener('click', (e)=>{
    const btn = e.target.closest('[data-tile]');
    if(!btn) return;
    const tile = btn.dataset.tile;
    root.querySelectorAll('.catalog-tile').forEach(b=>b.classList.toggle('is-active', b===btn));
    state.q=''; const fs=document.getElementById('f-search'); if(fs) { fs.value=''; fs.hidden=true; }
    state.gender='all'; state.color=''; state.menuLabel='';
    state.cat='all'; state.cats=null;
    if(tile==='all'){ state.cats=null; state.cat='all'; state.menuLabel='Все товары'; }
    else if(tile==='outer'){ state.cats=null; state.cat='outer'; state.menuLabel='Верхняя одежда'; }
    else if(tile==='sport'){ state.cats=['suits','hoodies','pants','tees']; state.cat='all'; state.menuLabel='Спорт'; }
    else if(tile==='interior'){ state.cats=null; state.cat='__none__'; state.menuLabel='Интерьер'; }
    else if(tile==='lingerie'){ state.cats=['tops','panties','lacc']; state.cat='all'; state.menuLabel='Нижнее бельё'; }
    syncCatalogActive();
    const grid = document.getElementById('grid'); if(grid) grid.hidden = false;
    render();
  });
})();

// Меню каталога: Женское / Мужское / Интерьер
(function initCatalogMenu() {
  const nav = $("catalog-nav");
  if (!nav) return;
  const menus = Array.from(nav.querySelectorAll(".cmenu"));

  function closeMenus() {
    menus.forEach(m => {
      m.classList.remove("open");
      const btn = m.querySelector(".cmenu-btn");
      if (btn) btn.setAttribute("aria-expanded", "false");
      m.querySelectorAll(".cmenu-group.open").forEach(g => {
        g.classList.remove("open");
        const p = g.querySelector(".cmenu-parent");
        if (p) p.setAttribute("aria-expanded", "false");
      });
    });
  }

  menus.forEach(menu => {
    const btn = menu.querySelector(".cmenu-btn");
    if (!btn) return;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const isOpen = menu.classList.contains("open");
      closeMenus();
      if (!isOpen) {
        menu.classList.add("open");
        btn.setAttribute("aria-expanded", "true");
      }
    });
  });

  // 18+ gate
  const AGE_KEY = "ky_age_ok";
  let agePending = null;
  const ageModal = $("age-modal");
  const ageYes = $("age-yes");
  const ageNo = $("age-no");
  function isAgeOk() { try { return localStorage.getItem(AGE_KEY) === "1"; } catch (e) { return false; } }
  function openAgeGate(cb) {
    agePending = cb || null;
    if (!ageModal) { if (cb) cb(); return; }
    ageModal.hidden = false;
    ageModal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
  }
  function closeAgeGate(allow) {
    if (!ageModal) return;
    ageModal.hidden = true;
    ageModal.setAttribute("aria-hidden", "true");
    const modalOpen = $("modal") && !$("modal").hidden;
    document.body.style.overflow = modalOpen ? "hidden" : "";
    const cb = agePending; agePending = null;
    if (allow) { try { localStorage.setItem(AGE_KEY, "1"); } catch (e) {} if (cb) cb(); }
  }
  if (ageYes) ageYes.onclick = () => closeAgeGate(true);
  if (ageNo) ageNo.onclick = () => closeAgeGate(false);
  if (ageModal) ageModal.addEventListener("click", (e) => { if (e.target === ageModal) closeAgeGate(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && ageModal && !ageModal.hidden) closeAgeGate(false); });
  function withAgeGate(el, cb) {
    if (el && el.dataset.ageGate === "18" && !isAgeOk()) { openAgeGate(cb); return true; }
    return false;
  }
  window.__withAgeGate = withAgeGate;

  nav.querySelectorAll(".cmenu-parent").forEach(parent => {
    parent.addEventListener("click", (e) => {
      e.stopPropagation();
      const group = parent.closest(".cmenu-group");
      const isOpen = group.classList.contains("open");
      const run = () => {
        const panel = parent.closest(".cmenu-panel");
        if (panel) panel.querySelectorAll(".cmenu-group.open").forEach(g => {
          if (g !== group) {
            g.classList.remove("open");
            const p = g.querySelector(".cmenu-parent");
            if (p) p.setAttribute("aria-expanded", "false");
          }
        });
        group.classList.toggle("open", !isOpen);
        parent.setAttribute("aria-expanded", String(!isOpen));
      };
      if (!isOpen && withAgeGate(parent, run)) return;
      run();
    });
  });

  nav.querySelectorAll(".cmenu-item[data-cat]").forEach(item => {
    item.addEventListener("click", (e) => {
      const href = item.getAttribute("href") || "";
      if (href && !href.startsWith("#")) {
        if (withAgeGate(item, () => { location.href = href; })) { e.preventDefault(); e.stopPropagation(); return; }
        return; // let browser navigate
      }
      e.stopPropagation();
      const run = () => {
        const cat = item.dataset.cat || "all";
        const gender = item.dataset.gender || "all";
        const q = (item.dataset.q || "").toLowerCase();
        state.cat = cat;
        state.cats = null;
        state.gender = gender;
        state.q = q;
        // label: top menu + parent + item
        const menuBtn = item.closest(".cmenu")?.querySelector(".cmenu-btn");
        const parent = item.closest(".cmenu-group")?.querySelector(".cmenu-parent");
        const parts = [];
        if (menuBtn) parts.push(menuBtn.textContent.trim());
        if (parent) parts.push(parent.textContent.trim());
        parts.push(item.textContent.trim());
        state.menuLabel = parts.join(" / ");

        nav.querySelectorAll(".cmenu-btn.is-active,.cmenu-item.is-active").forEach(el => el.classList.remove("is-active"));
        if (menuBtn) menuBtn.classList.add("is-active");
        item.classList.add("is-active");
        closeMenus();
        syncCatalogActive();
        render();
        filterUsed("menu", state.menuLabel);
        const section = $("catalog");
        if (section) section.scrollIntoView({ behavior: "smooth", block: "start" });
      };
      if (withAgeGate(item, run)) return;
      run();
    });
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#catalog-nav")) closeMenus();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMenus(); });
})();
$("modal-close").onclick = closeModal;
$("modal-x").onclick = closeModal;
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (isChartOpen()) return;   // таблицу размеров закрывает chart.js
  closeModal();
});

const navLinks = document.querySelector(".nav-links");
const closeMenu = () => {
  if (!navLinks) return;
  navLinks.classList.remove("open");
  const b = $("burger");
  if (b) b.setAttribute("aria-expanded", "false");
};

if ($("burger")) {
  $("burger").dataset.bound = "1";
  $("burger").onclick = (e) => {
    e.stopPropagation();
    const open = navLinks.classList.toggle("open");
    $("burger").setAttribute("aria-expanded", String(open));
  };
}
if (navLinks) navLinks.addEventListener("click", e => {
  if (e.target.closest("a")) closeMenu();
});
document.addEventListener("click", e => {
  if (!navLinks || !navLinks.classList.contains("open")) return;
  if (!e.target.closest(".nav")) closeMenu();
});
window.addEventListener("scroll", closeMenu, { passive: true });

// Каталог в меню (десктоп + мобильный)
const navCatalogToggle = $("nav-catalog-toggle");
if (navCatalogToggle) {
  navCatalogToggle.dataset.bound = "1";
  navCatalogToggle.onclick = (e) => {
    e.preventDefault(); e.stopPropagation();
    const item = navCatalogToggle.closest(".nav-item-catalog");
    const open = item.classList.toggle("open");
    navCatalogToggle.setAttribute("aria-expanded", String(open));
  };
  document.addEventListener("click", (e) => {
    const item = navCatalogToggle.closest(".nav-item-catalog");
    if (!item || !item.classList.contains("open")) return;
    if (!e.target.closest(".nav-item-catalog")) {
      item.classList.remove("open");
      navCatalogToggle.setAttribute("aria-expanded", "false");
    }
  });
}
document.querySelectorAll(".nav-sub-toggle").forEach(btn => {
  btn.addEventListener("click", (e) => {
    e.preventDefault(); e.stopPropagation();
    const group = btn.closest(".nav-subgroup");
    if (!group) return;
    const isOpen = group.classList.contains("open");
    const run = () => {
      const parent = group.parentElement;
      if (parent) {
        parent.querySelectorAll(":scope > .nav-subgroup.open").forEach(g => {
          if (g === group) return;
          g.classList.remove("open");
          const t = g.querySelector(":scope > .nav-sub-toggle");
          if (t) t.setAttribute("aria-expanded", "false");
          g.querySelectorAll(".nav-subgroup.open").forEach(inner => {
            inner.classList.remove("open");
            const it = inner.querySelector(":scope > .nav-sub-toggle");
            if (it) it.setAttribute("aria-expanded", "false");
          });
        });
      }
      const next = !isOpen;
      group.classList.toggle("open", next);
      btn.setAttribute("aria-expanded", String(next));
    };
    const gate = window.__withAgeGate;
    if (!isOpen && typeof gate === "function" && gate(btn, run)) return;
    run();
  });
});
document.querySelectorAll(".nav-subitem[data-nav-cat]").forEach(item => {
  item.addEventListener("click", (e) => {
    const href = item.getAttribute("href") || "";
    if (href && !href.startsWith("#")) {
      const gate = window.__withAgeGate;
      if (typeof gate === "function" && gate(item, () => { location.href = href; })) { e.preventDefault(); e.stopPropagation(); return; }
      return; // let browser navigate
    }
    e.preventDefault(); e.stopPropagation();
    const run = () => {
      state.cat = item.dataset.navCat || "all";
      state.cats = null;
      state.gender = item.dataset.navGender || "all";
      state.q = (item.dataset.navQ || "").toLowerCase();
      // label
      const parts = [];
      const top = item.closest(".nav-links")?.querySelector("#nav-catalog-toggle");
      // build from parent toggles
      const toggles = [];
      let g = item.closest(".nav-subgroup");
      while (g) { const t=g.querySelector(':scope > .nav-sub-toggle'); if(t) toggles.unshift(t.textContent.trim()); g = g.parentElement.closest('.nav-subgroup'); }
      parts.push('Каталог'); parts.push(...toggles); parts.push(item.textContent.trim());
      state.menuLabel = parts.join(' / ');
      closeMenu();
      syncCatalogActive();
      document.body.classList.add("catalog-view");
      render();
      filterUsed("menu", state.menuLabel);
      const section = $("catalog");
      if (section) { section.style.display = "block"; section.scrollIntoView({ behavior: "smooth", block: "start" }); }
    };
    const gate = window.__withAgeGate;
    if (typeof gate === "function" && gate(item, run)) return;
    run();
  });
});

const navSearchBtn = $("nav-search-btn");
if (navSearchBtn) {
  navSearchBtn.dataset.bound = "1";
  const navSearchInput = $("nav-search-input");
  const syncSearch = (val) => {
    const v = String(val || "");
    const i = $("f-search");
    if (i && i.value !== v) i.value = v;
    if (navSearchInput && navSearchInput.value !== v) navSearchInput.value = v;
    state.q = v.toLowerCase();
    if (v.trim()) {
      document.body.classList.add("catalog-view");
      const section = $("catalog");
      if (section) section.style.display = "block";
      render();
      return;
    }
    if (!state.menuLabel && (state.cat === "all" || !state.cat) && (!state.cats || !state.cats.length)) {
      document.body.classList.remove("catalog-view");
      const section = $("catalog"); if (section) section.style.display = ""; 
      renderHome();
      return;
    }
    render();
  };
  if (navSearchInput) {
    navSearchInput.addEventListener("input", (e) => syncSearch(e.target.value));
    navSearchInput.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
      state.cat = "all"; state.menuLabel = ""; navSearchInput.hidden = true; navSearchInput.value = ""; syncSearch(""); }
    });
  }
  const fSearch = $("f-search");
  if (fSearch) fSearch.addEventListener("input", (e) => {
    syncSearch(e.target.value);
  });

  navSearchBtn.onclick = (e) => {
    e.preventDefault();
    const mobile = window.innerWidth <= 760;
    if (mobile && navSearchInput) {
      const willOpen = navSearchInput.hidden;
      navSearchInput.hidden = !willOpen;
      if (willOpen) { navSearchInput.focus(); }
      else { navSearchInput.value = ""; syncSearch(""); }
      return;
    }
    const section = $("catalog");
    if (section) {
      section.style.display = "block";
      section.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    document.body.classList.add("catalog-view");
    const w = $("search-wrap"), i = $("f-search");
    if (w && i) { w.classList.add("open"); i.hidden = false; i.focus(); }
  };
}


renderStatic();
// Серверные карточки уже лежат в HTML — на главной оставляем только 5 выбранных.
homeHTML = buildHomeHTML();
const hasQuery = !!new URLSearchParams(location.search).get("q");
if (!hasQuery) {
  renderHome();
} else {
  render();
}
syncCatalogActive();
syncMeta();
injectSchema();

// Если пришли по #catalog (в т.ч. с внутренних страниц/моб. поиска) — показать каталог
function revealCatalogFromHash() {
  if (location.hash !== '#catalog') return;
  const section = $("catalog");
  if (section) section.style.display = "block";
  document.body.classList.add("catalog-view");
}
revealCatalogFromHash();
window.addEventListener("hashchange", revealCatalogFromHash);
