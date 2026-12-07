// Shared behaviour for the three Bureau Brandeis Paris prototypes.
(() => {
  const root = document.documentElement;

  // ---- language (FR default, EN via ?lang=en or the switch; remembered) ----
  const qs = new URLSearchParams(location.search).get('lang');
  const setLang = (l) => {
    root.dataset.lang = l;
    root.lang = l;
    localStorage.setItem('bb-lang', l);
    document.querySelectorAll('.lang button').forEach(b => b.classList.toggle('on', b.dataset.set === l));
  };
  // a page can force its language with <html data-default="en"> (the proposals hub)
  setLang(qs || root.dataset.default || localStorage.getItem('bb-lang') || 'fr');
  // ?shot=1: final state for screenshots (no motion, no prototype ribbon)
  if (new URLSearchParams(location.search).has('shot')) root.classList.add('shot');
  document.addEventListener('click', e => {
    const b = e.target.closest('.lang button');
    if (b) setLang(b.dataset.set);
  });

  // ---- reveal on scroll ----
  const io = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      en.target.classList.add('in');
      if (en.target.dataset.count !== undefined) count(en.target);
      io.unobserve(en.target);
    });
  }, { threshold: 0.18 });
  document.querySelectorAll('.rv,.lines,[data-count],[data-io]').forEach(el => io.observe(el));
  // .draw is clipped to zero width, so watch its parent instead
  const dio = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      en.target.querySelectorAll(':scope > .draw').forEach(d => d.classList.add('in'));
      dio.unobserve(en.target);
    });
  }, { threshold: 0.25 });
  new Set([...document.querySelectorAll('.draw')].map(d => d.parentElement)).forEach(p => dio.observe(p));

  // ---- animated counters ----
  function count(el) {
    const to = +el.dataset.count, from = +(el.dataset.from || 0), dur = 1600, t0 = performance.now();
    if (root.classList.contains('shot')) { el.textContent = to; return; }
    const step = t => {
      const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(from + (to - from) * e);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  // ---- magnetic buttons ----
  document.querySelectorAll('[data-magnet]').forEach(el => {
    el.addEventListener('pointermove', e => {
      const r = el.getBoundingClientRect();
      el.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * .25}px,${(e.clientY - r.top - r.height / 2) * .35}px)`;
    });
    el.addEventListener('pointerleave', () => (el.style.transform = ''));
  });

  // expose a scroll-progress helper for pinned sections
  window.bbProgress = (el) => {
    const r = el.getBoundingClientRect();
    const total = r.height - innerHeight;
    return Math.min(1, Math.max(0, -r.top / (total || 1)));
  };
})();
