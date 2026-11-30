"""Assessment of the CaO-FeO liquid and lime-wustite under iron saturation.

Fitted at once (weighted least squares) to dataset.py: the liquid a(FeO) along iron saturation
and the lime liquidus at 1823 K (Larson & Chipman 1954), the lime solid solution in equilibrium
with liquid at 1473-1673 K (Timucin & Morris 1970), and the solid miscibility gap and wustite
activity at 1373 K (Tiberg & Muan 1970). The end members are the shipped ones (CaO from
data/cao-sio2, FeO from data/feo-sio2) and are not touched. Held-out data are predicted and
reported, never fitted.

Free terms, few: the liquid Q terms [0,0] and [1,0] on (Ca,Fe/O,O); the solid L0 = a0 + b0 T
and L1; and the reference offset of the Larson & Chipman activities (stoichiometric FeO against
the iron-saturated melt of the model). Rule 2 (RULE.md) adds Schurmann's liquidus and lets
--select add the liquid terms [0,1], [2,0] and a T coefficient on [1,0], each only where it pays.

Run:  python assess.py [--fit | --select] [--write] [--workers=N]
"""
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares, minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "python"))

import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402
import phase_diagram as pdg  # noqa: E402
import dataset as ds  # noqa: E402

bd = pdg.bd
R = pdg.R
NAMES = ["q00", "q00T", "q10", "s0a", "s0b", "s1a", "dlna_lc", "q01", "q20", "q10T"]
BASE = NAMES[:7]
EXTRA = NAMES[7:]          # rule 2's candidate liquid terms, zero unless selected
SCALE = np.array([1e4, 5.0, 1e4, 1e4, 5.0, 1e4, 0.1, 1e4, 1e4, 5.0])


def split(pp):
    q00, q00t, q10, s0a, s0b, s1a, dlna = pp[:7]
    q01, q20, q10t = (list(pp[7:]) + [0.0, 0.0, 0.0])[:3]
    liquid = [(0, 0, q00, q00t), (1, 0, q10, q10t)]
    liquid += [t for t in ((0, 1, q01, 0.0), (2, 0, q20, 0.0)) if t[2]]
    solid = [(s0a, s0b), (s1a, 0.0)]
    return liquid, solid, dlna


_pool = None
_wdb = {}


def _workers_db(text):
    if text not in _wdb:
        _wdb.clear()
        _wdb[text] = mqmqa.Database.read_string(text)
    return _wdb[text]


def _solid_present(db, T, x):
    r = gem.equilibrium(db, T, {"CA": 1.0 - x, "FE": x + 0.02, "O": 1.0}, grid=50)
    return any(s.phase == pdg.lw.NAME and s.amount > 1e-7 for s in r.sets)


def liquidus(task):
    """Temperature at which the rock salt first appears in liquid x_FeO, iron present, to 0.5 K,
    searched outward from the measured T and capped 400 K either side."""
    text, x, T0 = task
    db = _workers_db(text)
    lo, hi, step = T0 - 10.0, T0 + 10.0, 20.0
    while _solid_present(db, hi, x):
        if hi > T0 + 400.0:
            return hi
        lo, hi, step = hi, hi + step, 2 * step
    while not _solid_present(db, lo, x):
        if lo < T0 - 400.0:
            return lo
        hi, lo, step = lo, lo - step, 2 * step
    while hi - lo > 0.5:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if _solid_present(db, m, x) else (lo, m)
    return 0.5 * (lo + hi)


def schurmann(pp):
    """Model liquidus at each Schurmann point, in parallel."""
    global _pool
    text = database_text(pp)
    tasks = [(text, ds.x_feo_wt(w, 1.0 - w), T) for w, T, _ in ds.SCHURMANN_LIQUIDUS]
    if _pool is None:
        _pool = Pool(WORKERS)
    return _pool.map(liquidus, tasks, chunksize=1)


WORKERS = 18


