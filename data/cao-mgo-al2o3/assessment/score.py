"""Score a CaO-MgO-Al2O3 liquid against Rankin & Merwin 1916 (rankin_merwin_1916.csv, read twice).

For every composition the model's liquidus and primary solid are found on the five-oxide file with
Fe and Si absent (general solver, bisection on "a solid is present"). Compared with:
  - Tables I-VIII: glass + one crystal at T, so the liquidus lies above T and that crystal is the
    primary phase;
  - Tables IX-XII: glass above, glass + crystal below: a liquidus bracket and the primary phase;
  - Table XIII: two crystals with glass at the lower temperature of a boundary-curve pair;
  - the six invariant points (text pp. 581-583): the model's liquidus at their compositions.
Rankin & Merwin's 5CaO.3Al2O3 is Ca12Al14O33, which the dry CaO-Al2O3 assessment leaves out
(it needs water to be stable); compositions in its field are scored for temperature only.
Rows whose printed composition does not add to 100 within 1 wt% are misprints and are skipped
(Table I 62/37/7, Table III 48/48.5/5.5, Table XIII 37/58.5/45; the invariant point 1 sums to 101.0).
Rule 2 scores the file with Ca12Al14O33 (build_dat.build(air=True)), Rankin & Merwin having worked
in air; its fields are then counted on their own line.
Run:  python score.py [DAT] [--workers=N]
"""
import csv
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "python"))

K = 273.15
M = {"CaO": 56.077, "MgO": 40.304, "Al2O3": 101.961}
T_LO, T_HI = 1500.0, 2700.0
NAME = {"CaO": "lime", "MgO": "periclase", "3CaO.Al2O3": "C3A", "5CaO.3Al2O3": "C12A7",
        "CaO.Al2O3": "CA", "3CaO.5Al2O3": "CA2", "MgO.Al2O3": "SPINEL", "Al2O3": "CORUNDUM",
        "beta-Al2O3": "CA6"}


def cations(cao, al2o3, mgo):
    n = {"Ca": cao / M["CaO"], "Al": 2 * al2o3 / M["Al2O3"], "Mg": mgo / M["MgO"]}
    s = sum(n.values())
    return {k: v / s for k, v in n.items()}


def amounts(x):
    return {"Ca": x["Ca"], "Mg": x["Mg"], "Al": x["Al"], "O": x["Ca"] + x["Mg"] + 1.5 * x["Al"]}


_db = None


def _init(path):
    global _db
    import mqmqa
    _db = mqmqa.Database.read(path)


def solids(T, x):
    from mqmqa import gem
    r = gem.equilibrium(_db, T, amounts(x))
    out = []
    for s in r.sets:
        if "LIQUID" in s.phase:
            continue
        if s.phase == "HALITE":
            out.append("lime" if s.x.get("CA", 0) > s.x.get("MG", 0) else "periclase")
        else:
            out.append(s.phase)
    return sorted(set(out))


def liquidus(x):
    """(T_liquidus, primary solid) by bisection; T_HI if solid at T_HI."""
    lo, hi = T_LO, T_HI
    if solids(hi, x):
        return hi, solids(hi, x)
    if not solids(lo, x):
        return lo, []
    while hi - lo > 0.5:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if solids(m, x) else (lo, m)
    return hi, solids(lo, x)


def rows():
    return list(csv.DictReader(open(HERE.parent / "rankin_merwin_1916.csv", encoding="utf-8")))


def primary_of(result):
    r = result.replace("glass +", "").replace("Glass +", "").strip()
    return [NAME.get(p.strip(), p.strip()) for p in r.split(" + ")] if r and r.lower() != "glass" else []


