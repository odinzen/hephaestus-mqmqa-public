/* One exact equilibrium for four or more components: the general solver (src/gem.c), which
 * takes minutes, run off the page so the page stays usable. The page starts one at a time
 * and ends a running one by terminating this worker. */
importScripts(new URL(self.location).searchParams.get('engine') || 'hephaestus.js', 'calc_core.js');

let api = null, db = 0, phase = 0;

self.onmessage = async ev => {
  const m = ev.data;
  try {
    if (!api) api = makeApi(await Hephaestus());
    db = api.read(m.text);
    if (!db) throw new Error('the worker could not read the database: ' + api.error());
    api.setRMode(m.settings.rMode);
    if (m.settings.chi != null) api.setChi(m.settings.chi);
    api.dbDeclareR(db, m.settings.declaredR ?? 0);
    const t0 = Date.now();
    const r = api.gemEquilibrium(db, m.T, m.amounts);
    self.postMessage({ ok: true, r, seconds: (Date.now() - t0) / 1000 });
  } catch (e) {
    self.postMessage({ ok: false, error: String(e && e.message || e) });
  }
};
