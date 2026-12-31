/* Vector (SVG) export of the page's figures.
 *
 * Every 2D canvas records the drawing commands it receives since it was last cleared (a size
 * change or a full-canvas clearRect). "Save SVG" replays that record into an SVG writer that
 * speaks the same canvas calls, so each figure is exported from its own drawing code with
 * nothing duplicated. Lines, rectangles, arcs and text come out as vector shapes; a phase
 * field painted pixel by pixel (the ternary maps) is embedded as an image under the vector
 * frame and labels. Figures are captured in the light theme, dark ink on a transparent
 * background, ready for a paper.
 *
 * Loaded before the page's scripts so every getContext('2d') goes through the recorder. */
(function(){
  const records = new WeakMap();      // canvas -> [{k:'set', p, v} | {k:'call', m, a}]
  const snapshots = new WeakMap();    // ImageData from getImageData -> record at that moment
  const NO_RECORD = new Set(['getImageData', 'createImageData', 'measureText', 'isPointInPath',
    'isPointInStroke', 'getLineDash', 'getTransform', 'createLinearGradient', 'createRadialGradient',
    'createPattern', 'getContextAttributes']);

  function reset(cv) { records.set(cv, []); }
  for (const dim of ['width', 'height']) {
    const d = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, dim);
    Object.defineProperty(HTMLCanvasElement.prototype, dim, {
      configurable: true, enumerable: d.enumerable, get: d.get,
      set(v) { d.set.call(this, v); reset(this); },
    });
  }

  const realGetContext = HTMLCanvasElement.prototype.getContext;
  const proxies = new WeakMap();
  HTMLCanvasElement.prototype.getContext = function(type, opts) {
    const ctx = realGetContext.call(this, type, opts);
    if (type !== '2d' || !ctx) return ctx;
    if (proxies.has(ctx)) return proxies.get(ctx);
    const cv = this;
    if (!records.has(cv)) reset(cv);
    const proxy = new Proxy(ctx, {
      get(t, p) {
        const v = t[p];
        if (typeof v !== 'function') return v;
        return function(...a) {
          const r = v.apply(t, a);
          if (p === 'getImageData' && a[0] === 0 && a[1] === 0 && a[2] >= cv.width && a[3] >= cv.height)
            snapshots.set(r, records.get(cv).slice());
          else if (p === 'putImageData' && snapshots.has(a[0])) records.set(cv, snapshots.get(a[0]).slice());
          else if (p === 'clearRect' && coversCanvas(t, cv, a)) reset(cv);
          else if (!NO_RECORD.has(p)) records.get(cv).push({ k: 'call', m: p, a: a.map(cloneArg) });
          return r;
        };
      },
      set(t, p, v) { t[p] = v; records.get(cv).push({ k: 'set', p, v }); return true; },
    });
    proxies.set(ctx, proxy);
    return proxy;
  };

  function coversCanvas(t, cv, a) {
    const m = t.getTransform();
    const x0 = m.a * a[0] + m.e, y0 = m.d * a[1] + m.f;
    return m.b === 0 && m.c === 0 && x0 <= 0 && y0 <= 0 &&
      x0 + m.a * a[2] >= cv.width && y0 + m.d * a[3] >= cv.height;
  }
  // Arrays (line dashes) are copied; ImageData and canvases are kept by reference.
  const cloneArg = x => Array.isArray(x) ? x.slice() : x;

  /* ---- SVG writer: the subset of the 2D canvas API the page's figures use ---- */
  const scratch = realGetContext.call(document.createElement('canvas'), '2d');   // colour parsing only
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const num = v => +(+v).toFixed(2);

  function paint(css) {   // any canvas colour -> [rgb, opacity]
    scratch.fillStyle = '#000'; scratch.fillStyle = css;
    const s = scratch.fillStyle;
    const m = /^rgba\((\d+), (\d+), (\d+), ([\d.]+)\)$/.exec(s);
    return m ? [`rgb(${m[1]},${m[2]},${m[3]})`, +m[4]] : [s, 1];
  }

  class SvgWriter {
    constructor(w, h) {
      this.w = w; this.h = h; this.out = []; this.defs = []; this.ids = 0;
      this.st = { fillStyle: '#000', strokeStyle: '#000', lineWidth: 1, font: '10px sans-serif',
        textAlign: 'start', textBaseline: 'alphabetic', globalAlpha: 1, lineCap: 'butt',
        lineJoin: 'miter', dash: [], m: [1, 0, 0, 1, 0, 0], groups: 0 };
      this.stack = []; this.path = '';
    }
    // state
    set(p, v) { if (p in this.st) this.st[p] = v; }
    save() { this.stack.push({ ...this.st, dash: this.st.dash.slice(), m: this.st.m.slice(), groups: 0 }); }
    restore() {
      if (!this.stack.length) return;
      for (let i = 0; i < this.st.groups; i++) this.emit('</g>');
      this.st = this.stack.pop();
    }
    setLineDash(d) { this.st.dash = d.slice(); }
    setTransform(a, b, c, d, e, f) {
      if (typeof a === 'object') ({ a, b, c, d, e, f } = a);
      this.st.m = a === undefined ? [1, 0, 0, 1, 0, 0] : [a, b, c, d, e, f];
    }
    resetTransform() { this.st.m = [1, 0, 0, 1, 0, 0]; }
    transform(a, b, c, d, e, f) {
      const [A, B, C, D, E, F] = this.st.m;
      this.st.m = [A * a + C * b, B * a + D * b, A * c + C * d, B * c + D * d, A * e + C * f + E, B * e + D * f + F];
    }
    translate(x, y) { this.transform(1, 0, 0, 1, x, y); }
    scale(x, y) { this.transform(x, 0, 0, y, 0, 0); }
    rotate(t) { this.transform(Math.cos(t), Math.sin(t), -Math.sin(t), Math.cos(t), 0, 0); }
    pt(x, y) { const [a, b, c, d, e, f] = this.st.m; return [num(a * x + c * y + e), num(b * x + d * y + f)]; }
    scaleOf() { const [a, b, c, d] = this.st.m; return Math.sqrt(Math.abs(a * d - b * c)); }
    // paths, built in device coordinates as they are added (the canvas rule)
    beginPath() { this.path = ''; }
    moveTo(x, y) { this.path += `M${this.pt(x, y)}`; }
    lineTo(x, y) { this.path += `L${this.pt(x, y)}`; }
    closePath() { this.path += 'Z'; }
    rect(x, y, w, h) { this.path += `M${this.pt(x, y)}L${this.pt(x + w, y)}L${this.pt(x + w, y + h)}L${this.pt(x, y + h)}Z`; }
    arc(x, y, r, a0, a1, ccw) {
      const [a, b, c, d] = this.st.m, flip = a * d - b * c < 0;
      const R = num(r * this.scaleOf());
      let span = ccw ? a0 - a1 : a1 - a0;
      const full = span >= 2 * Math.PI - 1e-9;
      if (!full) span = ((span % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      const p0 = this.pt(x + r * Math.cos(a0), y + r * Math.sin(a0));
      this.path += (this.path ? 'L' : 'M') + p0;
      const sweep = (ccw ? 0 : 1) ^ (flip ? 1 : 0);
      const dir = ccw ? -1 : 1;
      if (full) {
        const mid = this.pt(x + r * Math.cos(a0 + dir * Math.PI), y + r * Math.sin(a0 + dir * Math.PI));
        this.path += `A${R},${R} 0 0 ${sweep} ${mid}A${R},${R} 0 0 ${sweep} ${p0}`;
      } else {
        const p1 = this.pt(x + r * Math.cos(a0 + dir * span), y + r * Math.sin(a0 + dir * span));
        this.path += `A${R},${R} 0 ${span > Math.PI ? 1 : 0} ${sweep} ${p1}`;
      }
    }
    // drawing
    style(kind) {
      const st = this.st, [col, op] = paint(kind === 'fill' ? st.fillStyle : st.strokeStyle);
      const alpha = num(op * st.globalAlpha);
      if (kind === 'fill') return `fill="${col}"${alpha < 1 ? ` fill-opacity="${alpha}"` : ''}`;
      const k = this.scaleOf();
      let s = `fill="none" stroke="${col}" stroke-width="${num(st.lineWidth * k)}"`;
      if (alpha < 1) s += ` stroke-opacity="${alpha}"`;
      if (st.lineCap !== 'butt') s += ` stroke-linecap="${st.lineCap}"`;
      if (st.lineJoin !== 'miter') s += ` stroke-linejoin="${st.lineJoin}"`;
      if (st.dash.length) s += ` stroke-dasharray="${st.dash.map(v => num(v * k)).join(' ')}"`;
      return s;
    }
    emit(s) { this.out.push(s); this.fills = null; }
    // Within an unbroken run of fills, each colour becomes one shape: translucent strips that
    // overlap by a fraction of a pixel (the diagram's temperature bands) then paint once, with
    // no seams. Only the order inside those sub-pixel overlaps changes.
    fill(rule) {
      if (!this.path) return;
      const attrs = this.style('fill') + (rule === 'evenodd' ? ' fill-rule="evenodd"' : '');
      if (rule !== 'evenodd' && this.fills && this.fills.has(attrs)) {
        const f = this.fills.get(attrs);
        f.d += this.path;
        this.out[f.at] = `<path d="${f.d}" ${attrs}/>`;
        return;
      }
      this.out.push(`<path d="${this.path}" ${attrs}/>`);
      (this.fills ||= new Map()).set(attrs, { d: this.path, at: this.out.length - 1 });
    }
    stroke() { if (this.path) this.emit(`<path d="${this.path}" ${this.style('stroke')}/>`); }
    fillRect(x, y, w, h) { const p = this.path; this.beginPath(); this.rect(x, y, w, h); this.fill(); this.path = p; }
    strokeRect(x, y, w, h) { const p = this.path; this.beginPath(); this.rect(x, y, w, h); this.stroke(); this.path = p; }
    clearRect() {}
    clip(rule) {
      const id = 'c' + (++this.ids);
      this.defs.push(`<clipPath id="${id}"><path d="${this.path}"${rule === 'evenodd' ? ' clip-rule="evenodd"' : ''}/></clipPath>`);
      this.emit(`<g clip-path="url(#${id})">`);
      this.st.groups++;
    }
    text(t, x, y, kind) {
      const st = this.st, f = /^(.*?)(\d+(?:\.\d+)?)px\s*(?:\/\S+\s+)?(.+)$/.exec(st.font) || [, '', '10', 'sans-serif'];
      const size = +f[2], words = f[1];
      const anchor = { center: 'middle', right: 'end', end: 'end' }[st.textAlign] || 'start';
      const dy = { top: 0.8, hanging: 0.8, middle: 0.35, bottom: -0.22, ideographic: -0.22 }[st.textBaseline] || 0;
      const [a, b, c, d, e, g] = st.m.map(num);
      let attrs = `x="${num(x)}" y="${num(y)}" transform="matrix(${a},${b},${c},${d},${e},${g})" font-size="${size}" font-family="${esc(f[3])}"`;
      if (/bold|[6-9]00/.test(words)) attrs += ' font-weight="bold"';
      if (/italic/.test(words)) attrs += ' font-style="italic"';
      if (anchor !== 'start') attrs += ` text-anchor="${anchor}"`;
      if (dy) attrs += ` dy="${dy}em"`;
      this.emit(`<text ${attrs} ${this.style(kind)}>${esc(t)}</text>`);
    }
    fillText(t, x, y) { this.text(t, x, y, 'fill'); }
    strokeText(t, x, y) { this.text(t, x, y, 'stroke'); }
    image(src, sx, sy, sw, sh, dx, dy, dw, dh, device) {
      const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(sw)); c.height = Math.max(1, Math.round(sh));
      const g = realGetContext.call(c, '2d');
      if (src instanceof ImageData) g.putImageData(src, -sx, -sy); else g.drawImage(src, sx, sy, sw, sh, 0, 0, c.width, c.height);
      const [a, b, cc, d, e, f] = device ? [1, 0, 0, 1, 0, 0] : this.st.m.map(num);
      this.emit(`<image x="${num(dx)}" y="${num(dy)}" width="${num(dw)}" height="${num(dh)}" transform="matrix(${a},${b},${cc},${d},${e},${f})" preserveAspectRatio="none" href="${c.toDataURL('image/png')}"/>`);
    }
    putImageData(img, dx, dy) { this.image(img, 0, 0, img.width, img.height, dx, dy, img.width, img.height, true); }
    drawImage(src, ...a) {
      const w = src.width, h = src.height;
      if (a.length === 2) this.image(src, 0, 0, w, h, a[0], a[1], w, h);
      else if (a.length === 4) this.image(src, 0, 0, w, h, ...a);
      else this.image(src, ...a);
    }
    svg() {
      const cssW = num(this.w / (window.devicePixelRatio || 1)), cssH = num(this.h / (window.devicePixelRatio || 1));
      return `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" ` +
        `width="${cssW}" height="${cssH}" viewBox="0 0 ${this.w} ${this.h}">\n` +
        (this.defs.length ? `<defs>${this.defs.join('')}</defs>\n` : '') +
        this.out.join('\n') + '\n' + '</g>'.repeat(this.st.groups + this.stack.reduce((n, s) => n + s.groups, 0)) + '</svg>\n';
    }
  }

  function toSvg(cv) {
    const w = new SvgWriter(cv.width, cv.height);
    for (const r of records.get(cv) || []) {
      if (r.k === 'set') w.set(r.p, r.v);
      else if (typeof w[r.m] === 'function') w[r.m](...r.a);
    }
    return w.svg();
  }

  // the theme redraws run as soon as the attribute changes; a hidden page never paints a
  // frame, so the timer stands in for it there
  const frame = () => new Promise(r => { requestAnimationFrame(() => r()); setTimeout(r, 100); });
  async function exportCanvas(cv, name) {
    const root = document.documentElement, was = root.dataset.theme;
    // the figures redraw themselves on a theme change; capture the light version
    if (was !== 'light') { root.dataset.theme = 'light'; await frame(); }
    const svg = toSvg(cv);
    if (was !== 'light') { root.dataset.theme = was; await frame(); }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
    a.download = name + '.svg';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }

  // A "Save SVG" button under every figure canvas, named after the card it sits in.
  function addButtons() {
    const css = document.createElement('style');
    css.textContent = '.svg-save{display:block;margin:6px 0 0 auto;padding:3px 10px;font:inherit;font-size:12px;'
      + 'color:var(--muted);background:transparent;border:1px solid var(--line);border-radius:6px;cursor:pointer}'
      + '.svg-save:hover{color:var(--ink);border-color:var(--muted)}';
    document.head.appendChild(css);
    document.querySelectorAll('canvas[id]').forEach(cv => {
      if (cv.dataset.svgButton) return;
      cv.dataset.svgButton = '1';
      const card = cv.closest('.card'), title = card && card.querySelector('h2');
      const name = 'hephaestus-' + ((title ? title.textContent : cv.id).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
        .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48) || cv.id);
      const b = document.createElement('button');
      const save = HI18N.t('svg.save');
      b.type = 'button'; b.className = 'svg-save'; b.textContent = save;
      b.title = HI18N.t('svg.save.tip');
      b.addEventListener('click', () => {
        if (!(records.get(cv) || []).length) { b.textContent = HI18N.t('svg.empty'); setTimeout(() => { b.textContent = save; }, 1500); return; }
        exportCanvas(cv, name);
      });
      cv.insertAdjacentElement('afterend', b);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addButtons); else addButtons();

  window.SvgExport = { toSvg, exportCanvas };
})();
