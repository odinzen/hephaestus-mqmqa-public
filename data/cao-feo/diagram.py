"""The CaO-FeO diagram under iron saturation, computed from the written CaO-FeO.dat with all its
phases (gem, the engine's general equilibrium), and the invariants PROVENANCE.md quotes.

Run:  python diagram.py [--dat other.dat] [--plot out.png]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402

DAT = HERE / "CaO-FeO.dat"
LIQ, SS = "CAO-FEO-LIQUID", "LIME_WUSTITE"


def sets(db, T, x):
    """Stable phases at T and bulk x_FeO (iron spectating), as [(phase, x_FeO)]."""
    r = gem.equilibrium(db, T, {"CA": 1.0 - x, "FE": x, "O": 1.0})
    return sorted((s.phase, 2.0 * s.x.get("FE", 0.0)) for s in r.sets)


def ties(db, T, n=50):
    """The two-phase tie lines found at T, as {(phase_lo, phase_hi): (x_lo, x_hi)}."""
    out = {}
    for x in np.linspace(0.01, 0.99, n):
        s = sets(db, T, x)
        if len(s) == 2:
            (p1, x1), (p2, x2) = sorted(s, key=lambda t: t[1])
            key = tuple("LIME" if (k == SS and xx < 0.5) else "WUSTITE" if k == SS else "L"
                        for k, xx in ((p1, x1), (p2, x2)))
            out[key] = (round(x1, 4), round(x2, 4))
    return out


def eutectic(db, lo=1300.0, hi=1500.0):
    """Lowest temperature at which any liquid is stable on the join (bisection), with the
    liquid composition there."""
    xs = np.linspace(0.30, 0.90, 61)

    def liquid_at(T):
        for x in xs:
            for p, xl in sets(db, T, x):
                if p == LIQ:
                    return xl
        return None
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if liquid_at(mid) is not None else (mid, hi)
    return hi, liquid_at(hi)


def main():
    dat = sys.argv[sys.argv.index("--dat") + 1] if "--dat" in sys.argv else str(DAT)
    db = mqmqa.Database.read(dat)
    Te, xe = eutectic(db)
    below = ties(db, Te - 0.5)
    print(f"eutectic L = lime + calciowustite: {Te:.1f} K, liquid x_FeO {xe:.3f}; "
          f"solids just below {below.get(('LIME', 'WUSTITE'))}")
    print("\n   T     lime + L (x_lime, x_L)    L + wustite (x_L, x_wus)    lime + wustite")
    rows = []
    for T in (1273.15, 1373.15, 1400.0, 1450.0, 1473.15, 1500.0, 1550.0, 1573.15, 1600.0, 1640.0,
              1673.15, 1723.15, 1823.15, 1873.15, 2000.0, 2200.0, 2500.0):
        t = ties(db, T)
        rows.append((T, t))
        f = lambda k: f"{t[k][0]:.3f} / {t[k][1]:.3f}" if k in t else "      -      "
        print(f"  {T:6.1f}   {f(('LIME', 'L')):24s}  {f(('L', 'WUSTITE')):24s}  {f(('LIME', 'WUSTITE'))}")
    if "--plot" in sys.argv:
        plot(db, Path(sys.argv[sys.argv.index("--plot") + 1]), Te, xe)


def plot(db, out, Te, xe):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pts = {"lime": [], "liq_l": [], "liq_w": [], "wus": [], "gap_l": [], "gap_w": []}
    for T in np.arange(1000.0, 2601.0, 20.0):
        t = ties(db, T, n=60)
        if ("LIME", "L") in t:
            pts["lime"].append((t[("LIME", "L")][0], T)); pts["liq_l"].append((t[("LIME", "L")][1], T))
        if ("L", "WUSTITE") in t:
            pts["liq_w"].append((t[("L", "WUSTITE")][0], T)); pts["wus"].append((t[("L", "WUSTITE")][1], T))
        if ("LIME", "WUSTITE") in t:
            pts["gap_l"].append((t[("LIME", "WUSTITE")][0], T)); pts["gap_w"].append((t[("LIME", "WUSTITE")][1], T))
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    for k, st in (("liq_l", "k-"), ("liq_w", "k-"), ("lime", "b-"), ("wus", "b-"), ("gap_l", "b--"), ("gap_w", "b--")):
        if pts[k]:
            a = np.array(pts[k]); ax.plot(a[:, 0], a[:, 1], st, lw=1.4)
    ax.axhline(Te, color="0.5", lw=0.8)
    sys.path.insert(0, str(HERE / "assessment"))
    import dataset as ds
    for d in ds.LIME_LIQUIDUS_FIT:
        ax.plot(d["x"], d["T"], "o", color="tab:red", ms=6, label="fitted: lime + liquid")
    for d in ds.LIME_SOLIDUS_FIT:
        ax.plot(d["x"], d["T"], "s", color="tab:red", ms=5, label="fitted: lime limit with liquid")
    g = ds.GAP_FIT
    ax.plot([g["x_lo"], g["x_hi"]], [g["T"], g["T"]], "^", color="tab:red", ms=6, label="fitted: solid gap")
    for d in ds.LIME_LIQUIDUS_HELD:
        ax.plot(d["x"], d["T"], "o", mfc="none", color="tab:green", ms=7, label="held out: lime + liquid")
    h = ds.LIME_LIMIT_HELD
    ax.plot(h["x"], h["T"], "s", mfc="none", color="tab:green", ms=7, label="held out: lime limit")
    import blind_test as bt
    for name, w, t_lo, t_hi, solid in bt.TABLE_V:
        ax.plot(bt.x_feo(w), 0.5 * (t_lo + t_hi) + bt.K, "D", mfc="none", color="tab:purple", ms=5,
                label="blind test: Allen & Snow liquidus")
    hnd, lab = ax.get_legend_handles_labels()
    keep = dict(zip(lab, hnd))
    ax.legend(keep.values(), keep.keys(), fontsize=7, loc="upper right")
    ax.set_xlim(0, 1); ax.set_ylim(1000, 2600)
    ax.set_xlabel("x(FeO), total iron as FeO"); ax.set_ylabel("T (K)")
    ax.set_title("CaO-FeO Under Iron Saturation")
    fig.tight_layout(); fig.savefig(out, dpi=150)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
