// KRISTINAYARS — мобильное меню для страниц без каталога (гамбургер).
// Повторяет поведение главной страницы: закрывается при скролле,
// при тапе вне меню и при выборе пункта.

(function () {
  var burger = document.getElementById("burger");
  var links = document.querySelector(".nav-links");
  if (!burger || !links) return;
  if (burger.dataset.bound) return; // ui.js уже обработал

  var close = function () { links.classList.remove("open"); burger.setAttribute("aria-expanded", "false"); };

  burger.dataset.bound = "1";
  burger.addEventListener("click", function (e) {
    e.stopPropagation();
    var open = links.classList.toggle("open");
    burger.setAttribute("aria-expanded", String(open));
  });
  links.addEventListener("click", function (e) {
    if (e.target.closest("a")) close();
  });
  document.addEventListener("click", function (e) {
    if (!links.classList.contains("open")) return;
    if (!e.target.closest(".nav")) close();
  });
  window.addEventListener("scroll", close, { passive: true });
})();

// Фильтр подкатегории на страницах коллекций/категорий по URL-параметрам (?q=&label=...)
(function () {
  var params = new URLSearchParams(location.search);
  var q = (params.get('q') || '').trim().toLowerCase();
  var label = (params.get('label') || '').trim();
  var gender = (params.get('gender') || '').trim().toLowerCase(); // f|m
  var cat = (params.get('cat') || '').trim().toLowerCase();
  if (!q && !label && !gender && !cat) return;

  var cards = Array.from(document.querySelectorAll('.pcard'));
  if (!cards.length) return;

  var CAT_NAMES = {
    suits: 'спортивные костюмы',
    hoodies: 'худи и свитшоты',
    pants: 'спортивные штаны',
    outer: 'верхняя одежда',
    classic: 'классика',
    tees: 'футболки',
    acc: 'аксессуары',
    tops: 'топы',
    panties: 'трусы',
    lacc: 'аксессуары'
  };
  function match(card) {
    var name = (card.querySelector('.pcard-name')?.textContent || '').toLowerCase();
    var catText = (card.querySelector('.pcard-cat')?.textContent || '').toLowerCase();
    if (gender === 'm') {
      if (catText.indexOf('мужское') === -1) return false;
    } else if (gender === 'f') {
      if (catText.indexOf('мужское') !== -1 && catText.indexOf('женское') === -1) return false;
    }
    if (cat && cat !== '__none__' && cat !== 'all') {
      var want = CAT_NAMES[cat] || '';
      if (want && catText.indexOf(want) === -1) return false;
      // special: acc vs lacc both map to 'аксессуары' text; distinguish by page/context is hard
      // but lacc items are on lingerie-accessories page, acc on others
    }
    if (!q) return true;
    var parts = q.split('|').map(function(s){return s.trim();}).filter(Boolean);
    return parts.some(function(part){ return name.indexOf(part) !== -1; });
  }

  var shown = 0;
  cards.forEach(function (card) {
    var ok = match(card);
    card.style.display = ok ? '' : 'none';
    if (ok) shown++;
  });

  document.querySelectorAll('.seo-grid, .grid').forEach(function (grid) {
    var visible = Array.from(grid.querySelectorAll('.pcard')).some(function(c){ return c.style.display !== 'none'; });
    grid.style.display = visible ? '' : 'none';
    var prev = grid.previousElementSibling;
    if (prev && prev.classList && prev.classList.contains('post-h2')) prev.style.display = visible ? '' : 'none';
  });

  if (label) {
    var h1 = document.querySelector('h1');
    if (h1) h1.textContent = label;
    var crumb = document.querySelector('.crumbs-now');
    if (crumb) crumb.textContent = label;
    document.title = label + ' | KRISTINAYARS';
    var md = document.querySelector('meta[name=\"description\"]');
    if (md) md.setAttribute('content', label + ' — купить в Санкт-Петербурге. KRISTINAYARS.');
  }

  var count = document.getElementById('count') || document.querySelector('.catalog-count');
  if (count) count.textContent = 'Найдено: ' + shown;

  // show empty message when nothing matches
  if (shown === 0) {
    var main = document.querySelector('main.pdp-main') || document.querySelector('main');
    if (main && !main.querySelector('.subcat-empty')) {
      var p = document.createElement('p');
      p.className = 'about-text subcat-empty';
      p.textContent = 'Тут пока ничего нет, но скоро появится.';
      // insert after h1
      var h1 = main.querySelector('h1');
      if (h1 && h1.nextSibling) h1.parentNode.insertBefore(p, h1.nextSibling);
      else main.appendChild(p);
    }
  }
})();

