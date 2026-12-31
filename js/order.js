// KRISTINAYARS — общий модуль заказа: размер, рост, индивидуальный пошив и ссылки
// на мессенджеры. Используется и в модальном окне каталога, и на страницах товара.

const SIZES = [38, 40, 42, 44, 46, 48, 50, 52, 54, 56, 58];
// У моделей со своей размерной сеткой (например, бельё XS–XL) размеры заданы в товаре.
const sizesOf = p => (p && Array.isArray(p.sizes) && p.sizes.length ? p.sizes : SIZES);
const HEIGHTS = [152, 156, 160, 164, 168, 172, 176, 180, 184, 188, 190];
const ORDER_KEY = "kristinayars.order";
const MADE_TO_MEAT = "Индивидуальный пошив по меркам (+2 000 ₽)";

const fmtPrice = n => Number(n).toLocaleString("ru-RU") + " ₽";

// У товаров с несколькими размерами цена зависит от выбранного размера.
const priceOf = (p, size) => {
  if (p && p.price_options && size && p.price_options[size]) return p.price_options[size];
  return p ? p.price : 0;
};
const priceLabel = (p, size) => {
  if (p && p.price_options) {
    if (size && !p.price_options[size]) return "По запросу";
    const min = Math.min(...Object.values(p.price_options));
    return (size ? "" : "от ") + fmtPrice(priceOf(p, size) || min);
  }
  return fmtPrice(p ? p.price : 0);
};
const updatePriceDisplay = (p, size) => {
  const label = priceLabel(p, size);
  document.querySelectorAll('[data-price-id="' + p.id + '"]').forEach(el => {
    el.textContent = label;
  });
};

function loadOrderPrefs() {
  try { return JSON.parse(localStorage.getItem(ORDER_KEY)) || {}; }
  catch { return {}; }
}

function saveOrderPrefs(prefs) {
  try { localStorage.setItem(ORDER_KEY, JSON.stringify(prefs)); } catch { }
}

// Метки источника: видно в Метрике, откуда пришла заявка.
const UTM = "?utm_source=site&utm_medium=order&utm_campaign=order";

// Текст заказа для мессенджера.
function orderMessage(p, opts = {}) {
  const lines = [
    `Здравствуйте! Хочу заказать: ${p.name}`,
    `Цена: ${priceLabel(p, opts.size)}`,
  ];
  if (opts.size) lines.push(`Размер: ${opts.size}`);
  if (opts.height) lines.push(`Рост: ${opts.height} см`);
  if (opts.madeToMeat) lines.push(MADE_TO_MEAT);
  if (p.price_options && opts.size && !p.price_options[opts.size]) {
    lines.push("Больший размер: под заказ, стоимость обсуждается отдельно");
  }
  if (p.url) lines.push(`Карточка в VK: ${p.url}`);
  lines.push(`Сайт: ${siteUrl("product/" + p.id)}${UTM}`);
  return lines.join("\n");
}

// Ссылки «написать» с уже подставленными параметрами заказа.
function orderLinks(p, opts = {}) {
  const msg = orderMessage(p, opts);
  const page = siteUrl("product/" + p.id) + UTM;
  return {
    vk: "https://vk.me/kristinayars?text=" + encodeURIComponent(msg),
    tg: "https://t.me/KRISTINAYARS_bot?text=" + encodeURIComponent(msg),
  };
}

