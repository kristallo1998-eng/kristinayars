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

  // Desktop/mobile catalog dropdown toggle (pages without app.js)
  var catToggle = document.getElementById('nav-catalog-toggle');
  if (catToggle && !catToggle.dataset.bound) {
    catToggle.dataset.bound = '1';
    catToggle.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      var item = catToggle.closest('.nav-item-catalog');
      if (!item) return;
      var open = item.classList.toggle('open');
      catToggle.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('click', function(e){
      var item = catToggle.closest('.nav-item-catalog');
      if (!item || !item.classList.contains('open')) return;
      if (!e.target.closest('.nav-item-catalog')) {
        item.classList.remove('open');
        catToggle.setAttribute('aria-expanded','false');
      }
    });
  }
  document.querySelectorAll('.nav-sub-toggle').forEach(function(btn){
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      var group = btn.closest('.nav-subgroup');
      if (!group) return;
      var isOpen = group.classList.contains('open');
      var parent = group.parentElement;
      if (parent) {
        parent.querySelectorAll(':scope > .nav-subgroup.open').forEach(function(g){
          if (g === group) return;
          g.classList.remove('open');
          var tgl = g.querySelector(':scope > .nav-sub-toggle');
          if (tgl) tgl.setAttribute('aria-expanded','false');
          g.querySelectorAll('.nav-subgroup.open').forEach(function(inner){
            inner.classList.remove('open');
            var it = inner.querySelector(':scope > .nav-sub-toggle');
            if (it) it.setAttribute('aria-expanded','false');
          });
        });
      }
      group.classList.toggle('open', !isOpen);
      btn.setAttribute('aria-expanded', String(!isOpen));
    });
  });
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


// 18+ gate for lingerie pages
(function(){
  var AGE_KEY='ky_age_ok';
  function isAgeOk(){ try { return localStorage.getItem(AGE_KEY)==='1'; } catch(e){ return false; } }
  function setAgeOk(){ try { localStorage.setItem(AGE_KEY,'1'); } catch(e){} }
  var path = (location.pathname||'').toLowerCase();
  var isLingerie = path.indexOf('lingerie') !== -1;
  if (!isLingerie || isAgeOk()) return;
  if (!document.getElementById('age-gate-style')) {
    var st=document.createElement('style'); st.id='age-gate-style';
    st.textContent='.age-window{width:min(560px,100%);padding:34px 32px 28px;background:rgba(46,45,43,.96);border:1px solid rgba(216,208,189,.22);box-shadow:0 24px 70px rgba(0,0,0,.45);color:var(--cream);text-align:center}.age-eyebrow{font-size:11px;letter-spacing:.22em;text-transform:uppercase;color:var(--muted);margin-bottom:14px}.age-title{margin:0 0 14px;font-size:30px;line-height:1.2;font-weight:500;color:var(--cream);letter-spacing:.01em}.age-text{margin:0;color:var(--muted);font-size:15px;line-height:1.75}.age-text a{color:var(--beige)}.age-actions{display:flex;gap:12px;justify-content:center;margin-top:24px;flex-wrap:wrap}.age-actions .btn{min-width:170px}@media (max-width:760px){.age-window{padding:28px 20px 22px}.age-title{font-size:26px}.age-actions .btn{width:100%;min-width:0}}';
    document.head.appendChild(st);
  }
  var modal = document.getElementById('age-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id='age-modal'; modal.className='age-modal'; modal.setAttribute('aria-hidden','false');
    modal.innerHTML = '<div class="age-window" role="dialog" aria-modal="true" aria-label="Подтверждение возраста">'
      + '<p class="age-eyebrow">18+</p>'
      + '<h2 class="age-title">Раздел для взрослых</h2>'
      + '<p class="age-text">В разделе «Нижнее бельё» представлены модели интимного характера. Пожалуйста, подтвердите, что вам уже исполнилось 18 лет.</p>'
      + '<div class="age-actions">'
      + '<button type="button" class="btn" id="age-yes">Мне есть 18</button>'
      + '<button type="button" class="btn btn-outline" id="age-no">Мне нет 18</button>'
      + '</div></div>';
    document.body.appendChild(modal);
  }
  modal.hidden = false; modal.style.display='flex';
  document.body.style.overflow='hidden';
  function close(allow){
    modal.hidden=true; modal.style.display='none'; document.body.style.overflow='';
    if(allow){ setAgeOk(); }
    else { if (history.length>1) history.back(); else location.href='/'; }
  }
  var yes=document.getElementById('age-yes'); var no=document.getElementById('age-no');
  if(yes) yes.onclick=function(){ close(true); };
  if(no) no.onclick=function(){ close(false); };
  modal.addEventListener('click', function(e){ if(e.target===modal) close(false); });
  document.addEventListener('keydown', function(e){ if(e.key==='Escape' && !modal.hidden) close(false); });
})();