def database(pp):
    liquid, solid, _ = split(pp)
    return mqmqa.Database.read_string(bd.build(bd.assessed_excess(terms=liquid), solid))


def lime_tie(db, solid, T, guess=(0.55, 0.05)):
    """(x_liq, x_lime) of lime saturating the liquid at T, or None.

    Where lime and liquid coexist in the full equilibrium of the file (gem, all phases) that
    is the answer. Where the trial parameters put another assemblage there (calciowustite
    below a too-high eutectic), the metastable lime-liquid tie is used instead, so the cost
    stays continuous; its lime must lie on the lime side of the solid's spinodal."""
    for xb in (0.3, 0.2, 0.4):
        r = gem.equilibrium(db, T, {"CA": 1.0 - xb, "FE": xb, "O": 1.0})
        x = {s.phase: 2.0 * s.x.get("FE", 0.0) for s in r.sets}
        if set(x) == {pdg.LIQUID, pdg.lw.NAME} and x[pdg.lw.NAME] < xb < x[pdg.LIQUID]:
            return x[pdg.LIQUID], x[pdg.lw.NAME]
    liq = pdg.Liquid(db, T)
    for g in (guess, (0.6, 0.06), (0.7, 0.08), (0.5, 0.04), (0.8, 0.1), (0.9, 0.12)):
        t = pdg.liquid_solid_tie(liq, T, *g, params=solid)
        if t and t[0] > 0.35 and t[1] < 0.35 and pdg.solid_curvature(t[1], T, solid) > 0:
            return t
    return None


def liquid_below_solid(db, solid, T, gap):
    """Lowest G of the liquid minus the lime-wustite hull at T (J per formula unit): negative
    means a liquid is stable on the join, i.e. the eutectic is below T."""
    liq = pdg.Liquid(db, T)
    if gap is None:
        hull, (a, b) = (lambda x: pdg.g_solid(x, T, solid)), (0.02, 0.98)
    else:
        a, b = gap
        ga, gb = pdg.g_solid(a, T, solid), pdg.g_solid(b, T, solid)
        hull = lambda x: ga + (gb - ga) * (x - a) / (b - a)
    r = minimize_scalar(lambda x: liq.gm(x) - hull(x), bounds=(a, b), method="bounded")
    return r.fun


def no_gap_margin(solid, T):
    """With no solid gap, how far the solid is from opening one: the smallest
    x (1 - x) d2G/dx2 / RT over the join (zero at the critical point). It gives the fit a
    slope where a missing gap would otherwise cost a flat penalty."""
    xs = np.linspace(0.05, 0.95, 91)
    return min(x * (1 - x) * pdg.solid_curvature(x, T, solid) for x in xs) / (R * T)


