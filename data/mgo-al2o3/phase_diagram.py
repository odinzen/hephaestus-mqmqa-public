"""Phase equilibria of the MgO-Al2O3 assessment, on the Gibbs functions build_dat.py writes.

Compositions are x = Al/(Mg + Al), and energies are per mole of cation units (MgO, AlO1.5), the
basis of the liquid. Two phases coexist where both touch one plane of the potentials
m = mu(MgO), a = mu(AlO1.5): phi(phase; m, a), the least G - (n_Mg m + n_Al a) over the phase's
states, is zero for each. The liquid comes from the engine reading a written file, the solid
solutions are evaluated here in Python (species solutions are short enough to write out, and
tests/test_mgo_al2o3.py checks them against the engine on the shipped file).
"""
import math
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import build_dat as bd                                  # noqa: E402

R = bd.R
ATOMS = {"MgO": 2.0, "AlO1.5": 2.5}


def x_from_wt_mgo(w):
    n_al = 2.0 * (100.0 - w) / bd.M_AL2O3
    return n_al / (w / bd.M_MGO + n_al)


def x_from_mol_al2o3(p):
    return 2.0 * p / (100.0 + p)


def mol_al2o3(x):
    """mol% Al2O3 on the MgO-Al2O3 join for cation fraction x."""
    return 100.0 * (x / 2.0) / (x / 2.0 + 1.0 - x)


def wt_mgo(x):
    m = (1.0 - x) * bd.M_MGO
    return 100.0 * m / (m + x / 2.0 * bd.M_AL2O3)


# Pure solids, per cation unit, for the fit-tool guard (tests/test_fit_tools_match_shipped.py)
_PURE = {"MgO(periclase)": (bd.G_PERICLASE, 1, 0.0), "Al2O3(corundum)": (bd.G_CORUNDUM, 2, 1.0),
         "MgAl2O4(spinel)": (bd.G_SPINEL, 3, 2.0 / 3.0)}


def solid_gibbs_per_formula_unit(name, T):
    """Gibbs energy of a pure solid per mole of cation units, and its x."""
    coeffs, units, x = _PURE[name]
    return bd.gibbs(coeffs, T) / units, x


