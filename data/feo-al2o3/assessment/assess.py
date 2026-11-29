"""Assess FeO-Al2O3 under iron saturation (dataset.py) on the shared end members of build_dat.py.

The parameters are fitted in the order the predictive-assessment rule gives, each stage on its own
measurements with everything before it held fixed:

  1. hercynite: TKV's enthalpy, imported from data/spinel/endmembers.py. `--stage=herc` prints the constant
     shift that would put it on Elrefaie & Smeltzer's EMF; it is not applied (PROVENANCE.md);
  2. solids: from the measured solubilities, with the shared AL2_3O (rock salt) and AL8_3O4 (spinel)
     species fixed by data/mgo-al2o3: the wustite Fe-Al interaction (a), FeO in corundum (a, b) and
     the spinel's Fe-defect interaction (a, b);
  3. liquid: the excess, enthalpy terms only (no mixing-enthalpy data exist for this melt), from the
     Fischer & Hoffmann 1956 liquidus and invariants.

A liquidus point is scored by the driving force of its primary solid against the liquid tangent at
the measured (x, T), turned into kelvin by that driving force's own temperature slope there. Rows
marked held_out are never fitted, but they were looked at in choosing between fits, so they are not a
clean held-out test (PROVENANCE.md). validate.py recomputes everything from the written file with all
phases. The (0,1) liquid term equals (0,0) minus (1,0), so single coefficients are not determined.

Run:  python assess.py --stage=herc|solids|liquid [--fit] [--write]
"""
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "python"))

import build_dat as bd                               # noqa: E402
import dataset as ds                                 # noqa: E402
import phase_diagram as pdg                          # noqa: E402

STAGE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--stage=")), "liquid")
TERMS = [(0, 0), (1, 0), (0, 3)]
# --terms=00,10,01,02 picks the liquid terms (p, q) for a trial fit
_t = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--terms=")), None)
if _t:
    TERMS = [(int(k[0]), int(k[1])) for k in _t.split(",")]


def set_liquid(v):
    bd.ASSESSED_EXCESS = [(p, q, a, 0.0) for (p, q), a in zip(TERMS, v)]


def set_solids(v):
    wl, ca, cb, sa, sb = v
    bd.WUSTITE_FE_AL_L = (wl, 0.0)
    bd.CORUNDUM_FEO = (ca, cb)
    bd.SPINEL_FE_DEFECT_L = (sa, sb)


def liquid_now():
    have = {(p, q): a for p, q, a, _ in bd.ASSESSED_EXCESS}
    return [have.get(t, -2000.0) for t in TERMS]     # a new term starts off zero so the fit sees it


def solids_now():
    return [bd.WUSTITE_FE_AL_L[0], *bd.CORUNDUM_FEO, *bd.SPINEL_FE_DEFECT_L]


def write_scratch():
    path = Path(tempfile.gettempdir()) / f"_feo_al2o3_assess_{os.getpid()}.dat"
    bd.build(out=path)
    return pdg.Liquid(path)


def driving_force(liq, phase, x, T, h=1e-4):
    """Lowest G of the solid above the liquid tangent at (x, T), J per cation; < 0: solid wins."""
    lo, hi = max(x - h, 1e-7), min(x + h, 1 - 1e-7)
    gl = liq.g(x, T)
    slope = (liq.g(hi, T) - liq.g(lo, T)) / (hi - lo)
    xs, gs = pdg.solid_curve(phase, T, n=160)
    return float(np.min(gs - (gl + slope * (xs - x))))


_SLOPE = {}


def _df_slope(liq, phase, x, T, key):
    """d(driving force)/dT at the measured point, J/K per cation, frozen at first use so the kelvin
    weighting does not move during the fit."""
    if key not in _SLOPE:
        _SLOPE[key] = max((driving_force(liq, phase, x, T + 5.0)
                           - driving_force(liq, phase, x, T - 5.0)) / 10.0, 5.0)
    return _SLOPE[key]


def liquidus_T(liq, phase, x, lo=1300.0, hi=2400.0):
    """Liquidus of `phase` alone at x (its driving force zero), by bisection; None if none."""
    f = lambda T: driving_force(liq, phase, x, T)
    flo = f(lo)
    if flo * f(hi) > 0:
        return None
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if fm * flo > 0:
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def dg_hercynite(T):
    """Model dG(FeO + Al2O3 = FeAl2O4) from the end members the builder writes, J."""
    g = lambda n: pdg.solid_gibbs_per_formula_unit(n, T)[0] * pdg.UNITS[n]
    return g("Herc(FeAl2O4)") - g("Wus(FeO)") - 2.0 * g("Cor(AlO1.5)")


# (dataset rows, the saturating pair FeO-side first, which end is the measured phase)
_SOL_SETS = [(ds.WUSTITE_SOL, ("WUSTITE", "SPINEL"), 0), (ds.CORUNDUM_SOL, ("SPINEL", "CORUNDUM"), 1),
             (ds.SPINEL_SOL, ("SPINEL", "CORUNDUM"), 0)]