def targets():
    """{composition: dict(lo=K, hi=K, primary=set, src=[...])}"""
    t = {}
    for r in rows():
        if r["kind"] not in ("quench_limit", "quench_pair", "invariant_point"):
            continue
        c = (float(r["cao_wt"]), float(r["al2o3_wt"]), float(r["mgo_wt"]))
        if abs(sum(c) - 100.0) > 1.05:
            continue               # misprinted compositions (both readings flag them)
        d = t.setdefault(c, dict(lo=0.0, hi=1e9, primary=set(), src=set(), inv=None))
        d["src"].add(r["table"])
        T = float(r["T_C"]) + K
        if r["kind"] == "invariant_point":
            d["inv"] = (T, r["field"])
            continue
        ph = primary_of(r["result"])
        if ph:
            d["lo"] = max(d["lo"], T)
            if len(ph) == 1 and r["table"] != "XIII":
                d["primary"].add(ph[0])
        else:
            d["hi"] = min(d["hi"], T)
    return t


def main(path, workers=8):
    t = targets()
    comps = list(t)
    xs = [cations(*c) for c in comps]
    with Pool(workers, initializer=_init, initargs=(str(path),)) as pool:
        res = pool.map(liquidus, xs, chunksize=1)
    miss, every, hits, n_prim, inv = [], [], 0, 0, []
    n_c12, hits_c12 = 0, 0
    for c, (Tl, prim) in zip(comps, res):
        d = t[c]
        if d["inv"]:
            inv.append((c, d["inv"], Tl, prim))
            continue
        lo, hi = d["lo"], d["hi"]
        e = 0.0 if lo <= Tl <= hi else (Tl - hi if Tl > hi else Tl - lo)
        every.append(e)
        if hi < 1e8:                       # a real bracket
            miss.append(e)
        elif Tl < lo:                      # only a lower bound: count a miss below it
            miss.append(e)
        meas = d["primary"] - {"C12A7"}
        if meas:
            n_prim += 1
            hits += bool(set(prim) & meas)
        elif "C12A7" in d["primary"]:
            # Rankin & Merwin's C12A7 field: scored apart, counted only when the file carries it
            n_c12 += 1
            hits_c12 += "C12A7" in prim
        mark = "" if (not meas or set(prim) & meas) else "  <- primary differs"
        print(f"  {c[0]:5.1f}/{c[1]:5.1f}/{c[2]:5.1f} {','.join(sorted(d['src'])):10s} "
              f"meas {lo - K:6.0f}..{'' if hi > 1e8 else f'{hi - K:.0f}':>5s} C {'/'.join(sorted(d['primary']))}"
              f"  model {Tl - K:6.0f} C {'/'.join(prim)}  miss {e:+.0f} K{mark}")
    print("invariant points: measured T, model liquidus at that composition and its first solids")
    for c, (T, f), Tl, prim in inv:
        print(f"  {f:8s} {c[0]:5.1f}/{c[1]:5.1f}/{c[2]:5.1f} {T - K:6.0f} C  model {Tl - K:6.0f} C "
              f"({Tl - T:+.0f} K) {'/'.join(prim)}")
    m = np.array(miss)
    print(f"liquidus misses outside the measured brackets: n {len(m)}, RMS {np.sqrt(np.mean(m ** 2)):.1f} K, "
          f"mean {m.mean():+.1f} K, worst {np.abs(m).max():.0f} K")
    # the count above depends on the model (a one-sided bound only counts when it is missed), so
    # the comparable figure is over every composition, a hit counting as 0
    a = np.array(every)
    print(f"over all {len(a)} quench compositions (inside the bound = 0): RMS {np.sqrt(np.mean(a ** 2)):.1f} K")
    print(f"primary phase as measured: {hits} of {n_prim} (C12A7 fields not counted)")
    print(f"C12A7 fields (right only with Ca12Al14O33 in the file, the air runs): {hits_c12} of {n_c12}")
    di = np.array([Tl - T for _, (T, _), Tl, _ in inv])
    print(f"invariant compositions: model liquidus minus invariant T, mean {di.mean():+.0f} K, RMS {np.sqrt(np.mean(di ** 2)):.0f} K")
    return m, hits, n_prim


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 8)
    main(args[0] if args else ROOT / "data" / "slag5" / "CaO-FeO-MgO-Al2O3-SiO2.dat", w)
