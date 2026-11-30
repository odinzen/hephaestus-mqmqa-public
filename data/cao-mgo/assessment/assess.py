"""Assess the lime-periclase solid on Doman et al.'s subsolidus gap, then predict the held-out
liquidus, eutectic and solidus from the written CaO-MgO.dat with every phase (general solver).

The liquid is not fitted here: its one Ca-Mg term comes from the shipped CaO-FeO-MgO-SiO2 liquid,
so every liquid-bearing number below is a prediction.
Run:  python assess.py [--fit] [--write]
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "python"))

import build_dat as bd          # noqa: E402
import dataset as ds            # noqa: E402
import lime_periclase as lp     # noqa: E402
import mqmqa                    # noqa: E402
from mqmqa import gem           # noqa: E402

SOLID_NAMES = ["L0a", "L0b", "L1"]
LIQ_NAMES = ["q00", "q10"]
LIQ = "CAO-MGO-LIQUID"


def gap_residuals(p):
    r = []
    for T, w_lime, w_per in ds.GAP:
        g = lp.gap(T + ds.K, list(p))
        if g is None:
            r += [10.0, 10.0]
            continue
        y_per, y_lime = g
        for w, y in ((w_lime, y_lime), (w_per, y_per)):
            r.append(((1 - y) - ds.x_mgo(w)) / ds.sig_x(w))
    return np.array(r)


def fit_solid(p0):
    return least_squares(gap_residuals, p0, x_scale=[2e4, 10.0, 1e4], diff_step=1e-4).x


def liquid_list(q):
    return [(0, 0, q[0], 0.0), (1, 0, q[1], 0.0)]


def scratch(q, solid=None):
    path = Path(tempfile.gettempdir()) / "_cao_mgo_liq.dat"
    bd.build(solid=solid, liquid=liquid_list(q), out=path)
    return path


FITTED = ("liquidus 80 wt% CaO", "liquidus 40 wt% CaO", "liquidus 20 wt% CaO", "eutectic T",
          "eutectic liquid x_Mg")


FITTED_NOW = set(FITTED)


def liquid_residuals(q):
    out = {t: (m, meas, sig) for t, m, meas, sig in predictions(scratch(q), only=FITTED)}
    r = []
    for t in FITTED:
        m, meas, sig = out.get(t, (None, 0, 1))
        r.append(5.0 if m is None else (m - meas) / sig)
    return np.array(r)


JOINT = ("eutectic T", "eutectic liquid x_Mg", "lime at eutectic x_Mg", "periclase at eutectic x_Mg",
         "lime solidus at 2430 C, x_Mg", "periclase solidus at 2530 C, x_Mg", "periclase solidus at 2630 C, x_Mg")


def joint_residuals(v):
    p, q = list(v[:3]), list(v[3:])
    path = Path(tempfile.gettempdir()) / "_cao_mgo_joint.dat"
    bd.build(solid=p, liquid=liquid_list(q), out=path)
    out = {t: (m, meas, sig) for t, m, meas, sig in predictions(path)}
    r = list(gap_residuals(p))
    for t in JOINT:
        m, meas, sig = out.get(t, (None, 0, 1))
        r.append(5.0 if m is None else (m - meas) / sig)
    return np.array(r)


def fit_joint(v0):
    return least_squares(joint_residuals, v0, x_scale=[2e4, 10.0, 1e4, 2e4, 2e4], diff_step=1e-3,
                         max_nfev=60).x


def fit_liquid(q0):
    return least_squares(liquid_residuals, q0, x_scale=[2e4, 2e4], diff_step=1e-3).x


def equilibrium(db, x_mg, T):
    return gem.equilibrium(db, T, {"Ca": 1 - x_mg, "Mg": x_mg, "O": 1.0})


def has_liquid(r):
    return any(s.phase == LIQ for s in r.sets)


def xmg(s):
    return s.x["MG"] / (s.x["MG"] + s.x["CA"])


def bisect(f, lo, hi, tol=0.05):
    flo = f(lo)
    if f(hi) == flo:
        return None
    while hi - lo > tol:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if f(m) == flo else (lo, m)
    return 0.5 * (lo + hi)


def predictions(path, only=None):
    db = mqmqa.Database.read(str(path))
    out = []
    # liquidus: lowest T with no solid
    for w_cao, Tc in ds.LIQUIDUS:
        x = ds.x_mgo(100.0 - w_cao)
        T = bisect(lambda T: all(s.phase == LIQ for s in equilibrium(db, x, T).sets), 2400.0, 3200.0)
        out.append((f"liquidus {w_cao:.0f} wt% CaO", T, Tc + ds.K, ds.SIG_T))
    # eutectic: first liquid on heating at the measured eutectic composition
    xe = ds.x_mgo(ds.EUTECTIC["w_mgo"])
    Te = bisect(lambda T: has_liquid(equilibrium(db, xe, T)), 2200.0, 2900.0)
    out.append(("eutectic T", Te, ds.EUTECTIC["T"] + ds.K, ds.SIG_T))
    r = equilibrium(db, xe, Te + 1.0)
    liq = [s for s in r.sets if s.phase == LIQ]
    sol = [s for s in r.sets if s.phase != LIQ]
    if liq:
        out.append(("eutectic liquid x_Mg", xmg(liq[0]), xe, ds.sig_x(ds.EUTECTIC["w_mgo"])))
    if only:
        return out
    r = equilibrium(db, xe, Te - 1.0)
    ss = sorted((xmg(s) for s in r.sets if s.phase != LIQ))
    if len(ss) == 2:
        out.append(("lime at eutectic x_Mg", ss[0], ds.x_mgo(ds.EUTECTIC_SOLIDS["w_mgo_in_lime"]),
                    ds.sig_x(ds.EUTECTIC_SOLIDS["w_mgo_in_lime"])))
        w = 100.0 - ds.EUTECTIC_SOLIDS["w_cao_in_periclase"]
        out.append(("periclase at eutectic x_Mg", ss[1], ds.x_mgo(w), ds.sig_x(w)))
    # solidus solubilities: the solid in equilibrium with liquid at T, on its own side
    for solid, Tc, w in ds.SOLIDUS:
        T = Tc + ds.K
        x_probe = 0.02 if solid == "lime" else 0.98
        xs = None
        for xb in np.linspace(x_probe, 0.5, 25):
            r = equilibrium(db, xb, T)
            if has_liquid(r) and any(s.phase != LIQ for s in r.sets):
                xs = [xmg(s) for s in r.sets if s.phase != LIQ][0]
                break
        out.append((f"{solid} solidus at {Tc:.0f} C, x_Mg", xs, ds.x_mgo(w), ds.sig_x(w)))
    pure = {}
    for name, x in (("CaO", 1e-6), ("MgO", 1 - 1e-6)):
        pure[name] = bisect(lambda T: has_liquid(equilibrium(db, x, T)), 2500.0, 3300.0)
        out.append((f"{name} melting", pure[name], ds.PURE[name] + ds.K, ds.SIG_T))
    return out


def report(p, q, write=False, label="held out (predicted from the written file, never fitted)"):
    r = gap_residuals(p)
    print("solid, fitted: subsolidus gap, x_Mg (model / measured, residual in sigma)")
    k = 0
    for T, wl, wp in ds.GAP:
        y_per, y_lime = lp.gap(T + ds.K, list(p))
        print(f"  {T:6.0f} C  lime {1 - y_lime:.4f} / {ds.x_mgo(wl):.4f} ({r[k]:+.2f})   "
              f"periclase {1 - y_per:.4f} / {ds.x_mgo(wp):.4f} ({r[k + 1]:+.2f})")
        k += 2
    print(f"  cost {0.5 * float(r @ r):.3f}, RMS {math.sqrt(np.mean(r ** 2)):.2f} sigma")
    path = bd.OUT if write else Path(tempfile.gettempdir()) / "_cao_mgo_assess.dat"
    bd.build(solid=list(p), liquid=liquid_list(q), out=path)
    db = mqmqa.Database.read(str(path))
    for T in (1900.0, 2300.0):
        y_per, y_lime = lp.gap(T, list(p))
        res = equilibrium(db, 0.5, T)
        xs = sorted(xmg(s) for s in res.sets)
        print(f"  file check {T:.0f} K: engine gap {xs[0]:.4f} / {xs[-1]:.4f}, "
              f"fit tool {1 - y_lime:.4f} / {1 - y_per:.4f}")
    errs = {True: [], False: []}
    print(f"liquid terms {[round(v, 1) for v in q]} J; model / measured, error")
    for tag, m, meas, sig in predictions(path):
        held = tag not in FITTED_NOW
        mark = "HELD OUT" if held else "fitted"
        if m is None:
            print(f"  {tag:34s} not found / {meas:.4f}  {mark}")
            continue
        e = (m - meas) / sig
        if "melting" not in tag:
            errs[held].append(e)
        unit = "K" if meas > 10 else ""
        print(f"  {tag:34s} {m:9.4f} / {meas:9.4f} {unit}  {m - meas:+.4f} ({e:+.1f} sigma)  {mark}")
    for held, name in ((False, "fitted"), (True, label)):
        v = errs[held]
        if v:
            print(f"  {name}: RMS {math.sqrt(np.mean(np.square(v))):.2f} sigma over {len(v)}")
    if write:
        print("  wrote", path)


if __name__ == "__main__":
    p = list(lp.L)
    q = [t[2] for t in bd.ASSESSED_EXCESS] + [0.0] * (2 - len(bd.ASSESSED_EXCESS))
    for arg in sys.argv:
        if arg.startswith("--p0="):
            p = [float(v) for v in arg[5:].split(",")]
        if arg.startswith("--q0="):
            q = [float(v) for v in arg[5:].split(",")]
    if "--baseline" in sys.argv:
        q = [bd.QUATERNARY_CAMG[0], 0.0]
    if "--fit-solid" in sys.argv:
        p = list(fit_solid(p))
    if "--joint" in sys.argv or "--fit-joint" in sys.argv:
        FITTED_NOW.clear()
        FITTED_NOW.update(JOINT)
    if "--fit-joint" in sys.argv:
        v = fit_joint(p + q)
        p, q = list(v[:3]), list(v[3:])
    if "--fit-liquid" in sys.argv:
        bd.lp.L = list(p)
        q = list(fit_liquid(q))
    print("solid:", dict(zip(SOLID_NAMES, [round(float(v), 4) for v in p])),
          " liquid:", dict(zip(LIQ_NAMES, [round(float(v), 4) for v in q])))
    report(p, q, write="--write" in sys.argv)