def solubilities(held_out):
    """[(row, model x of the measured phase at saturation with its neighbour)]."""
    out = []
    for rows, pair, end in _SOL_SETS:
        for d in rows:
            if d["held_out"] == held_out:
                tp = pdg.two_solid_tangent(*pair, d["T"])
                out.append((d, tp[end] if tp else float("nan")))
    return out


def res_solids(v):
    set_solids(v)
    r = []
    for d, m in solubilities(held_out=False):
        if "upper" in d:                       # a bound: only an excess beyond it counts
            r.append(max(m - d["upper"], 0.0) / d["sigx"])
        else:
            r.append((m - d["x"]) / d["sigx"])
    return np.array(r)


def res_liquid(v, held_out=False):
    set_liquid(v)
    liq = write_scratch()
    r = []
    for pt in ds.LIQUIDUS:
        if pt["held_out"] != held_out or pt["x"] == 0.0:     # pure FeO is the end member's melting
            continue
        s = _df_slope(liq, pt["solid"], pt["x"], pt["T"], pt["id"])
        r.append(-driving_force(liq, pt["solid"], pt["x"], pt["T"]) / s / pt["sigT"])
    if held_out:
        return np.array(r)
    for inv in ds.INVARIANTS:
        if inv["kind"] == "eutectic":
            for sol in inv["solids"]:
                s = _df_slope(liq, sol, inv["x"], inv["T"], inv["id"] + sol)
                r.append(driving_force(liq, sol, inv["x"], inv["T"]) / s / inv["sigT"])
        else:
            s = _df_slope(liq, "SPINEL", inv["x"], inv["T"], inv["id"])
            r.append(driving_force(liq, "SPINEL", inv["x"], inv["T"]) / s / inv["sigT"])
    return np.array(r)


def herc_shift():
    """Constant enthalpy shift putting the shipped hercynite on the EMF, J (equal weights)."""
    return float(np.mean([d["dG"] - dg_hercynite(d["T"]) for d in ds.HERCYNITE_DG]))


def report():
    liq = write_scratch()
    print("liquid terms", [round(v, 1) for v in liquid_now()], " solids", [round(v, 2) for v in solids_now()])
    print("\nliquidus of the measured primary solid alone, K: id, x, measured, model, miss")
    miss = {False: [], True: []}
    for pt in ds.LIQUIDUS:
        tm = liquidus_T(liq, pt["solid"], pt["x"])
        m = None if tm is None else tm - pt["T"]
        if m is not None and pt["x"] > 0:
            miss[pt["held_out"]].append(m)
        print(f"  {pt['id']:32s} {pt['x']:.4f} {pt['T']:7.1f} {'none' if tm is None else f'{tm:7.1f}'} "
              f"{'' if m is None else f'{m:+6.1f}'} {'HELD OUT' if pt['held_out'] else ''}")
    rms = lambda v: float(np.sqrt(np.mean(np.square(v)))) if v else float("nan")
    print(f"  fitted RMS {rms(miss[False]):.1f} K over {len(miss[False])}, held-out RMS "
          f"{rms(miss[True]):.1f} K over {len(miss[True])}")
    print("\nsolubilities, x_AlO1.5 of the measured phase: id, T, measured, model")
    for held in (False, True):
        for d, m in solubilities(held):
            print(f"  {d['id']:40s} {d['T']:6.0f} {d['x']:.4f} {m:.4f} {'HELD OUT' if held else ''}")
    print("\nhercynite dG(FeO + Al2O3 = FeAl2O4), kJ: T, model, measured")
    for d in ds.HERCYNITE_DG:
        print(f"  {d['T']:.0f} {dg_hercynite(d['T']) / 1e3:8.2f} {d['dG'] / 1e3:8.2f}")
    b = ds.FH1955_BOUND
    print(f"  1773 model {dg_hercynite(b['T']) / 1e3:.2f}; Fischer & Hoffmann 1955 bound "
          f"{b['lo'] / 1e3:.1f} to {b['hi'] / 1e3:.1f}")


if __name__ == "__main__":
    if STAGE == "herc":
        print(f"hercynite enthalpy shift onto the EMF: {herc_shift():+.1f} J")
    elif "--fit" in sys.argv and STAGE == "solids":
        # a parameter at zero gives the fit no step: unset interactions start at a modest value
        p0 = [v if v else d for v, d in zip(solids_now(), (10000.0, 5000.0, 10.0, 20000.0, -5.0))]
        r = least_squares(res_solids, p0, x_scale=[2e4, 2e4, 10.0, 2e4, 10.0], diff_step=1e-3)
        print("cost", round(r.cost, 3), "solids", [round(v, 2) for v in r.x])
        set_solids(r.x)
    elif "--fit" in sys.argv and STAGE == "liquid":
        r = least_squares(res_liquid, liquid_now(), x_scale=[2e4] * len(TERMS), diff_step=1e-3)
        print("cost", round(r.cost, 3), "liquid", [round(v, 2) for v in r.x])
        set_liquid(r.x)
    report()
