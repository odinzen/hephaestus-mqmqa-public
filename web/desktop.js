/* Desktop layout (desktop.css): a sidebar of tools, one tool shown at a time, its explanations in
 * a help panel that the ? button opens and closes, and a status bar. Runs last, after every card
 * and the first-time guide exist, and only when the page head marked html.desktop. Nodes are
 * moved, never copied, so every calculator keeps its own elements and listeners. */
(function(){
  const root = document.documentElement;
  if (!root.classList.contains('desktop')) return;
  const $ = id => document.getElementById(id);
  const make = (tag, id, cls) => { const e = document.createElement(tag); if (id) e.id = id; if (cls) e.className = cls; return e; };

  const VIEWS = [
    { group: 'Database' },
    { key: 'db', label: 'Load a database', cards: ['loadcard', 'syscard', 'pairscard'] },
    { group: 'Calculate' },
    { key: 'eq', label: 'Equilibrium', cards: ['meltcard'], needsDb: true },
    { key: 'pd', label: 'Binary diagram', cards: ['pdcard'], needsDb: true },
    { key: 'live', label: 'Live ternary', cards: ['livecard'] },
    { key: 'v3', label: '3D phase space', cards: ['vis3dcard'] },
    { key: 'gas', label: 'Gas equilibrium', cards: ['gascard'] },
    { key: 'sg', label: 'Melt and gas', cards: ['slaggascard'] },
    { group: 'Assessed maps' },
    { key: 'maps', label: 'Ternary maps', cards: ['terncard', 'crystcard'] },
    { group: 'Your data' },
    { key: 'bld', label: 'Diagram builder', cards: ['buildercard'] },
    { key: 'xtdb', label: 'XTDB diagrams', cards: ['xtdbcard'] },
    { key: 'req', label: 'Request a database', cards: ['litcard'] },
    { spacer: true },
    { key: 'refs', label: 'References', cards: ['refcard'] },
    { key: 'about', label: 'About', cards: [], footer: true },
  ];
  const views = VIEWS.filter(v => v.key);

  const wrap = document.querySelector('.wrap'), header = wrap.querySelector('header.hero');
  const h1 = header.querySelector('h1');
  if (h1) h1.textContent = 'hephaestus-mqmqa';
  const nav = make('nav', 'dk-nav'), main = make('main', 'dk-main'), help = make('aside', 'dk-help'),
        status = make('div', 'dk-status');
  [...wrap.children].forEach(c => { if (c !== header) main.appendChild(c); });
  wrap.append(nav, main, help, status);
  const footer = main.querySelector(':scope > footer');

  const empty = make('div', 'dk-empty', 'card');
  empty.innerHTML = '<p style="margin:0 0 .8rem">This tool works on a loaded database.</p>'
    + '<button type="button" class="seg-btn on" style="padding:.35rem .8rem">Load a database</button>';
  empty.hidden = true;
  main.prepend(empty);
  empty.classList.add('dk-on');
  empty.querySelector('button').addEventListener('click', () => show('db'));

  // help: each tool's guide steps and explanatory paragraphs move into its own panel section
  const HELP_SEL = ':scope > .guide-steps, :scope > p.tern-note, :scope > div.tern-note, '
    + ':scope > .bld-caution:not([id]), :scope > p.muted, :scope > div.muted:not([id])';
  const helpOf = {};
  views.forEach(v => {
    const sec = make('section', null, 'dk-helpsec');
    const h = make('h3'); h.textContent = v.label; sec.appendChild(h);
    v.cards.forEach(id => { const c = $(id); if (c) c.querySelectorAll(HELP_SEL).forEach(n => sec.appendChild(n)); });
    if (sec.children.length === 1) {
      const p = make('p'); p.className = 'muted';
      p.textContent = 'No notes for this tool. Hover a control to see what it does.';
      sec.appendChild(p);
    }
    help.appendChild(sec); helpOf[v.key] = sec;
  });

  // sidebar
  const btnOf = {};
  let n = 0;
  VIEWS.forEach(v => {
    if (v.group) { const g = make('div', null, 'dk-group'); g.textContent = v.group; nav.appendChild(g); return; }
    if (v.spacer) { nav.appendChild(make('div', null, 'dk-spacer')); return; }
    const b = make('button', null, 'dk-item'); b.type = 'button';
    b.textContent = v.label;
    if (++n <= 9) { const k = make('kbd'); k.textContent = 'Ctrl+' + n; b.appendChild(k); v.hot = n; }
    b.addEventListener('click', () => show(v.key));
    nav.appendChild(b); btnOf[v.key] = b;
  });

  const results = $('results');
  let current = null;
  function show(key) {
    const v = views.find(x => x.key === key) || views[0];
    current = v.key;
    main.querySelectorAll('.card.dk-on, footer.dk-on').forEach(c => { if (c !== empty) c.classList.remove('dk-on'); });
    v.cards.forEach(id => { const c = $(id); if (c) c.classList.add('dk-on'); });
    if (footer) footer.classList.toggle('dk-on', !!v.footer);
    const inResults = v.cards.some(id => results && results.contains($(id)));
    if (results) results.classList.toggle('dk-has', inResults);
    empty.hidden = !(v.needsDb && results && results.classList.contains('hidden'));
    Object.entries(btnOf).forEach(([k, b]) => b.classList.toggle('on', k === v.key));
    Object.entries(helpOf).forEach(([k, s]) => s.classList.toggle('on', k === v.key));
    viewLab.textContent = v.label;
    main.scrollTop = 0;
    try { localStorage.setItem('hmqmqa-dk-view', v.key); } catch (e) { /* storage off */ }
    // diagrams size themselves from their card, which was hidden until now
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  }

  // a tool that a database just made available stops showing the "load a database" note
  if (results) new MutationObserver(() => { if (current) {
    const v = views.find(x => x.key === current);
    empty.hidden = !(v.needsDb && results.classList.contains('hidden'));
  } }).observe(results, { attributes: true, attributeFilter: ['class'] });

  // code that scrolls to a card (the database menu, an .xtdb file loaded in section 1) opens its tool
  const scrollTo = Element.prototype.scrollIntoView;
  Element.prototype.scrollIntoView = function (...args) {
    const card = this.closest && this.closest('.card, footer');
    const v = card && views.find(x => x.cards.includes(card.id));
    if (v && v.key !== current) show(v.key);
    return scrollTo.apply(this, args);
  };

  // status bar: the tool on view and the database line from section 1
  const viewLab = make('span'), dbLab = make('span', null, 'dk-db');
  status.append(viewLab, dbLab);
  const loadmsg = $('loadmsg');
  const syncDb = () => { dbLab.textContent = loadmsg ? loadmsg.textContent : ''; };
  if (loadmsg) new MutationObserver(syncDb).observe(loadmsg, { childList: true, characterData: true, subtree: true });
  syncDb();

  document.addEventListener('keydown', e => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey) return;
    const v = views.find(x => String(x.hot) === e.key);
    if (v) { e.preventDefault(); show(v.key); }
  });

  let start = 'db';
  try { start = localStorage.getItem('hmqmqa-dk-view') || 'db'; } catch (e) { /* storage off */ }
  show(start);
})();
