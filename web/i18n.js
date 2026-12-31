/* Interface language. Every language is one table in i18n/ (en.js is the source the others
 * translate), which registers itself with HI18N.add. Text written in the page carries data-i18n
 * (plain text), data-i18n-html (markup from the table) or data-i18n-attr ("title:key;aria-label:key")
 * and is filled by HI18N.apply; text built in script asks HI18N.t(key, vars). The choice is kept in
 * this browser; a first visit follows the browser's own language when there is a table for it.
 * Numbers are never localized: data and exports keep the decimal point in every language.
 * Loaded in the page head, before the tables, so the page stays hidden until it is translated.
 * Another language is one more table: copy fr.js, translate every value (engine messages and library catalogue text too),
 * and load it beside the others in index.html and library.html; tests/test_web_i18n.py checks it.
 * A table may name a regional variant for the page's lang attribute (fr is written for Canada and
 * marks the page fr-CA) while its code stays the plain language, so any fr-* browser finds it. */
(function () {
  const KEY = 'hmqmqa-lang', tables = {}, order = [];
  // plural category of a count; French counts 0 and 1 as singular
  const PLURAL = { fr: n => (Math.abs(n) < 2 ? 'one' : 'other') };
  const plural = n => (PLURAL[lang] || (k => (k === 1 ? 'one' : 'other')))(n);

  let lang = '';
  try { lang = localStorage.getItem(KEY) || ''; } catch (e) { /* storage off */ }
  if (!lang) {
    const b = (navigator.languages && navigator.languages[0]) || navigator.language || 'en';
    lang = String(b).toLowerCase().slice(0, 2);
  }
  const root = document.documentElement;
  root.lang = lang;
  // hidden until apply() has run, so a French or German visit never shows the English first
  let shown = lang === 'en';
  const show = () => { if (!shown) { shown = true; root.style.visibility = ''; } };
  if (!shown) { root.style.visibility = 'hidden'; setTimeout(show, 3000); }

  function resolve() { if (!tables[lang]) lang = 'en'; return lang; }

  function t(key, vars) {
    resolve();
    let s = tables[lang] && tables[lang].strings[key];
    if (s == null && tables.en) s = tables.en.strings[key];
    if (s == null) { console.error('i18n: no string "' + key + '"'); return key; }
    return vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m)) : s;
  }

  window.HI18N = {
    add(code, name, strings, tag) { if (!tables[code]) order.push(code); tables[code] = { name, strings, tag: tag || code }; },
    get lang() { return resolve(); },
    languages: () => order.map(code => ({ code, name: tables[code].name, tag: tables[code].tag })),
    // whether the current language has its own text for key (engine messages have no English entry)
    has: key => !!(tables[resolve()] && key in tables[lang].strings),
    t,
    // a count with its noun: the table holds key.one and key.other, each with {n}
    tn: (key, n, vars) => t(key + '.' + plural(n), Object.assign({ n }, vars)),
    // a phase name for display: the generic liquid is translated, database phase names are not
    phase: name => (/^liquid$/i.test(String(name)) ? t('phase.liquid') : name),
    apply(node) {
      node = node || document;
      resolve();
      root.lang = tables[lang] ? tables[lang].tag : lang;
      node.querySelectorAll('[data-i18n-html]').forEach(el => { el.innerHTML = t(el.dataset.i18nHtml); });
      node.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
      node.querySelectorAll('[data-i18n-attr]').forEach(el => el.dataset.i18nAttr.split(';').forEach(p => {
        const i = p.indexOf(':');
        if (i > 0) el.setAttribute(p.slice(0, i).trim(), t(p.slice(i + 1).trim()));
      }));
      show();
    },
    // A new language reloads the page, so every message, menu and drawn figure is rebuilt in it.
    // Listeners of 'hmqmqa-lang' save what they can bring back (sessionStorage) before the reload.
    set(code) {
      if (!tables[code] || code === resolve()) return;
      try { localStorage.setItem(KEY, code); } catch (e) { /* storage off: this visit only */ }
      window.dispatchEvent(new Event('hmqmqa-lang'));
      location.reload();
    },
  };
  // a language chosen in another window of this site (the library, a second tab) applies here too
  window.addEventListener('storage', e => {
    if (e.key === KEY && e.newValue && e.newValue !== lang && tables[e.newValue]) {
      window.dispatchEvent(new Event('hmqmqa-lang'));
      location.reload();
    }
  });
})();