class Solution:
    """A species solution (RKMP): ideal mixing of the species on one site plus Redlich-Kister
    terms, the energy the engine gives such a phase."""

    def __init__(self, species, coeffs, terms):
        self.names = [s[0] for s in species]
        self.mg = np.array([s[1] for s in species])
        self.al = np.array([s[2] for s in species])
        self.n = self.mg + self.al
        self.coeffs = [coeffs[s] for s in self.names]
        self.terms = terms
        self.k = len(species)

    def g0(self, T):
        return np.array([bd.gibbs(c, T) for c in self.coeffs])

    def _rk(self, T):
        return [(i - 1, j - 1, [r[0] + r[1] * T for r in rows]) for i, j, rows in self.terms]

    def gex(self, y, T):
        g = 0.0
        for i, j, L in self._rk(T):
            d = y[i] - y[j]
            g += y[i] * y[j] * sum(Lk * d ** k for k, Lk in enumerate(L))
        return g

    def dgex(self, y, T):
        out = np.zeros(self.k)
        for i, j, L in self._rk(T):
            d = y[i] - y[j]
            p = sum(Lk * d ** k for k, Lk in enumerate(L))
            dp = sum(k * Lk * d ** (k - 1) for k, Lk in enumerate(L) if k)
            out[i] += y[j] * p + y[i] * y[j] * dp
            out[j] += y[i] * p - y[i] * y[j] * dp
        return out

    def gibbs(self, y, T):
        """Per formula of species."""
        y = np.asarray(y, float)
        yl = np.where(y > 0, y * np.log(np.where(y > 0, y, 1.0)), 0.0)
        return float(y @ self.g0(T) + R * T * yl.sum() + self.gex(y, T))

    def mu(self, y, T):
        """Species chemical potentials."""
        y = np.asarray(y, float)
        dg = self.dgex(y, T)
        return self.g0(T) + R * T * np.log(y) + self.gex(y, T) + dg - y @ dg

    def x_of(self, y):
        return float(y @ self.al / (y @ self.n))

    def phi(self, m, a, T):
        """(least G - plane per formula, its state y): grid start, then Newton on the simplex."""
        e = self.g0(T) - (self.mg * m + self.al * a)
        f = lambda y: float(y @ e + R * T * (y * np.log(y)).sum() + self.gex(y, T))
        y = min(_grid(self.k), key=f)
        for _ in range(60):
            g = e + R * T * (np.log(y) + 1.0) + self.dgex(y, T)
            h = np.diag(R * T / y) + _hess(self, y, T)
            r = g[:-1] - g[-1]
            H = h[:-1, :-1] - h[:-1, -1:] - h[-1:, :-1] + h[-1, -1]
            try:
                d = np.linalg.solve(H, -r)
            except np.linalg.LinAlgError:
                break
            d = np.append(d, -d.sum())
            neg = d < 0
            t = min(1.0, 0.9 * float(np.min(-y[neg] / d[neg]))) if neg.any() else 1.0
            f0 = f(y)
            while t > 1e-12 and f(y + t * d) > f0 + 1e-12:
                t *= 0.5
            y = y + t * d
            if np.abs(r).max() < 1e-7 or t <= 1e-12:
                break
        return f(y), y

    def at_x(self, x, T):
        """State of least G per cation unit at composition x, and (m, a) there."""
        if self.k == 2:
            # x (y n0 + (1-y) n1) = y al0 + (1-y) al1
            y0 = (self.al[1] - x * self.n[1]) / (x * (self.n[0] - self.n[1]) - self.al[0] + self.al[1])
            y = np.array([y0, 1.0 - y0])
        else:
            y = self._internal(x, T)
        mu = self.mu(y, T)
        A = np.array([[self.mg[0], self.al[0]], [self.mg[1], self.al[1]]])
        m, a = np.linalg.solve(A, mu[:2])
        return y, m, a

    def _line(self, x, t):
        """Spinel species fractions at x with Mg4O4 fraction t (the one internal freedom)."""
        # y0 + y1 = 1 - t ; y0 al0 + y1 al1 = x (y0 n0 + y1 n1 + t n2)
        A = np.array([[1.0, 1.0], [self.al[0] - x * self.n[0], self.al[1] - x * self.n[1]]])
        b = np.array([1.0 - t, x * t * self.n[2]])
        y0, y1 = np.linalg.solve(A, b)
        return np.array([y0, y1, t])

    def _internal(self, x, T):
        lo, hi = _t_range(self, x)
        g = lambda t: self.gibbs(self._line(x, t), T) / (self._line(x, t) @ self.n)
        # Mg4O4 is dilute where it matters, so search its fraction on a log scale above lo
        span = hi - lo
        us = np.geomspace(1e-15 * max(span, 1e-300), span * (1 - 1e-12), 50)
        u0 = min(us, key=lambda u: g(lo + u))
        a, b = max(u0 / 30.0, us[0]), min(u0 * 30.0, us[-1])
        r = minimize_scalar(lambda v: g(lo + math.exp(v)), bounds=(math.log(a), math.log(b)),
                            method="bounded", options={"xatol": 1e-10})
        return self._line(x, lo + math.exp(r.x))


def _t_range(sol, x):
    """Mg4O4 fractions keeping the other two species non-negative (the line is linear in t)."""
    y0, y1 = sol._line(x, 0.0), sol._line(x, 1.0)
    lo, hi = 0.0, 1.0
    for k in (0, 1):
        d = y1[k] - y0[k]
        if abs(d) < 1e-300:
            continue
        t = -y0[k] / d                       # where species k reaches zero
        if d > 0:
            lo = max(lo, t)
        else:
            hi = min(hi, t)
    return lo, hi


