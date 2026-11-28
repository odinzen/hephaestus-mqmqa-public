/* One tooltip for the page, drawn in the page's own colours. An element's title (which the
 * browser would otherwise show in its own white box) or data-tip shows on hover; data-guide
 * text shows only while the first-time guide is on (body.guide-on). Keyboard focus shows it
 * too. On a touch screen a tap only acts, and pressing and holding shows the text without
 * acting, the way phones show a button's label. Form fields get no tip there, since holding is
 * how text is selected and a slider dragged. Menu buttons (aria-haspopup) get no tip: their
 * menus explain each choice. */
(function () {
  const HOLD_MS = 450;
  const css = document.createElement('style');
  css.textContent = '#page-tip { position:fixed; z-index:60; max-width:19rem; padding:.5rem .65rem;'
    + ' border-radius:8px; background:var(--card); color:var(--ink); border:1px solid var(--brand);'
    + ' box-shadow:0 6px 18px var(--shadow); font-size:var(--fs-xs, .8rem); line-height:1.4;'
    + ' text-align:left; white-space:normal; pointer-events:none; display:none; }'
    + ' @media (hover: none) { [data-tip], [data-guide], [title] {'
    + ' -webkit-touch-callout:none; -webkit-user-select:none; user-select:none; } }';
  document.head.appendChild(css);
  const tip = document.createElement('div');
  tip.id = 'page-tip';
  tip.setAttribute('role', 'tooltip');
  let hideTimer = 0, holdTimer = 0, owner = null, held = false, start = null;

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
  const isField = el => /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) && el.type !== 'file';
  function hide() {
    tip.style.display = 'none';
    if (owner) owner.removeAttribute('aria-describedby');
    owner = null;
    clearTimeout(hideTimer);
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

  // mouse: hover shows; a click hides, and the control stays quiet until the mouse leaves it
  // (a button that relabels itself on click would otherwise count as being entered again)
  let quiet = null;
  document.addEventListener('pointerover', e => {
    if (e.pointerType !== 'mouse') return;
    const el = target(e.target);
    if (el && el === quiet) return;
    quiet = null;
    show(el);
  });
  // touch: a tap acts; holding shows the text and swallows the click that would follow
  document.addEventListener('pointerdown', e => {
    hide();
    clearTimeout(holdTimer);
    held = false;
    if (e.pointerType === 'mouse') { quiet = target(e.target); return; }
    const el = target(e.target);
    if (!el || isField(el)) return;
    start = [e.clientX, e.clientY];
    holdTimer = setTimeout(() => {
      held = true;
      show(el);
      hideTimer = setTimeout(hide, 4000);
    }, HOLD_MS);
  });
  const cancelHold = () => clearTimeout(holdTimer);
  document.addEventListener('pointerup', cancelHold);
  document.addEventListener('pointercancel', cancelHold);
  document.addEventListener('pointermove', e => {       // a finger that moves is scrolling
    if (start && Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 10) cancelHold();
  });
  document.addEventListener('click', e => {
    if (!held) return;
    held = false;
    e.preventDefault();
    e.stopPropagation();
  }, true);
  document.addEventListener('contextmenu', e => { if (held) e.preventDefault(); }, true);
  // keyboard: a control reached with Tab shows its text
  document.addEventListener('focusin', e => {
    if (e.target.matches && e.target.matches(':focus-visible')) show(target(e.target));
  });
  document.addEventListener('focusout', hide);
  document.addEventListener('scroll', hide, true);
  window.pageTip = { hide };
})();
