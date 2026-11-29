"""CaO-FeO liquid and lime-wustite machinery for the assessment and the fit-tool guard.

Energies are per mole of oxide formula unit (CaO or FeO, two atoms each) on the axis
x = x_FeO, so liquid and solid share one x-G plane. The liquid is evaluated from the engine's
quadruplet energies of a written .dat (mqmqa.equilibrium.build_inputs), minimized exactly over
its one internal variable (the (Ca,Fe/O,O) fraction), as data/feo-sio2/_activity.py does; the
solid is lime_wustite.py, the function the builder writes.
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar, fsolve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))

from mqmqa import equilibrium as eq  # noqa: E402

_spec = importlib.util.spec_from_file_location("cf_build_dat", HERE / "build_dat.py")
bd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bd)
lw = bd.lw

R = 8.3145
COMPONENTS = ["CA", "FE", "O"]
LIQUID = "CAO-FEO-LIQUID"

# fit-tool solids: name -> x_FeO of the lime-wustite end member
SOLIDS = {"CaO(lime)": 0.0, "FeO(wustite)": 1.0}


def solid_gibbs_per_formula_unit(name, T):
    """Solid Gibbs per mole of oxide formula unit and its x_FeO."""
    x = SOLIDS[name]
    return lw.g_end("FEO" if x else "CAO", T), x


def g_solid(x, T, params=None):
    """Lime-wustite G per formula unit at x_FeO."""
    return lw.gibbs(1.0 - x, T, params)


def mu_solid(x, T, params=None):
    """(mu_CaO, mu_FeO) in lime-wustite at x_FeO."""
    g_ca, g_fe = lw.ln_gamma(1.0 - x, T, params)
    return (lw.g_end("CAO", T) + R * T * (math.log(1.0 - x) + g_ca),
            lw.g_end("FEO", T) + R * T * (math.log(x) + g_fe))


class Liquid:
    """The liquid of one .dat at one temperature."""

    def __init__(self, db, T):
        self.T = T
        self.inp = eq.build_inputs(db, db.phase_index(LIQUID), T, components=COMPONENTS)
        Za, Zb = self.inp["Za"], self.inp["Zb"]
        # cation moles are linear in the quadruplet fractions (Ca,Ca), (Ca,Fe), (Fe,Fe)
        self._c = (1.0 / Za[0] + 1.0 / Zb[0], 1.0 / Za[1], 1.0 / Za[2] + 1.0 / Zb[2], 1.0 / Zb[1])
        self.g_pure = (self.gm(1e-12), self.gm(1.0 - 1e-12))

    def _quads(self, x, X1):
        cA0, aA, cB2, aB = self._c
        X2 = (x * cA0 * (1.0 - X1) + X1 * (x * aA - (1.0 - x) * aB)) / ((1.0 - x) * cB2 + x * cA0)
        return np.array([1.0 - X1 - X2, X1, X2])

    def gm(self, x):
        """G per formula unit at x_FeO."""
        x = min(max(x, 1e-12), 1.0 - 1e-12)
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            X = self._quads(x, mid)
            lo, hi = (mid, hi) if X[0] >= 0 and X[2] >= 0 else (lo, mid)
        top = max(lo - 1e-13, 1e-14)

        def obj(X1):
            X = np.clip(self._quads(x, X1), 1e-300, None)
            return eq.gibbs_per_quad(self.inp, X) / sum(eq.element_moles(self.inp, X).values())
        r = minimize_scalar(obj, bounds=(0.0, top), method="bounded", options={"xatol": 1e-13})
        return 2.0 * r.fun

    def mu(self, x, h=1e-5):
        """(mu_CaO, mu_FeO) at x_FeO, by the tangent of G(x)."""
        lo, hi = max(x - h, 1e-9), min(x + h, 1.0 - 1e-9)
        g, s = self.gm(x), (self.gm(hi) - self.gm(lo)) / (hi - lo)
        return g - x * s, g + (1.0 - x) * s

    def ln_a(self, x):
        """(ln a_CaO, ln a_FeO), pure liquids as reference."""
        m = self.mu(x)
        return tuple((m[i] - self.g_pure[i]) / (R * self.T) for i in range(2))


def liquid_solid_tie(liq, T, x_liq0, x_sol0, params=None):
    """Lime-wustite and liquid in equilibrium at T: (x_liq, x_solid) with equal chemical
    potentials of both oxides, or None without a solution."""
    def f(v):
        xl, xs = (min(max(u, 1e-6), 1 - 1e-6) for u in v)
        ml, ms = liq.mu(xl), mu_solid(xs, T, params)
        return [(ml[0] - ms[0]) / (R * T), (ml[1] - ms[1]) / (R * T)]
    v, info, ok, _ = fsolve(f, [x_liq0, x_sol0], full_output=True, xtol=1e-11)
    if ok != 1 or not (0 < v[0] < 1 and 0 < v[1] < 1) or max(abs(np.array(info["fvec"]))) > 1e-7:
        return None
    return float(v[0]), float(v[1])


def solid_gap(T, params=None, n=400):
    """Conjugate lime-wustite compositions (x_FeO lime side, calciowustite side) at T, or None
    above the critical point. The widest step of the lower hull on a grid, refined to equal
    chemical potentials."""
    xs = np.linspace(1e-4, 1 - 1e-4, n)
    gm = np.array([pdg_g for pdg_g in (g_solid(x, T, params) for x in xs)])
    gm -= (1 - xs) * gm[0] + xs * gm[-1]      # a common linear part does not move the hull
    h = []
    for q in zip(xs, gm):
        while len(h) >= 2 and ((h[-1][1] - h[-2][1]) * (q[0] - h[-2][0])
                               >= (q[1] - h[-2][1]) * (h[-1][0] - h[-2][0])):
            h.pop()
        h.append(q)
    w, a, b = max((q[0] - p[0], p[0], q[0]) for p, q in zip(h, h[1:]))
    if w < 3.0 * (xs[1] - xs[0]):
        return None

    def f(v):
        a_, b_ = (min(max(u, 1e-9), 1 - 1e-9) for u in v)
        ma, mb = mu_solid(a_, T, params), mu_solid(b_, T, params)
        return [(ma[0] - mb[0]) / (R * T), (ma[1] - mb[1]) / (R * T)]
    v, info, ok, _ = fsolve(f, [a, b], full_output=True, xtol=1e-12)
    if ok != 1 or abs(v[1] - v[0]) < 1e-3 or max(abs(np.array(info["fvec"]))) > 1e-8:
        return a, b
    return tuple(sorted(float(u) for u in v))


def solid_curvature(x, T, params=None, h=1e-4):
    """d2G/dx2 of lime-wustite at x_FeO (J): negative inside the spinodal."""
    return (g_solid(x + h, T, params) - 2 * g_solid(x, T, params) + g_solid(x - h, T, params)) / (h * h)


def ln_a_feo_solid(x, T, params=None):
    """ln a_FeO in lime-wustite, iron-saturated wustite as reference."""
    return math.log(x) + lw.ln_gamma(1.0 - x, T, params)[1]