@lru_cache(maxsize=None)
def _grid(k):
    s = np.concatenate([np.geomspace(1e-12, 1e-3, 12), np.linspace(2e-3, 1 - 2e-3, 60)])
    s = np.unique(np.concatenate([s, 1 - s]))
    if k == 2:
        return [np.array([u, 1 - u]) for u in s]
    pts = []
    for u in s[::3]:
        for v in s[::3]:
            if u + v < 1 - 1e-12:
                pts.append(np.array([u, v, 1 - u - v]))
    return pts


def _hess(sol, y, T, h=1e-7):
    out = np.zeros((sol.k, sol.k))
    for j in range(sol.k):
        e = np.zeros(sol.k)
        e[j] = h
        out[:, j] = (sol.dgex(y + e, T) - sol.dgex(y - e, T)) / (2 * h)
    return out


class Model:
    """Every phase of the system for one parameter set."""

    def __init__(self, params=None):
        import mqmqa
        from mqmqa import dbbuild, equilibrium as eq
        self.params = dict(bd.ASSESSED, **(params or {}))
        cf = bd.species_coeffs(self.params)
        xs = bd.excess(self.params)
        self.spinel = Solution(bd.SPINEL_SPECIES, cf, xs["SPINEL"])
        self.periclase = Solution(bd.PERICLASE_SPECIES, cf, xs["PERICLASE"])
        path = Path(tempfile.gettempdir()) / f"_mgal_liq_{os.getpid()}.dat"
        bd.build(self.params, out=path, liquid_only=True)
        self.db = mqmqa.Database.read(str(path))
        self._p = self.db.phase_index("MGO-ALO1.5-LIQUID")
        self._eq, self._dbb = eq, dbbuild
        self._gm = {}

    # --- liquid
    def g_liq(self, x, T):
        if T not in self._gm:
            inp = self._eq.build_inputs(self.db, self._p, T, components=["MG", "AL", "O"])
            self._gm[T], _ = self._dbb._binary_activity_solver(inp, ATOMS["MgO"], ATOMS["AlO1.5"])
        return self._gm[T](x) * ((1 - x) * ATOMS["MgO"] + x * ATOMS["AlO1.5"])

    def liquid_potentials(self, x, T, h=1e-5):
        g = self.g_liq(x, T)
        d = (self.g_liq(x + h, T) - self.g_liq(x - h, T)) / (2 * h)
        return g - x * d, g + (1 - x) * d

    def phi_liquid(self, m, a, T, lo=1e-4, hi=1 - 1e-4, n=25):
        f = lambda x: self.g_liq(x, T) - (1 - x) * m - x * a
        xs = np.linspace(lo, hi, n)
        k = int(np.argmin([f(x) for x in xs]))
        r = minimize_scalar(f, bounds=(xs[max(k - 1, 0)], xs[min(k + 1, n - 1)]), method="bounded",
                            options={"xatol": 1e-9})
        return r.fun, r.x

    # --- solids
    def g_corundum(self, T):
        return bd.gibbs(bd.G_CORUNDUM, T)

    def phi(self, phase, m, a, T):
        """(phi per cation unit of the touching state, its x)."""
        if phase == "CORUNDUM":
            return (self.g_corundum(T) - 2 * a) / 2.0, 1.0
        sol = self.spinel if phase == "SPINEL" else self.periclase
        f, y = sol.phi(m, a, T)
        return f / float(y @ sol.n), sol.x_of(y)

    def solution(self, phase):
        return self.spinel if phase == "SPINEL" else self.periclase

    def boundary(self, phase, other, T, lo, hi):
        """x of `phase` (a solution) in equilibrium with `other` at T, searched in [lo, hi]."""
        sol = self.solution(phase)
        f = lambda x: self.phi(other, *sol.at_x(x, T)[1:], T)[0]
        return brentq(f, lo, hi, xtol=1e-9)
