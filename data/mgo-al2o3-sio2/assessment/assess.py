"""MgO-Al2O3-SiO2 on the five-oxide file, by the rule in RULE.md.

1. Sapphirine's reaction entropy from Keith & Schairer's invariants X and W: at each measured
   (composition, T) the liquid alone is solved and sapphirine is put on its chemical potentials;
   the entropy that brings the mean of the two to zero is taken.
2. Every quench run and the other invariants are then predicted from the written file (Fe and Ca
   absent), with no ternary liquid term, and scored.
Run:  python assess.py [--ds=J/K] [--workers=N]
"""
import csv
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "data" / "slag5"))

K = 273.15
M = {"MgO": 40.304, "Al2O3": 101.961, "SiO2": 60.083}
T_LO, T_HI = 1500.0, 2400.0
NAME = {"sapphirine": "SAPPHIRINE", "spinel": "SPINEL", "cordierite": "CORDIERITE", "mullite": "MULLITE",
        "corundum": "CORUNDUM", "forsterite": "OLIVINE", "tridymite": "CRISTOBALITE",
        "cristobalite": "CRISTOBALITE", "enstatite": "ORTHOPYROXENE"}


def cations(mgo, al2o3, sio2):
    n = {"Mg": mgo / M["MgO"], "Al": 2 * al2o3 / M["Al2O3"], "Si": sio2 / M["SiO2"]}
    s = sum(n.values())
    return {k: v / s for k, v in n.items()}


def amounts(x):
    return {"Mg": x["Mg"], "Al": x["Al"], "Si": x["Si"], "O": x["Mg"] + 1.5 * x["Al"] + 2 * x["Si"]}


# ternary term name: (binary as oriented in data/slag5/liquid.py, additional cation)
TERMS = {"mgsi_al": (("MgO", "SiO2"), "AlO1.5"), "alsi_mg": (("SiO2", "AlO1.5"), "MgO"),
         "mgal_si": (("MgO", "AlO1.5"), "SiO2")}
PRIOR = 50000.0
SIG_INV = 10.0


def write(ds, path, term=None, a=0.0):
    import build_dat as B
    st, _ = B.solids.COMPOUNDS["SAPPHIRINE"]
    B.solids.COMPOUNDS["SAPPHIRINE"] = (st, B.solids._mas.sapphirine(ds))
    new = None                 # no term given: the stored one (data/slag5/liquid.py TERNARY_NEW)
    if term:
        pair, add = TERMS[term]
        new = {pair: [(a, 0.0, add)]}
    return B.build(out=path, new=new)


def gibbs_compound(name, T):
    import build_dat as B
    st, cf = B.solids.COMPOUNDS[name]
    c = B.solids._coeffs_sqrt(cf)
    return (c[0] + c[1] * T + c[2] * T * np.log(T) + c[3] * T * T + c[4] * T ** 3 + c[5] / T
            + c[6] * T ** 0.5), st


def liquid_mu(db, x, T):
    from mqmqa import gem
    import mqmqa._abi as ab
    liq = [p for p in db.phase_names if "LIQUID" in p]
    sus = [p for p in db.phase_names if p not in liq]
    sus += [ab._ffi.string(ab._lib.mqmqa_db_stoich_name(db._db, j)).decode()
            for j in range(ab._lib.mqmqa_db_num_stoich(db._db))]
    r = gem.equilibrium(db, T, amounts(x), suspend=sus)
    return {k.strip().upper(): v for k, v in r.mu.items()}


def rows():
    return list(csv.DictReader(open(HERE.parent / "keith_schairer_1952.csv", encoding="utf-8")))


def invariants():
    return {r["melt"]: r for r in rows() if r["type"] == "invariant" and r["MgO_wt"]}