def residuals(pp, detail=False):
    liquid, solid, dlna = split(pp)
    db = database(pp)
    res, rows = [], []

    def add(tag, r, info=""):
        res.append(r)
        rows.append((tag, r, info))

    liq = pdg.Liquid(db, ds.T_LC)
    for a, x in ds.LC_AFEO:
        lna = liq.ln_a(x)[1]
        add(f"a(FeO) liquid x={x:.3f} 1823 K", (lna + dlna - math.log(a)) / ds.SIG_LN_A,
            f"{math.exp(lna + dlna):.3f}/{a:.3f}")
    guess = (0.55, 0.05)
    for d in ds.LIME_LIQUIDUS_FIT + ds.LIME_SOLIDUS_FIT:
        t = lime_tie(db, solid, d["T"], guess)
        if t is None:
            add(f"lime + liquid {d['T']:.0f} K", 10.0, "no tie")
            continue
        guess = t
        k = 0 if d in ds.LIME_LIQUIDUS_FIT else 1
        add(f"lime + liquid {d['T']:.0f} K, x_{'liq' if k == 0 else 'lime'}",
            (t[k] - d["x"]) / d["sig"], f"{t[k]:.3f}/{d['x']:.3f}")
    g = ds.GAP_FIT
    gap = pdg.solid_gap(g["T"], params=solid)
    if gap is None:
        m = 5.0 + 20.0 * no_gap_margin(solid, g["T"])
        add("solid gap lime side", m, "no gap")
        add("solid gap wustite side", m, "no gap")
    else:
        add("solid gap lime side", (gap[0] - g["x_lo"]) / g["sig"], f"{gap[0]:.3f}/{g['x_lo']:.3f}")
        add("solid gap wustite side", (gap[1] - g["x_hi"]) / g["sig"], f"{gap[1]:.3f}/{g['x_hi']:.3f}")
    for d in ds.SOLID_AFEO_FIT:
        lna = pdg.ln_a_feo_solid(d["x"], d["T"], solid)
        add(f"a(FeO) solid x={d['x']:.3f} 1373 K", (lna - math.log(d["a"])) / d["sig"],
            f"{math.exp(lna):.3f}/{d['a']:.3f}")
    dg = liquid_below_solid(db, solid, ds.EUTECTIC_BELOW, gap)
    add("liquid stable on the join at 1373 K", max(dg, 0.0) / 200.0, f"{dg:+.0f} J")
    # --no-schurmann: comparison only, the rule-1 data alone; the liquidus is then reported, not fitted
    w_s = 0.0 if "--no-schurmann" in sys.argv else 1.0
    for (w, T, prim), Tm in zip(ds.SCHURMANN_LIQUIDUS, schurmann(pp)):
        add(f"Schurmann liquidus {w:.3f} CaO ({prim})", w_s * (Tm - T) / ds.SIG_LIQUIDUS_K,
            f"{Tm:.0f}/{T:.0f} K")
    if detail:
        return np.array(res), rows
    return np.array(res)


def fit(p0, free=None):
    """Least squares over the parameters named in `free` (all by default); the rest stay at
    p0."""
    p0 = np.asarray(p0, float)
    idx = [i for i, nm in enumerate(NAMES) if free is None or nm in free]
    n, best = [0], [np.inf]

    def full(u):
        pp = p0.copy()
        pp[idx] = u * SCALE[idx]
        return pp

    def fun(u):
        n[0] += 1
        r = residuals(full(u))
        c = 0.5 * float(r @ r)
        if c < best[0]:
            best[0] = c
            print(f"  eval {n[0]:3d} cost={c:9.4f}", [float(f"{v:.6g}") for v in full(u)], flush=True)
        return r
    sol = least_squares(fun, p0[idx] / SCALE[idx], diff_step=0.01, ftol=1e-6, xtol=1e-7,
                        max_nfev=300)
    return full(sol.x)


def held_out(pp):
    """Predictions of the held-out data, never fitted."""
    liquid, solid, _ = split(pp)
    db = database(pp)
    out = []
    for d in ds.LIME_LIQUIDUS_HELD:
        t = lime_tie(db, solid, d["T"])
        out.append((f"{d['src']}: lime liquidus x_FeO at {d['T']:.0f} K",
                    t[0] if t else float("nan"), d["x"], d["sig"]))
    h = ds.LIME_LIMIT_HELD
    gap = pdg.solid_gap(h["T"], params=solid)
    out.append((f"{h['src']}: lime limit x_FeO", gap[0] if gap else float("nan"), h["x"], 0.015))
    if gap:
        lna_fe = pdg.ln_a_feo_solid(gap[0], h["T"], solid)
        lng_ca = pdg.lw.ln_gamma(1.0 - gap[0], h["T"], solid)[0]
        out.append((f"{h['src']}: a(FeO) at the lime limit", math.exp(lna_fe), h["a_feo"], 0.03))
        out.append((f"{h['src']}: a(CaO) at the lime limit",
                    (1.0 - gap[0]) * math.exp(lng_ca), h["a_cao"], 0.02))
    return out


