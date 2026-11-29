/* Spreads the temperature columns of a binary phase diagram over the device's cores. Each
 * column is independent, so workers (calc_worker.js) take small batches from a shared queue
 * and the page assembles them in temperature order. Workers start on the first diagram and
 * stay for the next. When workers cannot run (a page opened from file://, an old browser) or
 * one fails, CalcPool.columns returns null and the page calculates on its own as before. */
window.CalcPool = (function(){
  const usable = typeof Worker === 'function' && location.protocol !== 'file:';
  const size = Math.max(1, Math.min((navigator.hardwareConcurrency || 2) - 1, 12));
  const BATCH = 2;
  const workers = [];
  let nextId = 1, gen = 0, lastText = null;
  const pending = new Map();

  function engineUrl() {
    const s = document.querySelector('script[src*="hephaestus.js"]');
    return s ? s.getAttribute('src') : 'hephaestus.js';
  }
  function spawn() {
    const w = new Worker('calc_worker.js?engine=' + encodeURIComponent(engineUrl()));
    w.onmessage = ev => { const p = pending.get(ev.data.id); if (!p) return; pending.delete(ev.data.id);
      ev.data.ok ? p.resolve(ev.data.cols) : p.reject(new Error(ev.data.error)); };
    w.onerror = ev => { ev.preventDefault(); drop(new Error(ev.message || 'a diagram worker failed')); };
    return w;
  }
  function drop(err) {
    workers.splice(0).forEach(w => w.terminate());
    for (const p of pending.values()) p.reject(err);
    pending.clear();
  }
  function call(w, msg) {
    const id = nextId++;
    return new Promise((resolve, reject) => { pending.set(id, { resolve, reject }); w.postMessage({ id, ...msg }); });
  }

  // What the workers must copy from the page: the engine-wide R and mixed-liquid weight, and
  // the R declared for this database (source 3) as the choice whose value it carries.
  function settings() {
    let declaredR = null;
    if (api.dbROwnSrc(db) === 3)
      for (const c of [1, 2, 3]) if (api.RChoice(c) === api.dbROwn(db)) declaredR = c;
    // an engine built before the mixed-liquid weight existed has no chi setting to copy
    return { rMode: api.RMode(), chi: api.chiMode ? api.chiMode() : null, declaredR };
  }

  async function columns(job, Ts, onProgress) {
    if (!usable || !window._dbText) return null;
    try {
      while (workers.length < Math.min(size, Math.ceil(Ts.length / BATCH))) workers.push(spawn());
      if (window._dbText !== lastText) { lastText = window._dbText; gen++; }
      const base = { gen, phase, settings: settings(), job };
      const out = new Array(Ts.length);
      // Hot columns cost up to four times the cold ones, so they go first and the cheap ones
      // fill in at the end, leaving no worker with a long column while the others wait.
      const order = Ts.map((_, i) => i).reverse();
      let next = 0, done = 0;
      // each worker keeps taking the next batch until the queue is empty; the database text
      // goes to a worker once, with its first batch after a new database is loaded
      await Promise.all(workers.map(async w => {
        while (next < order.length) {
          const idx = order.slice(next, next += BATCH);
          const text = w.gen === gen ? null : lastText;
          const cols = await call(w, { ...base, text, Ts: idx.map(i => Ts[i]) });
          w.gen = gen;
          cols.forEach((c, k) => { out[idx[k]] = c; });
          done += cols.length;
          if (onProgress) onProgress(done / Ts.length);
        }
      }));
      return out;
    } catch (err) {
      drop(err);
      console.warn('Diagram workers unavailable, calculating on the page instead:', err.message);
      return null;
    }
  }

  return { columns, size: () => (usable ? size : 0) };
})();
