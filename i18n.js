/* Interface language. The text of every language is a Project Fluent file in i18n/ (en.ftl is the
 * source the others translate), formatted with Fluent's library (vendor/fluent, loaded just before
 * this file). Each .ftl reaches the page as i18n/<lang>.ftl.js, written by scripts/build_i18n.py,
 * which registers it with HI18N.addFtl. Text written in the page carries data-i18n (plain text),
 * data-i18n-html (markup from the language file) or data-i18n-attr ("title:key;aria-label:key")
 * and is filled by HI18N.apply; text built in script asks HI18N.t(key, vars). A key such as pd.endA
 * is the Fluent id pd__endA. The choice is kept in this browser; a first visit follows the
 * browser's own language when there is a file for it. A language file names a regional variant
 * for the page's lang attribute (meta__tag, fr-CA for the French) while its code stays the plain
 * language, so any fr-* browser finds it.
 * Numbers are never localized: data and exports keep the decimal point in every language.
 * Loaded in the page head, before the language files, so the page stays hidden until it is
 * translated. Another language is one more file: copy fr.ftl, translate every message, run
 * scripts/build_i18n.py and load the .ftl.js beside the others in index.html and library.html;
 * tests/test_web_i18n.py checks it. */
(function () {
  const KEY = 'hmqmqa-lang', langs = {}, order = [];
  const { FluentBundle, FluentResource, FluentNumber } = window.FluentBundle;

  // Fluent would write a number the way the locale does (1 234,5); the page shows it as JavaScript
  // writes it, in every language, while the value still picks the plural form.
  class Plain extends FluentNumber {
    constructor(value, shown) { super(value); this.shown = shown; }
    toString() { return this.shown; }
  }
  const fid = key => key.replace(/\./g, '__');
  const arg = v => (typeof v === 'number' ? new Plain(v, String(v)) : typeof v === 'string' ? v : String(v));
  const args = vars => (vars ? Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, arg(v)])) : null);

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

  function resolve() { if (!langs[lang]) lang = 'en'; return lang; }

  // the text of id in one language, or null when that language lacks it
  function format(code, id, a) {
    const L = langs[code], msg = L && L.bundle.getMessage(id);
    if (!msg || msg.value == null) return null;
    const errors = [];
    const s = L.bundle.formatPattern(msg.value, a, errors);
    // a variable the caller did not pass stays visible as {name}
    return errors.length ? s.replace(/\{\$(\w+)\}/g, '{$1}') : s;
  }

  function byId(id, a) {
    resolve();
    let s = format(lang, id, a);
    if (s == null) s = format('en', id, a);
    if (s == null) { console.error('i18n: no string "' + id + '"'); return id.replace(/__/g, '.'); }
    return s;
  }

  const t = (key, vars) => byId(fid(key), args(vars));

  window.HI18N = {
    addFtl(code, source) {
      const tag = (/^meta__tag = (\S+)$/m.exec(source) || [, code])[1];
      const bundle = new FluentBundle(tag, { useIsolating: false });
      const errors = bundle.addResource(new FluentResource(source));
      if (errors.length) console.error('i18n: ' + code + '.ftl', errors);
      if (!langs[code]) order.push(code);
      langs[code] = { bundle, source, tag, name: code };
      langs[code].name = format(code, 'meta__name', null) || code;
    },
    get lang() { return resolve(); },
    languages: () => order.map(code => ({ code, name: langs[code].name, tag: langs[code].tag })),
    // whether the current language has its own text for key (engine and catalogue text fall back
    // to the English the engine or the catalogue wrote)
    has: key => !!(langs[resolve()] && langs[lang].bundle.hasMessage(fid(key))),
    t,
    // a count with its noun: the message picks its wording from $n by the language's plural rules
    tn: (key, n, vars) => {
      const a = args(Object.assign({ n }, vars));
      a.n = new Plain(Number(n), String(vars && 'n' in vars ? vars.n : n));
      return byId(fid(key), a);
    },
    // a phase name for display: the generic liquid is translated, database phase names are not
    phase: name => (/^liquid$/i.test(String(name)) ? t('phase.liquid') : name),
    apply(node) {
      node = node || document;
      resolve();
      root.lang = langs[lang] ? langs[lang].tag : lang;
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
      if (!langs[code] || code === resolve()) return;
      try { localStorage.setItem(KEY, code); } catch (e) { /* storage off: this visit only */ }
      window.dispatchEvent(new Event('hmqmqa-lang'));
      location.reload();
    },
  };

  // Engine messages and catalogue text are written in English where they come from (the C engine,
  // the catalogue files). en.ftl holds those English texts under eng__* and cat__* ids, and each
  // becomes a pattern: its fixed text literally, each variable by the kind its name gives. A text
  // that matches shows the current language's message for that id; one that matches nothing is
  // shown as written. The patterns are tried in the order en.ftl lists them (longest fixed text
  // first, as the builders write it).
  const NUM = '(-?(?:\\d+(?:\\.\\d*)?|\\.\\d+)(?:[eE][-+]?\\d+)?|-?inf|nan)';
  const KIND = { text: '([\\s\\S]*?)', num: NUM, int: '(-?\\d+)', uint: '(\\d+)', char: '(.)' };
  const literal = s => s.replace(/[.*+?^${}()|[\]\\\/-]/g, '\\$&');
  const patterns = {};
  function rows(prefix) {
    if (patterns[prefix]) return patterns[prefix];
    const en = langs.en, out = [], MARK = '\u0000';
    for (const m of en.source.matchAll(new RegExp('^(' + prefix + '__\\w+) = (.*)$', 'gm'))) {
      const names = [...m[2].matchAll(/\{ \$(\w+) \}/g)].map(x => x[1]);
      const text = format('en', m[1], Object.fromEntries(names.map(n => [n, MARK + n + MARK])));
      const rx = text.split(MARK).map((p, i) => (i % 2 ? KIND[p.replace(/\d+$/, '')] : literal(p))).join('');
      out.push({ id: m[1], names, rx: new RegExp('^' + rx + '$') });
    }
    return (patterns[prefix] = out);
  }
  function match(prefix, s, each) {
    for (const { id, names, rx } of rows(prefix)) {
      const m = rx.exec(s);
      if (!m || !langs[lang].bundle.hasMessage(id)) continue;
      return byId(id, Object.fromEntries(names.map((n, i) => [n, each(m[i + 1])])));
    }
    return null;
  }

  function engineMsg(s) {
    if (s == null || resolve() === 'en') return s;
    s = String(s);
    // an engine phrase inside a message ({ $text1 }) is translated too
    const done = match('eng', s, engineMsg);
    if (done != null) return done;
    // notes joined with "; " are translated part by part
    if (s.includes('; ')) {
      const parts = s.split('; '), out = parts.map(engineMsg);
      if (out.some((p, k) => p !== parts[k])) return out.join('; ');
    }
    return s;
  }
  function catalogMsg(s) {
    if (s == null || resolve() === 'en') return s;
    const done = match('cat', s, v => v);
    return done == null ? s : done;
  }
  window.engineMsg = engineMsg;
  window.catalogMsg = catalogMsg;

  // a language chosen in another window of this site (the library, a second tab) applies here too
  window.addEventListener('storage', e => {
    if (e.key === KEY && e.newValue && e.newValue !== lang && langs[e.newValue]) {
      window.dispatchEvent(new Event('hmqmqa-lang'));
      location.reload();
    }
  });
})();
