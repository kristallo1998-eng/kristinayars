// KRISTINAYARS — иконки в стиле iOS: скруглённый квадрат, градиент, блик, белый знак.
// Инлайн-SVG, чтобы не зависеть от внешних файлов и эмодзи-шрифтов.

const ICON_GLYPHS = {
  phone: `<path fill="#fff" d="M21.6 16.9v2.8a1.9 1.9 0 0 1-2.1 1.9 18.7 18.7 0 0 1-8.2-2.9 18.4 18.4 0 0 1-5.7-5.7 18.7 18.7 0 0 1-2.9-8.2 1.9 1.9 0 0 1 1.9-2h2.8a1.9 1.9 0 0 1 1.9 1.6c.1 1 .4 1.9.7 2.7a1.9 1.9 0 0 1-.4 2l-1.3 1.3a15.1 15.1 0 0 0 5.7 5.7l1.3-1.3a1.9 1.9 0 0 1 2-.4c.8.3 1.7.6 2.7.7a1.9 1.9 0 0 1 1.6 1.9z"/>`,

  mail: `<g fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
      <rect x="3.4" y="5.6" width="17.2" height="12.8" rx="2.4"/>
      <path d="M4.2 7.8 12 12.9l7.8-5.1"/>
    </g>`,

  vk: `<text x="12" y="17.2" text-anchor="middle" font-family="Arial, Helvetica, sans-serif"
      font-size="12.5" font-weight="bold" letter-spacing="-0.6" fill="#fff">VK</text>`,

  telegram: `<path fill="#fff" d="M21.4 4.6 3.1 11.5c-1 .4-1 1.7 0 2.1l4.6 1.4 1.8 5.4c.3.9 1.4 1.1 2 .4l2.4-2.5 4.6 3.3c.8.6 1.9.1 2.1-.9l3.1-14.6c.2-1-.8-1.8-1.3-1.5zM8.6 13.6l8.7-5.9c.4-.3.8-.1.5.2l-7.2 6.5-.3 3-1.7-3.8z"/>`,

  pin: `<path fill="#fff" fill-rule="evenodd" d="M12 3.2a6.3 6.3 0 0 0-6.3 6.3c0 4.6 6.3 11.3 6.3 11.3s6.3-6.7 6.3-11.3A6.3 6.3 0 0 0 12 3.2zm0 8.6a2.4 2.4 0 1 1 0-4.8 2.4 2.4 0 0 1 0 4.8z"/>`,
};

// Цвета как у системных иконок iOS
const ICON_COLORS = {
  phone: ["#5ef07a", "#22a93c"],
  mail: ["#4aa8ff", "#0a6df0"],
  vk: ["#42a5ff", "#0072d6"],
  telegram: ["#5ec8f5", "#1c93d6"],
  pin: ["#6ee87f", "#1d9e46"],
};

// Собирает иконку: градиентная плитка + блик сверху + белый знак
function iosIcon(name) {
  const c = ICON_COLORS[name];
  if (!c) return "";
  return `<svg viewBox="0 0 24 24" aria-hidden="true">
    <defs>
      <linearGradient id="ig-${name}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${c[0]}"/><stop offset="1" stop-color="${c[1]}"/>
      </linearGradient>
      <linearGradient id="is-${name}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#fff" stop-opacity=".3"/>
        <stop offset=".5" stop-color="#fff" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <rect width="24" height="24" rx="6" fill="url(#ig-${name})"/>
    <rect width="24" height="24" rx="6" fill="url(#is-${name})"/>
    ${ICON_GLYPHS[name]}
  </svg>`;
}

// Иконка для блока контактов
function icon(name) {
  return `<span class="ios-icon">${iosIcon(name)}</span>`;
}
