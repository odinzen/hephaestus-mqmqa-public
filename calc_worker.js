/* One diagram worker: its own engine instance running the page's calculation code
 * (calc_core.js) on a share of the temperature columns. calc_pool.js starts one per spare
 * core. The page passes the engine script it loaded as ?engine=, so both run the same build. */
importScripts(new URL(self.location).searchParams.get('engine') || 'hephaestus.js', 'calc_core.js');

// The globals calc_core.js reads, as the page declares them.
let api = null, db = 0, phase = 0;
let loaded = -1;   // generation of the database text now in `db`

// Engine-wide settings and the database's declared R follow the page's, so a column comes
// out exactly as the page would calculate it.
function applySettings(s) {
  api.setRMode(s.rMode);
  if (s.chi != null) api.setChi(s.chi);
  // 0 withdraws a declaration; for a file that states its own R the call changes nothing
  api.dbDeclareR(db, s.declaredR ?? 0);
}

async function handle(msg) {
  if (!api) api = makeApi(await Hephaestus());
  if (msg.gen !== loaded) {
    if (msg.text == null) throw new Error('database text missing for a new database');
    if (db) { api.free(db); db = 0; }
    db = api.read(msg.text);
    if (!db) throw new Error('the worker could not read the database: ' + api.error());
    loaded = msg.gen;
  }
  phase = msg.phase;
  applySettings(msg.settings);
  const j = msg.job;
  if (j.kind === 'oxide') {
    const disc = pdDiscretes(j.endA, j.endB), cefs = pdCefOnJoin(j.endA, j.endB);
    try { return msg.Ts.map(T => pdColumn(j.comps, j.endA, j.endB, disc, T, j.xiCells, cefs)); }
    finally { cefs.forEach(c => api.M._free(c.Yp)); }
  }
  throw new Error('unknown job ' + j.kind);
}

self.onmessage = async ev => {
  const msg = ev.data;
  try {
    const cols = await handle(msg);
    self.postMessage({ id: msg.id, ok: true, cols }, cols.map(c => c.cls.buffer));
  } catch (e) {
    self.postMessage({ id: msg.id, ok: false, error: String(e && e.message || e) });
  }
};
