/* Спільні дані та лайтбокс для всіх варіантів дизайну (без jQuery). */
(function () {
  // Корінь сайту рахуємо від розташування цього скрипта (redesign/assets/ → ../../).
  const ROOT = new URL('../../', document.currentScript.src).href;
  const IMG = ROOT + 'img/origin/';
  const PORTRAIT = {
    wedding: [5, 6, 8], lovestory: [4, 6], family: [1, 2, 3, 5],
    pregnancy: [1, 2, 3, 5, 6]
  };
  const ALL_CATS = [
    { id: 'wedding', name: 'Весілля' },
    { id: 'lovestory', name: 'Love Story' },
    { id: 'family', name: 'Сімейні' },
    { id: 'pregnancy', name: 'В очікуванні дива' },
    { id: 'other', name: 'Інше' }
  ];
  const catName = id => (ALL_CATS.find(c => c.id === id) || ALL_CATS[4]).name;
  const LOCAL = ALL_CATS.slice(0, 4).flatMap(c =>
    Array.from({ length: 9 }, (_, i) => ({
      cat: c.id,
      catName: c.name,
      full: IMG + c.id + (i + 1) + '.jpg',
      thumb: IMG + c.id + (i + 1) + 'min.jpg',
      tall: PORTRAIT[c.id].includes(i + 1)
    }))
  );

  // Фото з Instagram (data/instagram.json оновлює GitHub Action). Якщо файлу
  // немає або він порожній — показуємо локальні фото з img/origin.
  const PG = window.PG = { CATS: [], PHOTOS: [], source: 'local', INSTAGRAM: 'https://www.instagram.com/natali_olenchuk/' };
  PG.ready = fetch(ROOT + 'data/instagram.json', { cache: 'no-cache' })
    .then(r => (r.ok ? r.json() : null))
    .catch(() => null)
    .then(json => {
      const ig = (json && json.photos) || [];
      PG.PHOTOS = ig.length
        ? ig.map(p => ({
            cat: p.cat, catName: catName(p.cat),
            full: ROOT + p.src, thumb: ROOT + p.src,
            tall: p.h > p.w * 1.1, permalink: p.permalink, caption: p.caption
          }))
        : LOCAL;
      PG.source = ig.length ? 'instagram' : 'local';
      PG.CATS = ALL_CATS.filter(c => PG.PHOTOS.some(p => p.cat === c.id));
      return PG;
    });
  const PACKAGES = [
    { name: 'Базовий', price: 200, hours: 5, items: ['5 годин зйомки', '200 фото з обробкою', 'Диск з індивідуальним оформленням', '−50% на передвесільну зйомку'] },
    { name: 'Стандарт', price: 300, hours: 9, featured: true, items: ['9 годин зйомки', 'Усі фото з обробкою', 'Диск з індивідуальним оформленням', 'Фотокнига 20×30 у подарунок'] },
    { name: 'Преміум', price: 400, hours: 12, items: ['12 годин зйомки', 'Усі фото з обробкою', 'Диск з індивідуальним оформленням', 'Високоякісна фотокнига'] }
  ];

  /* ---------- Лайтбокс ---------- */
  let list = [], idx = 0, box, img, cap;
  function build() {
    box = document.createElement('div');
    box.className = 'lb';
    box.innerHTML =
      '<button class="lb-x" aria-label="Закрити">×</button>' +
      '<button class="lb-prev" aria-label="Попереднє">‹</button>' +
      '<figure><img alt=""><figcaption></figcaption></figure>' +
      '<button class="lb-next" aria-label="Наступне">›</button>';
    document.body.appendChild(box);
    img = box.querySelector('img');
    cap = box.querySelector('figcaption');
    box.addEventListener('click', e => {
      if (e.target.closest('.lb-prev')) return step(-1);
      if (e.target.closest('.lb-next')) return step(1);
      if (e.target === box || e.target.closest('.lb-x')) close();
    });
    document.addEventListener('keydown', e => {
      if (!box.classList.contains('open')) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowRight') step(1);
      if (e.key === 'ArrowLeft') step(-1);
    });
    let x0 = null;
    box.addEventListener('touchstart', e => (x0 = e.touches[0].clientX), { passive: true });
    box.addEventListener('touchend', e => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) step(dx < 0 ? 1 : -1);
      x0 = null;
    });
  }
  function show() {
    const p = list[idx];
    img.src = p.full;
    cap.textContent = p.catName + ' · ' + (idx + 1) + ' / ' + list.length;
    if (p.permalink) {
      const a = document.createElement('a');
      a.href = p.permalink; a.target = '_blank'; a.rel = 'noopener';
      a.textContent = ' · дивитись в Instagram ↗';
      a.style.color = 'inherit';
      cap.appendChild(a);
    }
  }
  function step(d) { idx = (idx + d + list.length) % list.length; show(); }
  function open(l, i) {
    if (!box) build();
    list = l; idx = i; show();
    box.classList.add('open');
    document.documentElement.style.overflow = 'hidden';
  }
  function close() {
    box.classList.remove('open');
    document.documentElement.style.overflow = '';
  }

  /* ---------- Появa елементів при прокрутці ---------- */
  function reveal(sel) {
    if (window !== window.top) { // у мініатюрі на сторінці вибору — показати все одразу
      document.querySelectorAll(sel).forEach(el => el.classList.add('in'));
      return;
    }
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    }), { threshold: 0.12 });
    document.querySelectorAll(sel).forEach(el => io.observe(el));
  }

  Object.assign(PG, { PACKAGES, open, reveal });
})();
