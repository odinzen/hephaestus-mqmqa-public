"""Liquidus and primary phase of the three iron-bearing aluminium ternaries, predicted from the
five-oxide file alone. No measurements of these melts are on the shelf, so nothing here is fitted;
the numbers are predictions to be scored once data arrive.

Grid: cation fractions in steps of 1/N with every oxide present. FeO is written stoichiometric,
so iron metal appears where wustite or the melt takes less oxygen (iron saturation); iron phases
do not count as the primary solid.
Phase inventory and its limit: Fe-cordierite (Fe2Al4Si5O18), which has a small primary field in
FeO-Al2O3-SiO2 near 1200 C, is not in the file (no assessed data on the shelf).
Run:  python predict_fe_ternaries.py [FeO-Al2O3-SiO2|FeO-MgO-Al2O3|CaO-FeO-Al2O3] [--n=10] [--workers=6]
Writes predictions/<system>.csv.
"""
import csv
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))

DAT = HERE / "CaO-FeO-MgO-Al2O3-SiO2.dat"
SYSTEMS = {"FeO-Al2O3-SiO2": ("FE", "AL", "SI"), "FeO-MgO-Al2O3": ("FE", "MG", "AL"),
           "CaO-FeO-Al2O3": ("CA", "FE", "AL")}
VALENCE = {"CA": 1.0, "FE": 1.0, "MG": 1.0, "AL": 1.5, "SI": 2.0}
IRON = {"FE_FCC", "FE_LIQUID"}
T_LO, T_HI, TOL = 1200.0, 2600.0, 1.0

_db = None


def _init():
    global _db
    import mqmqa
    _db = mqmqa.Database.read(str(DAT))


def solids(T, x):
    from mqmqa import gem
    el = dict(x, O=sum(VALENCE[k] * v for k, v in x.items()))
    r = gem.equilibrium(_db, T, el)
    return sorted({s.phase for s in r.sets
                   if "LIQUID" not in s.phase and s.phase not in IRON and s.amount > 1e-9})


def liquidus(x):
    try:
        if solids(T_HI, x):
            return T_HI, solids(T_HI, x)
        if not solids(T_LO, x):
            return T_LO, []
        lo, hi = T_LO, T_HI
        while hi - lo > TOL:
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if solids(m, x) else (lo, m)
        return hi, solids(lo, x)
    except Exception as exc:          # a failed point is written as failed, not dropped
        return None, [repr(exc)]


def grid(cats, n):
    return [{cats[0]: i / n, cats[1]: j / n, cats[2]: (n - i - j) / n}
            for i in range(1, n) for j in range(1, n - i)]


def main(system, n, workers):
    xs = grid(SYSTEMS[system], n)
    with Pool(workers, initializer=_init) as pool:
        res = pool.map(liquidus, xs, chunksize=1)
    out = HERE / "predictions" / f"{system}.csv"
    out.parent.mkdir(exist_ok=True)
    cats = SYSTEMS[system]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([f"x_{c}" for c in cats] + ["liquidus_K", "primary"])
        for x, (T, ph) in zip(xs, res):
            w.writerow([f"{x[c]:.4f}" for c in cats] + ["" if T is None else f"{T:.1f}", "/".join(ph)])
    ok = [(T, x, ph) for x, (T, ph) in zip(xs, res) if T is not None]
    fields = {}
    for _, _, ph in ok:
        for p in ph:
            fields[p] = fields.get(p, 0) + 1
    T, x, ph = min(ok, key=lambda t: t[0])
    print(f"{system}: {len(ok)} of {len(xs)} points solved; primary fields {fields}")
    print(f"  lowest liquidus on the grid {T - 273.15:.0f} C at "
          + ", ".join(f"x_{c} {x[c]:.2f}" for c in cats) + f" ({'/'.join(ph)})")
    print(f"  wrote {out}")


if __name__ == "__main__":
    n = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--n=")), 10)
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 6)
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(SYSTEMS)
    for s in names:
        main(s, n, w)