// Блок выбора размера/роста + кнопки заказа. Возвращает HTML.
function orderBlockHtml(p, uid, shortTg, base) {
  const prefs = loadOrderPrefs();
  const sizes = sizesOf(p);
  const selectedSize = p.price_options
    ? (sizes.indexOf(String(prefs.size)) >= 0 ? String(prefs.size) : sizes[0])
    : String(prefs.size);
  const sizeOpts = p.price_options ? sizes.map(s =>
    `<option value="${s}"${String(selectedSize) === String(s) ? " selected" : ""}>${s}</option>`
  ).join("") : ['<option value="">Не выбран</option>']
    .concat(sizes.map(s => `<option value="${s}"${selectedSize === String(s) ? " selected" : ""}>${s}</option>`))
    .join("");
  const heightOpts = ['<option value="">Не выбран</option>']
    .concat(HEIGHTS.map(h => `<option value="${h}"${prefs.height === h ? " selected" : ""}>${h} см</option>`))
    .join("");
  return `
    <div class="order${p.sizes ? " order-no-height" : ""}" data-order="${uid}" data-id="${p.id}">
      <div class="order-row">
        <label class="sel"><span>${p.price_options ? "Размер, см" : "Размер"}</span>
          <select class="o-size">${sizeOpts}</select>
        </label>
        <label class="sel"${p.sizes ? " hidden" : ""}><span>Рост, см</span>
          <select class="o-height">${heightOpts}</select>
        </label>
      </div>
      ${p.no_custom ? "" : `<label class="order-check">
        <input type="checkbox" class="o-mt"${prefs.madeToMeat ? " checked" : ""}>
        <span>Индивидуальный пошив по моим меркам (+2 000 ₽)</span>
      </label>`}
      <div class="order-actions">
        <a class="btn btn-outline o-vk order-desktop-only" target="_blank" rel="noopener noreferrer"><span class="lbl-full">Написать в VK</span><span class="lbl-short">VK</span></a>
        <a class="btn btn-outline o-tg order-desktop-only" target="_blank" rel="noopener noreferrer"><span class="lbl-full">${shortTg ? "Telegram" : "Написать в Telegram"}</span><span class="lbl-short">Telegram</span></a>
        <a class="order-pay order-desktop-only" href="${base || ""}order/?id=${p.id}" data-order-pay>Оплатить</a>
        <button type="button" class="order-cart order-cart-single" data-order-cart>В корзину</button>
      </div>
      <p class="order-hint">${p.order_hint || (p.lingerie ? "Цвет и размер подтвердим в сообщении перед отправкой, изготовление 2–3 рабочих дня." : "Все изделия шьём под заказ. Цвет уточним в сообщении, изготовление 2–3 рабочих дня.")}</p>
      ${p.lingerie ? `<p class="order-lingerie-hint">Нижнее бельё: возврат надлежащего качества не производится (п. 5 перечня, ПП РФ от 30.05.2026 № 657). Вернём только при несоответствии цвета или размера заказу. <a href="${base || ""}returns/#s7">Условия возврата →</a></p>` : ""}
    </div>`;
}

// Подключает блок заказа: обновляет цену и ссылки при смене параметров.
function mountOrder(root, p, base) {
  base = base || "";
  const box = root.querySelector(".order");
  if (!box) return;
  const sizeSel = box.querySelector(".o-size");
  const heightSel = box.querySelector(".o-height");
  const mtChk = box.querySelector(".o-mt");
  const vk = box.querySelector(".o-vk");
  const tg = box.querySelector(".o-tg");
  const params = () => productParams({ ...p, price: priceOf(p, sizeSel.value) || p.price });

  const sync = () => {
    const madeToMeat = !!(mtChk && mtChk.checked);
    const opts = {
      size: sizeSel.value,
      height: heightSel.value,
      madeToMeat,
    };
    const onRequest = !!(p.price_options && sizeSel.value && !p.price_options[sizeSel.value]);
    saveOrderPrefs(opts);
    updatePriceDisplay(p, sizeSel.value);
    const links = orderLinks(p, opts);
    if (vk) vk.href = links.vk;
    if (tg) tg.href = links.tg;
    const pay = box.querySelector("[data-order-pay]");
    if (pay) {
      pay.href =
        (base || "") + "order/?id=" + p.id +
        "&size=" + encodeURIComponent(sizeSel.value) +
        "&height=" + encodeURIComponent(heightSel.value) +
        (madeToMeat ? "&mt=1" : "");
      pay.classList.toggle("btn-disabled", onRequest);
      pay.onclick = () => ymGoal("order_start", { ...params(), size: sizeSel.value, height: heightSel.value });
    }
    const cartBtn = box.querySelector("[data-order-cart]");
    if (cartBtn) {
      cartBtn.disabled = onRequest;
      cartBtn.onclick = () => {
        if (typeof cartAdd !== "function") {
          location.href = (base || "") + "order/?id=" + p.id +
            "&size=" + encodeURIComponent(sizeSel.value) +
            "&height=" + encodeURIComponent(heightSel.value) +
            (madeToMeat ? "&mt=1" : "");
          return;
        }
        cartAdd({
          id: p.id,
          size: sizeSel.value,
          height: heightSel.value,
          custom: madeToMeat,
          price: priceOf(p, sizeSel.value),
        });
        ymGoal("cart_add", { ...params(), size: sizeSel.value, height: heightSel.value });
      };
    }
  };

  sizeSel.onchange = () => { sync(); ymGoal("order_size", params()); };
  if (heightSel) heightSel.onchange = () => { sync(); ymGoal("order_height", params()); };
  if (mtChk) mtChk.onchange = () => { sync(); ymGoal("order_custom", params()); };
  if (vk) vk.addEventListener("click", () => ymGoal("order_vk", { ...params(), size: sizeSel.value, height: heightSel.value }));
  if (tg) tg.addEventListener("click", () => ymGoal("order_tg", { ...params(), size: sizeSel.value, height: heightSel.value }));
  sync();
}
