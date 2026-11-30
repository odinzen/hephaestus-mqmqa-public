"""Lime-periclase (Ca,Mg)O: the rock-salt solid solution between lime and periclase, with a wide
miscibility gap (Doman et al. 1963).

Per mole of (Ca,Mg)O, one metal site:

    G = y G(CaO) + (1 - y) G(MgO) + RT (y ln y + (1 - y) ln(1 - y))
        + y (1 - y) [L0 + L1 (2y - 1)],        y = y_Ca, L0 = a0 + b0 T

G(CaO) is the lime of data/cao-sio2 and G(MgO) the periclase of data/mgo-sio2, the solids those
binaries are assessed on. The file writes it as a species solution (RKMP) with species CAO and
MGO, the names the other rock-salt files use, listed alphabetically so that L1 multiplies
(y_CAO - y_MGO) for every reader. L0 and L1 are assessed in assessment/assess.py.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

_D = Path(__file__).resolve().parents[1]


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, _D / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


_cao = _load("lp_cao_bd", "cao-sio2/build_dat.py")
_mgo = _load("lp_mgo_bd", "mgo-sio2/build_dat.py")

R = 8.3145
NAME = "LIME_PERICLASE"
# L0 = a + b T and L1 (constant), J per mole of (Ca,Mg)O; assessed 2026-11-26 (assessment/assess.py)
L = [98882.2905, -16.9753, -14867.5797]


def coeffs(name):
    """Six Gibbs coefficients (1, T, TlnT, T^2, T^3, 1/T) of CAO (lime) or MGO (periclase)."""
    src, ox = (_cao, _cao.OXIDES["CaO"]) if name == "CAO" else (_mgo, _mgo.OXIDES["MgO"])
    return list(src.solid_gibbs_coeffs(ox["dHf"], ox["S298"], ox["a"], ox["b"], ox["c"]))


def g_end(name, T):
    c = coeffs(name)
    return c[0] + c[1] * T + c[2] * T * math.log(T) + c[3] * T * T + c[4] * T ** 3 + c[5] / T


def gibbs(y, T, params=None):
    """G per mole of (Ca,Mg)O at y = y_Ca."""
    l0, l1 = _lk(T, params)
    ideal = sum(v * math.log(v) for v in (y, 1 - y) if v > 0.0)
    return (y * g_end("CAO", T) + (1 - y) * g_end("MGO", T) + R * T * ideal
            + y * (1 - y) * (l0 + l1 * (2 * y - 1)))


def _lk(T, params=None):
    a0, b0, a1 = params or L
    return a0 + b0 * T, a1


def dgdy(y, T, params=None):
    l0, l1 = _lk(T, params)
    return (g_end("CAO", T) - g_end("MGO", T) + R * T * math.log(y / (1 - y))
            + l0 * (1 - 2 * y) + l1 * (6 * y - 6 * y * y - 1))


def gap(T, params=None):
    """(y_Ca of the periclase side, y_Ca of the lime side) on the common tangent, or None."""
    p = params or L
    ys = np.linspace(1e-6, 1 - 1e-6, 4001)
    g = np.array([gibbs(y, T, p) for y in ys])
    # lower convex hull; the widest step is the gap
    hull = [0]
    for k in range(1, len(ys)):
        while len(hull) >= 2:
            i, j = hull[-2], hull[-1]
            if (g[j] - g[i]) * (ys[k] - ys[i]) >= (g[k] - g[i]) * (ys[j] - ys[i]):
                hull.pop()
            else:
                break
        hull.append(k)
    w, a, b = max((ys[j] - ys[i], ys[i], ys[j]) for i, j in zip(hull, hull[1:]))
    if w < 5 * (ys[1] - ys[0]):
        return None
    # refine: equal slopes and the common tangent
    for _ in range(50):
        s = (gibbs(b, T, p) - gibbs(a, T, p)) / (b - a)
        fa = lambda y: dgdy(y, T, p) - s
        try:
            a2 = brentq(fa, 1e-9, min(a + 0.2, 0.5))
            b2 = brentq(fa, max(b - 0.2, 0.5), 1 - 1e-9)
        except ValueError:
            break
        if abs(a2 - a) + abs(b2 - b) < 1e-10:
            a, b = a2, b2
            break
        a, b = a2, b2
    return a, b


def rkmp_block(elements, params=None):
    """The RKMP species block in the element order `elements` (upper case symbols)."""
    a0, b0, a1 = params or L
    stoich = {"CAO": {"CA": 1.0, "O": 1.0}, "MGO": {"MG": 1.0, "O": 1.0}}
    out = [f" {NAME}", " RKMP"]
    for sp in ("CAO", "MGO"):
        out += [f" {sp}", "   1   1   " + "   ".join(f"{stoich[sp].get(e, 0.0):.15f}" for e in elements),
                "  6000.0000   " + "   ".join(f"{v:.12E}" for v in coeffs(sp))]
    orders = [[a0, b0, 0, 0, 0, 0]] + ([[a1, 0, 0, 0, 0, 0]] if a1 else [])
    out += ["   2", f"   1   2   {len(orders)}"]
    out += ["  " + "   ".join(f"{v:.12E}" for v in row) for row in orders]
    out.append("   0")
    return out
