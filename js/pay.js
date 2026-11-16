/* Страница оплаты /order/: выбор модели, расчёт суммы, отправка заказа */

(function () {
  const model = document.getElementById("op-model");
  const size = document.getElementById("op-size");
  const height = document.getElementById("op-height");
  const name = document.getElementById("op-name");
  const contact = document.getElementById("op-contact");
  const city = document.getElementById("op-city");
  const custom = document.getElementById("op-custom");
  const sum = document.getElementById("op-sum");
  const tg = document.getElementById("op-send-tg");
  const vk = document.getElementById("op-send-vk");
  if (!model || typeof PRODUCTS === "undefined") return;

  const SIZES = [];
  for (let s = 38; s <= 58; s += 2) SIZES.push(s);
  const HEIGHTS = [];
  for (let h = 152; h <= 190; h += 2) HEIGHTS.push(h);

  function fill(sel, values, placeholder, withUnit) {
    sel.innerHTML =
      `<option value="">${placeholder}</option>` +
      values
        .map(
          (v) =>
            `<option value="${v}">${v}${withUnit ? " " + withUnit : ""}</option>`
        )
        .join("");
  }
  fill(size, SIZES, "Не выбран");
  fill(height, HEIGHTS, "Не выбран", "см");

  // модели с ценами
  model.innerHTML =
    `<option value="">Выберите модель</option>` +
    PRODUCTS.map(
      (p) =>
        `<option value="${p.id}">${p.name} — ${p.price.toLocaleString("ru-RU")} ₽</option>`
    ).join("");

  // предзаполнение из ?id=
  const params = new URLSearchParams(location.search);
  const pre = params.get("id");
  if (pre && PRODUCTS.some((p) => String(p.id) === pre)) model.value = pre;

  const price = () => {
    const p = PRODUCTS.find((x) => String(x.id) === model.value);
    return p ? p.price : 0;
  };

  const total = () => price() + (custom.checked ? 2000 : 0);

  function fmt(v) {
    return v.toLocaleString("ru-RU") + " ₽";
  }

  function render() {
    sum.textContent = price() ? fmt(total()) : "—";
    const ok = price() > 0;
    tg.href = ok ? tgLink() : "#";
    vk.href = ok ? vkLink() : "#";
    tg.classList.toggle("btn-disabled", !ok);
    vk.classList.toggle("btn-disabled", !ok);
  }

  function orderText() {
    const p = PRODUCTS.find((x) => String(x.id) === model.value);
    const lines = [
      "Заказ KRISTINAYARS",
      p ? `Модель: ${p.name} (арт. ${p.id})` : "",
      size.value ? `Размер: ${size.value}` : "",
      height.value ? `Рост: ${height.value} см` : "",
      name.value.trim() ? `Имя: ${name.value.trim()}` : "",
      contact.value.trim() ? `Контакт: ${contact.value.trim()}` : "",
      city.value.trim() ? `Доставка: ${city.value.trim()}` : "",
      custom.checked ? "Индивидуальный пошив по моим меркам (+2 000 ₽)" : "",
      `Сумма к оплате: ${fmt(total())}`,
    ].filter(Boolean);
    return lines.join("\n");
  }

  function tgLink() {
    return (
      "https://t.me/share/url?url=" +
      encodeURIComponent("https://www.kristinayars.ru/order/") +
      "&text=" +
      encodeURIComponent(orderText())
    );
  }
  function vkLink() {
    return (
      "https://vk.com/share.php?url=" +
      encodeURIComponent("https://www.kristinayars.ru/order/") +
      "&title=" +
      encodeURIComponent(orderText())
    );
  }

  [model, size, height, name, contact, city, custom].forEach((el) => {
    el.addEventListener("input", render);
    el.addEventListener("change", render);
  });
  render();
})();