def report(pp, write=False):
    res, rows = residuals(pp, detail=True)
    for tag, r, info in rows:
        print(f"    {tag:42s} {info:16s} r={r:+6.2f}")
    print(f"\n  total cost = {0.5 * float(res @ res):.3f}   RMS residual = {np.sqrt(np.mean(res ** 2)):.2f}")
    print("\n  held out (model / measured, error in sigma):")
    for tag, m, v, s in held_out(pp):
        print(f"    {tag:62s} {m:.3f} / {v:.3f}  ({(m - v) / s:+.1f} sigma)")
    print("\n  params:", dict(zip(NAMES, [round(float(v), 4) for v in pp])))
    if write:
        from mqmqa.dbbuild import factsage_layout   # the shipped file in FactSage's line layout
        bd.OUT.write_text(factsage_layout(database_text(pp)), encoding="ascii")
        print(f"  wrote {bd.OUT}")


def database_text(pp):
    liquid, solid, _ = split(pp)
    return bd.build(bd.assessed_excess(terms=liquid), solid)


def select(p0):
    """Rule 2: the seven base parameters, then the best remaining liquid term while it lowers the
    cost by more than 2."""
    chosen = []
    pp = fit(p0, BASE)
    c = 0.5 * float(residuals(pp) @ residuals(pp))
    print(f"base: cost {c:.3f}", flush=True)
    while len(chosen) < len(EXTRA):
        trials = {}
        for t in EXTRA:
            if t in chosen:
                continue
            print(f"  trying {t}", flush=True)
            q = fit(pp, BASE + chosen + [t])
            r = residuals(q)
            trials[t] = (q, 0.5 * float(r @ r))
            print(f"  {t}: cost {trials[t][1]:.3f}", flush=True)
        best = min(trials, key=lambda t: trials[t][1])
        if c - trials[best][1] <= 2.0:
            print(f"  best addition {best} not kept ({c:.3f} -> {trials[best][1]:.3f})", flush=True)
            break
        print(f"  kept {best}: {c:.3f} -> {trials[best][1]:.3f}", flush=True)
        chosen.append(best)
        pp, c = trials[best]
    print("selected:", chosen, flush=True)
    return pp


if __name__ == "__main__":
    # The assessed set is build_dat.ASSESSED_EXCESS and lime_wustite.L; --fit re-runs from it,
    # --free= names the parameters to fit (the rest held), --p0= starts elsewhere.
    WORKERS = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), WORKERS)
    (_, _, q00, q00t), (_, _, q10, q10t) = bd.ASSESSED_EXCESS
    extra = {(p, q): a for p, q, a, _ in bd.ASSESSED_EXCESS}
    (s0a, s0b), (s1a, _) = pdg.lw.L
    p0 = [q00, q00t, q10, s0a, s0b, s1a, ds.DLNA_LC, extra.get((0, 1), 0.0), extra.get((2, 0), 0.0), q10t]
    free = None
    for arg in sys.argv:
        if arg.startswith("--feo-liq-beta="):
            # diagnosis only: the FeO(l) correction is shared with data/feo-sio2 and is not
            # changed here; this re-fits as if it were (PROVENANCE.md, "FeO(l) correction")
            bd._feo.FEO_LIQ_BETA = float(arg.split("=")[1])
            if "--write" in sys.argv:
                sys.exit("--feo-liq-beta is a diagnosis and does not write the shipped file")
        if arg.startswith("--cao-liq-beta="):
            # diagnosis only, like --feo-liq-beta: the CaO(l) slope below its melting point is
            # shared with data/cao-sio2 and is not changed here
            bd._cao.CAO_LIQ_BETA = float(arg.split("=")[1])
            if "--write" in sys.argv:
                sys.exit("--cao-liq-beta is a diagnosis and does not write the shipped file")
        if arg.startswith("--p0="):
            p0 = [float(v) for v in arg[5:].split(",")]
        if arg.startswith("--free="):
            free = arg[7:].split(",")
    if "--select" in sys.argv:
        pp = select(p0)
    else:
        pp = fit(p0, free or BASE) if "--fit" in sys.argv else np.asarray(p0, float)
    report(pp, write="--write" in sys.argv)
