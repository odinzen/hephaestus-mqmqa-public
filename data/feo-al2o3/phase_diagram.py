"""Liquid and solid Gibbs energies on the FeO / AlO1.5 cation basis, for the assessment and the
fit-tool guard (tests/test_fit_tools_match_shipped.py).

x is the AlO1.5 cation fraction. The solids are evaluated from build_dat.species(), the same
records the builder writes, and the liquid is read back from a written .dat, so the fit never
holds its own copy of a phase's energy.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import build_dat as bd                               # noqa: E402
import mqmqa                                         # noqa: E402
from mqmqa import dbbuild                            # noqa: E402
from mqmqa import equilibrium as eq                  # noqa: E402

R = dbbuild.R
COMPONENTS = ["FE", "AL", "O"]
ATOMS = {"FeO": 2.0, "AlO1.5": 2.5}
M = {"FeO": 71.844, "Al2O3": 101.961}

# per species: (cations, Al cations) so x_Al = al / cat
_CAT = {"FEO": (1.0, 0.0), "ALO1.5": (1.0, 1.0), "AL2_3O": (2.0 / 3.0, 2.0 / 3.0), "FEAL2O4": (3.0, 2.0),
        "AL8_3O4": (8.0 / 3.0, 8.0 / 3.0)}


def x_of_wt(wt_al2o3):
    """AlO1.5 cation fraction of a mixture with wt_al2o3 weight percent Al2O3."""
    n_al = 2.0 * wt_al2o3 / M["Al2O3"]
    n_fe = (100.0 - wt_al2o3) / M["FeO"]
    return n_al / (n_al + n_fe)


def wt_of_x(x):
    n_al, n_fe = x, 1.0 - x
    m_al, m_fe = 0.5 * n_al * M["Al2O3"], n_fe * M["FeO"]
    return 100.0 * m_al / (m_al + m_fe)


def solution_gibbs(phase, y, T):
    """(G per cation unit, x_Al) of a solid at fraction y of its second species."""
    (sp1, _, cf1), (sp2, _, cf2) = bd.species()[phase]
    c1, c2 = _CAT[sp1], _CAT[sp2]
    g1, g2 = bd.g_eval(cf1, T), bd.g_eval(cf2, T)
    y = min(max(y, 0.0), 1.0)
    mix = 0.0
    for f in (y, 1.0 - y):
        if f > 0.0:
            mix += f * math.log(f)
    la, lb = bd.L0[phase]()
    g = (1.0 - y) * g1 + y * g2 + R * T * mix + y * (1.0 - y) * (la + lb * T)
    cat = (1.0 - y) * c1[0] + y * c2[0]
    al = (1.0 - y) * c1[1] + y * c2[1]
    return g / cat, al / cat


# The guard compares these with the shipped file: each solid at its pure end member, and the
# oxide units (FeO, AlO1.5) in that end member's formula.
SOLIDS = {"Wus(FeO)": ("WUSTITE", 0.0), "Cor(AlO1.5)": ("CORUNDUM", 0.0),
          "Herc(FeAl2O4)": ("SPINEL", 0.0)}
UNITS = {"Wus(FeO)": 1, "Cor(AlO1.5)": 1, "Herc(FeAl2O4)": 3}


def solid_gibbs_per_formula_unit(name, T):
    """G per oxide unit (FeO or AlO1.5) of a pure solid end member, and its x."""
    phase, y = SOLIDS[name]
    return solution_gibbs(phase, y, T)


def solid_curve(phase, T, n=400):
    """(x, G per cation) sampled along a solid solution from its first species to a 1:1 mixture,
    log-spaced. Every solid here is its first species with a little of the second; the far half is
    not a physical state of these phases and is left out of every search."""
    s = np.unique(np.concatenate([[0.0], np.logspace(-12, math.log10(0.5), n)]))
    pts = [solution_gibbs(phase, float(y), T) for y in s]
    return np.array([p[1] for p in pts]), np.array([p[0] for p in pts])


def two_solid_tangent(phase_a, phase_b, T, n=900):
    """Compositions (x_a, x_b) of two coexisting solids at T, phase_a the FeO-richer one: the
    lower-hull edge running from phase_a to phase_b, or None if they do not share one."""
    pts = []
    for ph in (phase_a, phase_b):
        xs, gs = solid_curve(ph, T, n=n)
        pts += [(float(x), float(g), ph) for x, g in zip(xs, gs)]
    pts.sort(key=lambda q: q[0])
    h = []
    for p in pts:
        while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1])
                               - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0.0:
            h.pop()
        h.append(p)
    for a, b in zip(h, h[1:]):
        if (a[2], b[2]) == (phase_a, phase_b):
            s0 = (b[1] - a[1]) / (b[0] - a[0])
            return _refine(phase_a, phase_b, T, s0)
    return None


def _tangent_point(phase, T, s):
    """(min over the phase of G - s x, x there), on the dilute side only (second-species fraction
    below 1/2, log scale): every solid here is its first species with a little of the second, and the
    far branch would put a second root into the tangent search."""
    from scipy.optimize import minimize_scalar

    top = math.log10(0.5)

    def f(t):
        g, x = solution_gibbs(phase, 10.0 ** t, T)
        return g - s * x
    best = min(np.linspace(-12.0, top, 60), key=f)
    r = minimize_scalar(f, bounds=(max(best - 0.4, -14.0), min(best + 0.4, top)), method="bounded",
                        options={"xatol": 1e-7})
    g, x = solution_gibbs(phase, 10.0 ** r.x, T)
    return g - s * x, x


def _refine(phase_a, phase_b, T, s0):
    """Common tangent of two solids: the slope s at which both tangent lines share an intercept."""
    from scipy.optimize import brentq
    f = lambda s: _tangent_point(phase_a, T, s)[0] - _tangent_point(phase_b, T, s)[0]
    w = max(abs(s0) * 0.02, 200.0)
    lo, hi = s0 - w, s0 + w
    for _ in range(20):
        if f(lo) * f(hi) <= 0:
            break
        lo, hi = lo - w, hi + w
        w *= 2
    s = brentq(f, lo, hi, xtol=1e-6)
    return _tangent_point(phase_a, T, s)[1], _tangent_point(phase_b, T, s)[1]


class Liquid:
    """Liquid Gibbs per cation unit from a written .dat, by the exact binary quadruplet solver."""

    def __init__(self, dat_path):
        self.db = mqmqa.Database.read(str(dat_path))
        self.p = self.db.phase_index("FEO-ALO1.5-LIQUID")
        self._cache = {}

    def g(self, x, T):
        if T not in self._cache:
            inp = eq.build_inputs(self.db, self.p, T, components=COMPONENTS)
            gm, _ = dbbuild._binary_activity_solver(inp, ATOMS["FeO"], ATOMS["AlO1.5"])
            self._cache[T] = gm
        atoms = (1.0 - x) * ATOMS["FeO"] + x * ATOMS["AlO1.5"]
        return self._cache[T](x) * atoms
