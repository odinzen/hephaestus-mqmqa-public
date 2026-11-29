/* Numbered citations. <span class="cite" data-ref="key,key"></span> becomes "[1, 2]": each number
 * links to the source and shows the full reference on hover (or press and hold on a phone, via
 * tips.js). Numbers follow the order of first appearance on the page, and the numbered list is
 * written into #reflist. Text built in script, such as a menu's explanations, asks
 * Refs.cite(key). The entries come from references.js (scripts/build_web_refs.py). */
(function () {
  const R = window.REFERENCES || {}, order = [];
  const list = () => document.getElementById('reflist');

  function render() {
    const ol = list();
    if (!ol) return;
    ol.textContent = '';
    order.forEach((key, i) => {
      const r = R[key], li = document.createElement('li');
      li.id = 'ref-' + (i + 1);
      li.append(r.text + ' ');
      if (r.url) {
        const a = document.createElement('a');
        a.href = r.url; a.target = '_blank'; a.rel = 'noopener';
        a.textContent = r.url.replace(/^https?:\/\//, '');
        li.append(a);
      }
      ol.append(li);
    });
  }
  function num(key) {
    if (!R[key]) { console.error('refs.js: no reference "' + key + '"'); return '?'; }
    let i = order.indexOf(key);
    if (i < 0) { order.push(key); i = order.length - 1; render(); }
    return i + 1;
  }
  function link(key) {
    const n = num(key), r = R[key];
    const a = document.createElement(r && r.url ? 'a' : 'span');
    if (r && r.url) { a.href = r.url; a.target = '_blank'; a.rel = 'noopener'; }
    a.textContent = n;
    if (r) a.dataset.tip = r.text;
    return a;
  }
  function fill(root) {
    root.querySelectorAll('.cite[data-ref]').forEach(el => {
      el.textContent = '';
      el.append('[');
      el.dataset.ref.split(',').forEach((k, i) => { if (i) el.append(', '); el.append(link(k.trim())); });
      el.append(']');
    });
  }
  fill(document);
  // cite: the number as text, for strings built in script; fill: number the citations in text
  // a script has just written into the page
  window.Refs = { cite: key => '[' + num(key) + ']', fill };
})();
