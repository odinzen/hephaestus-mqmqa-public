/* One tooltip for the page, drawn in the page's own colours. An element's title (which the
 * browser would otherwise show in its own white box) or data-tip shows on hover; data-guide
 * text shows only while the first-time guide is on (body.guide-on). Nothing hovers on a touch
 * screen, so there a tap shows the text for a few seconds. Menu buttons (aria-haspopup) get no
 * tip: their menus explain each choice. */
(function () {
  const css = document.createElement('style');
  css.textContent = '#page-tip { position:fixed; z-index:60; max-width:19rem; padding:.5rem .65rem;'
    + ' border-radius:8px; background:var(--card); color:var(--ink); border:1px solid var(--brand);'
    + ' box-shadow:0 6px 18px var(--shadow); font-size:var(--fs-xs, .8rem); line-height:1.4;'
    + ' text-align:left; white-space:normal; pointer-events:none; display:none; }';
  document.head.appendChild(css);
  const tip = document.createElement('div');
  tip.id = 'page-tip';
  tip.setAttribute('role', 'tooltip');
  let timer = 0, owner = null;

  function textOf(el) {
    if (el.hasAttribute('title')) {           // keep the browser from drawing its own box
      if (el.title) el.dataset.tip = el.title;
      el.removeAttribute('title');
    }
    if (el.dataset.tip) return el.dataset.tip;
    if (el.dataset.guide && document.body.classList.contains('guide-on')) return el.dataset.guide;
    return '';
  }
  function target(node) {
    const el = node && node.closest && node.closest('[title],[data-tip],[data-guide]');
    return el && !el.hasAttribute('aria-haspopup') ? el : null;
  }
  function hide() {
    tip.style.display = 'none';
    if (owner) owner.removeAttribute('aria-describedby');
    owner = null;
    clearTimeout(timer);
  }
  function show(el) {
    const text = el ? textOf(el) : '';
    if (!text) return hide();
    if (!tip.isConnected) document.body.appendChild(tip);
    tip.textContent = text;
    tip.style.display = 'block';
    const r = el.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.min(Math.max(8, r.left), window.innerWidth - w - 8) + 'px';
    tip.style.top = (r.bottom + 8 + h <= window.innerHeight ? r.bottom + 8 : Math.max(8, r.top - h - 8)) + 'px';
    owner = el;
    el.setAttribute('aria-describedby', 'page-tip');
  }

  document.addEventListener('pointerover', e => { if (e.pointerType === 'mouse') show(target(e.target)); });
  document.addEventListener('pointerdown', e => {
    if (e.pointerType === 'mouse') return hide();
    const el = target(e.target);
    show(el);
    clearTimeout(timer);
    if (el) timer = setTimeout(hide, 4000);
  });
  document.addEventListener('focusin', e => show(target(e.target)));
  document.addEventListener('focusout', hide);
  document.addEventListener('scroll', hide, true);
  window.pageTip = { hide };
})();