def sapphirine_ds(term=None, a=0.0):
    """The reaction entropy putting sapphirine on the liquid at X and W (mean), with each value."""
    import mqmqa
    path = write(0.0, Path(tempfile.gettempdir()) / "_mas_ds0.dat", term, a)
    db = mqmqa.Database.read(str(path))
    out = {}
    for tag in ("X", "W"):
        r = invariants()[tag]
        x = cations(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"]))
        T = float(r["T_C"]) + K
        mu = liquid_mu(db, x, T)
        g, st = gibbs_compound("SAPPHIRINE", T)
        # an oxide-only system leaves mu_O undetermined; the solver reports it as 0 (the metal
        # potentials then carry it), which leaves a charge-balanced oxide's driving force unchanged
        df = g - sum(n * mu.get(e, 0.0) for e, n in st.items())
        out[tag] = df / T
    return float(np.mean(list(out.values()))), out


_db = None


def _init(path):
    global _db
    import mqmqa
    _db = mqmqa.Database.read(path)


def solids(T, x):
    from mqmqa import gem
    r = gem.equilibrium(_db, T, amounts(x))
    return sorted({s.phase for s in r.sets if "LIQUID" not in s.phase})


def liquidus(x):
    lo, hi = T_LO, T_HI
    if solids(hi, x):
        return hi, solids(hi, x)
    if not solids(lo, x):
        return lo, []
    while hi - lo > 0.5:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if solids(m, x) else (lo, m)
    return hi, solids(lo, x)


def crystals(result):
    t = result.lower()
    return sorted({NAME[k] for k in NAME if k in t})


def melts():
    """{melt: dict(x=..., lo, hi, primary)} from the quench runs."""
    out = {}
    for r in rows():
        if r["type"] != "quench":
            continue
        d = out.setdefault(r["melt"], dict(w=(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"])),
                                           lo=0.0, hi=1e9, top=(0.0, [])))
        T = float(r["T_C"]) + K
        c = crystals(r["result"])
        if c:
            d["lo"] = max(d["lo"], T)
            if T > d["top"][0]:
                d["top"] = (T, c)
        else:
            d["hi"] = min(d["hi"], T)
    return out


def invariant_cost(term, a, workers=3):
    """Cost of the three invariants with compositions for a trial term, sapphirine re-derived."""
    ds, _ = sapphirine_ds(term, a)
    path = write(ds, Path(tempfile.gettempdir()) / f"_mas_{term}.dat", term, a)
    inv = invariants()
    xs = [cations(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"])) for r in inv.values()]
    with Pool(workers, initializer=_init, initargs=(str(path),)) as pool:
        res = pool.map(liquidus, xs, chunksize=1)
    d = [Tl - (float(r["T_C"]) + K) for r, (Tl, _) in zip(inv.values(), res)]
    c = 0.5 * sum((v / SIG_INV) ** 2 for v in d) + 0.5 * (a / PRIOR) ** 2
    print(f"    {term} a={a:10.1f} ds={ds:+7.2f}  cost {c:9.3f}  invariant misses {[round(v) for v in d]} K", flush=True)
    return c


def scan(workers=3):
    from scipy.optimize import minimize_scalar
    best = {}
    for term in TERMS:
        sol = minimize_scalar(lambda a: invariant_cost(term, a, workers), bounds=(-250000.0, 50000.0),
                              method="bounded", options=dict(xatol=500.0, maxiter=25))
        best[term] = (sol.x, sol.fun)
        print(f"  {term}: a = {sol.x:.1f} J, cost {sol.fun:.3f}", flush=True)
    t = min(best, key=lambda k: best[k][1])
    print(f"best single term: {t}, a = {best[t][0]:.1f} J")
    return t, best[t][0]


def main(ds, workers, term=None, a=0.0):
    path = write(ds, Path(tempfile.gettempdir()) / "_mas_assess.dat", term, a)
    ms = melts()
    inv = invariants()
    xs = [cations(*d["w"]) for d in ms.values()] + [
        cations(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"])) for r in inv.values()]
    with Pool(workers, initializer=_init, initargs=(str(path),)) as pool:
        res = pool.map(liquidus, xs, chunksize=1)
    miss, hits, n = [], 0, 0
    print("quench runs (held out): melt, wt% MgO/Al2O3/SiO2, measured bracket and first crystal, model")
    for (m, d), (Tl, prim) in zip(ms.items(), res):
        lo, hi = d["lo"], d["hi"]
        e = 0.0 if lo <= Tl <= hi else (Tl - hi if Tl > hi else Tl - lo)
        miss.append(e)
        meas = d["top"][1]
        ok = len(meas) == 1 and meas[0] in prim
        n += len(meas) == 1
        hits += ok
        print(f"  {m:5s} {d['w'][0]:4.0f}/{d['w'][1]:4.0f}/{d['w'][2]:4.0f}  {lo - K:5.0f}..{hi - K:5.0f} C "
              f"{'/'.join(meas):24s} model {Tl - K:6.0f} C {'/'.join(prim):24s} miss {e:+5.0f} K"
              f"{'' if ok or len(meas) != 1 else '  <- first crystal differs'}")
    print("invariants with compositions: measured T and phases, model liquidus there and its first solids")
    di = []
    for (tag, r), (Tl, prim) in zip(inv.items(), res[len(ms):]):
        T = float(r["T_C"]) + K
        di.append(Tl - T)
        print(f"  {tag}  {r['T_C']} C  {r['result']:42s} model {Tl - K:6.0f} C ({Tl - T:+.0f} K) {'/'.join(prim)}"
              f"{'  (fitted: sapphirine entropy' + (', ternary term)' if term else ')') if tag in ('X', 'W') else ('  (fitted: ternary term)' if term else '  (held out)')}")
    m = np.array(miss)
    print(f"quench-run liquidus misses: n {len(m)}, RMS {np.sqrt(np.mean(m ** 2)):.1f} K, mean {m.mean():+.1f} K; "
          f"first crystal as measured {hits} of {n}")
    return m


if __name__ == "__main__":
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 8)
    term = next((a.split("=")[1] for a in sys.argv if a.startswith("--term=")), None)
    a = next((float(x.split("=")[1]) for x in sys.argv if x.startswith("--a=")), 0.0)
    if "--scan" in sys.argv:
        term, a = scan(w)
    ds = next((float(x.split("=")[1]) for x in sys.argv if x.startswith("--ds=")), None)
    if ds is None:
        ds, each = sapphirine_ds(term, a)
        print(f"sapphirine reaction entropy: X {each['X']:+.2f}, W {each['W']:+.2f}, adopted mean {ds:+.2f} J/K")
    main(ds, w, term, a)
