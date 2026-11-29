"""Fe-O solid phases for the fit, evaluated from the intervals build_dat writes.

The fit and the shipped file share one set of Gibbs functions (build_dat.solids); this module
only adds the mixing of wustite and magnetite and their equilibrium with a fixed oxygen
potential. Chemical potentials are per mole of Fe or O atoms; mu_O refers to the elements as
the .dat does (SER), so mu_O = G(O2, 1 bar)/2 + RT ln(pO2/bar)/2.
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_dat as bd  # noqa: E402
import endmembers as em  # noqa: E402

R = em.R_DB
LN10 = math.log(10.0)
_O2 = em.o2_intervals()[0]


def mu_o_of_po2(log10_po2_atm, T):
    """mu_O (J per mole O) for an oxygen pressure in atm."""
    return 0.5 * (em.gibbs(_O2, T) + R * T * (log10_po2_atm * LN10 + math.log(em.P_ATM / em.P_BAR)))


def log10_po2_of_mu_o(mu_o, T):
    return ((2 * mu_o - em.gibbs(_O2, T)) / (R * T) - math.log(em.P_ATM / em.P_BAR)) / LN10


class Solids:
    """Solid-phase energies at one parameter set."""

    def __init__(self, params=None):
        self.p = params or bd.PARAMS
        self.iv = bd.solids(self.p)
        self.mag = em.fe_magnetic()

    def g(self, key, T):
        return em.gibbs(self.iv[key], T)

    # iron
    def g_fe(self, T):
        """Lowest of bcc, fcc (their SGTE magnetism included) and liquid iron, and its name."""
        opts = {"BCC_A2": self.g("BCC", T), "FCC_A1": self.g("FCC", T),
                "FE_LIQUID": self.g("FE_LIQ", T)}
        k = min(opts, key=opts.get)
        return opts[k], k

    # wustite: x = fraction of FE2/3O, per mole of O; Fe(1 - x/3)O
    def wus_g(self, x, T):
        g1, g2 = self.g("FEO", T), self.g("FE23O", T)
        ex = sum((a + b * T) * (1 - 2 * x) ** k for k, (a, b) in enumerate(self.p["ws_L"]))
        return ((1 - x) * g1 + x * g2 + R * T * (x * math.log(x) + (1 - x) * math.log(1 - x))
                + x * (1 - x) * ex)

    def wus_dg(self, x, T):
        g1, g2 = self.g("FEO", T), self.g("FE23O", T)
        d = g2 - g1 + R * T * math.log(x / (1 - x))
        for k, (a, b) in enumerate(self.p["ws_L"]):
            L = a + b * T
            d += L * ((1 - 2 * x) * (1 - 2 * x) ** k - 2 * k * x * (1 - x) * (1 - 2 * x) ** max(k - 1, 0))
        return d

    def wus_mu(self, x, T):
        """(mu_Fe, mu_O) on the tangent at x."""
        g, d = self.wus_g(x, T), self.wus_dg(x, T)
        return -3 * d, g + (3 - x) * d

    def wus_x_at_mu_o(self, mu_o, T):
        """Wustite composition in equilibrium with mu_O (None outside the reachable range)."""
        f = lambda x: self.wus_mu(x, T)[1] - mu_o
        lo, hi = 1e-6, 0.999
        if f(lo) * f(hi) > 0:
            return None
        return brentq(f, lo, hi, xtol=1e-12)

    @staticmethod
    def wus_o_fe(x):
        return 1.0 / (1.0 - x / 3.0)

    # magnetite: (Fe,Va)3(Va,Fe)1(O)4, v = vacancy fraction on the 3 sites, i = Fe on the 1
    def mt_g(self, v, i, T):
        gff, gvv = self.g("FE3O4", T), self.g("VA3O4", T)
        gfi, gvi = self.g("FE4O4", T), self.g("FE1O4", T)
        lnv = lambda y: y * math.log(y) + (1 - y) * math.log(1 - y)
        L = self.p["mt_LV"][0] + self.p["mt_LV"][1] * T
        return ((1 - v) * (1 - i) * gff + v * (1 - i) * gvv + (1 - v) * i * gfi + v * i * gvi
                + R * T * (3 * lnv(v) + lnv(i)) + L * v * (1 - v) * (1 - i))

    def mt_at_mu_o(self, mu_o, T):
        """Magnetite open to oxygen at mu_O: (v, i, delta, G per Fe, mu_Fe), delta of Fe(3-d)O4.

        No reciprocal energy, so G = G(Fe3O4) + v dV + i dI + L v(1-v)(1-i) + site mixing. For
        a trial mu_Fe the site fractions solve their own conditions (v by bisection, i in closed
        form, iterated), and mu_Fe is where the phase's grand potential G - n_Fe mu_Fe - 4 mu_O
        is zero."""
        gff = self.g("FE3O4", T)
        dv, di = self.g("VA3O4", T) - gff, self.g("FE4O4", T) - gff
        rt = R * T
        L = self.p["mt_LV"][0] + self.p["mt_LV"][1] * T
        if self.g("VA3O4", T) - 4 * mu_o <= 0:
            raise ValueError(f"magnetite has no equilibrium at {T} K: its vacancy endmember "
                             "is below the oxygen at this potential")

        def sites(mfe):
            i = 0.0
            for _ in range(30):
                # d/dv: dV + 3RT ln(v/(1-v)) + L (1-2v)(1-i) + 3 mu_Fe = 0, solved in the
                # log-odds u = ln(v/(1-v)), where it rises monotonically while the phase is convex
                vu = lambda u: 1.0 / (1.0 + math.exp(-u))
                g = lambda u: dv + 3 * rt * u + L * (1 - 2 * vu(u)) * (1 - i) + 3 * mfe
                if g(-700.0) >= 0:
                    v = vu(-700.0)
                elif g(40.0) <= 0:
                    v = vu(40.0)
                else:
                    v = vu(brentq(g, -700.0, 40.0, xtol=1e-12))
                i_new = 1.0 / (1.0 + math.exp((di - L * v * (1 - v) - mfe) / rt))
                if abs(i_new - i) < 1e-15 + 1e-12 * i:
                    i = i_new
                    break
                i = i_new
            return v, i

        def omega(mfe):
            v, i = sites(mfe)
            return self.mt_g(v, i, T) - (3 * (1 - v) + i) * mfe - 4 * mu_o

        hi = (gff - 4 * mu_o) / 3
        lo = hi - 1000.0
        for _ in range(200):
            if omega(lo) >= 0:
                break
            lo -= 2 * (hi - lo)
        mfe = brentq(omega, lo, hi, xtol=1e-9)
        v, i = sites(mfe)
        return v, i, 3 * v - i, mfe, mfe

    # boundaries (oxygen potentials), J per mole O
    def mu_o_fe_wus(self, T):
        """Fe/wustite: wustite composition whose mu_Fe equals iron's."""
        gfe, _ = self.g_fe(T)
        f = lambda x: self.wus_mu(x, T)[0] - gfe
        x = brentq(f, 1e-8, 0.99, xtol=1e-13)
        return self.wus_mu(x, T)[1], x

    def mu_o_wus_mt(self, T, mt_defects=True):
        """Wustite/magnetite at the same mu_O and mu_Fe."""
        def gap(mu_o):
            x = self.wus_x_at_mu_o(mu_o, T)
            mfe_w = self.wus_mu(x, T)[0]
            if mt_defects:
                mfe_m = self.mt_at_mu_o(mu_o, T)[4]
            else:
                mfe_m = (self.g("FE3O4", T) - 4 * mu_o) / 3
            return mfe_w - mfe_m
        lo = self.mu_o_fe_wus(T)[0] - 30000.0
        # scan for the bracket: wustite's mu_Fe falls faster with mu_O than magnetite's
        grid = np.linspace(lo, lo + 150000.0, 61)
        vals = []
        for m in grid:
            try:
                vals.append(gap(m))
            except (TypeError, ValueError):
                vals.append(np.nan)
        for a, b, fa, fb in zip(grid[:-1], grid[1:], vals[:-1], vals[1:]):
            if np.isfinite(fa) and np.isfinite(fb) and fa * fb <= 0:
                m = brentq(gap, a, b, xtol=1e-3)
                return m, self.wus_x_at_mu_o(m, T)
        raise ValueError(f"no wustite/magnetite boundary at {T} K")

    def mu_o_mt_hem(self, T, mt_defects=True):
        """Magnetite/hematite: 2/3 G(Fe3O4 at mu_O) + ... solved on mu_Fe."""
        def gap(mu_o):
            mfe_h = (self.g("HEMATITE", T) - 3 * mu_o) / 2
            mfe_m = self.mt_at_mu_o(mu_o, T)[4] if mt_defects else (self.g("FE3O4", T) - 4 * mu_o) / 3
            return mfe_m - mfe_h
        return brentq(gap, -6.0e5, mu_o_of_po2(3.0, T), xtol=1e-3)


def solid_gibbs_per_formula_unit(solid, T):
    """The fit-tool guard (tests/test_fit_tools_match_shipped.py): G per formula unit."""
    s = Solids()
    key = {"Fe2O3(hematite)": "HEMATITE", "Fe3O4(magnetite)": "FE3O4"}[solid]
    return s.g(key, T), None


_GAS = None


def mu_o_of_gas_ratio(T, ratio, pair="CO2/CO"):
    """mu_O set by a CO2/CO or H2O/H2 mixture of the given ratio (data/gas/nasa_gas.dat):
    CO + O = CO2, so mu_O = G(CO2) - G(CO) + RT ln(ratio), both at the same pressure."""
    global _GAS
    if _GAS is None:
        gas = em._load("_fe_o_nasa", em.DATA.parent / "python" / "mqmqa" / "gas.py")
        _GAS = gas.read_nasa_thermo(str(em.DATA / "gas" / "nasa_gas.dat"))
    ox, red = pair.split("/")
    g = lambda sp: em.R_NASA * T * _GAS[sp].g_rt(T)
    return g(ox) - g(red) + R * T * math.log(ratio)


def _g_gas(sp, T):
    mu_o_of_gas_ratio(T, 1.0)          # loads the gas table
    return em.R_NASA * T * _GAS[sp].g_rt(T)


def mu_o_of_atmosphere(T, kind, value=None):
    """mu_O of a furnace atmosphere described as the papers give it, at total pressure 1 atm.

    kind: 'CO2/CO' or 'H2O/H2' (a ratio), 'CO2/H2 initial' (a CO2:H2 starting mixture that
    shifts to CO2, CO, H2O, H2), 'CO2:CO:H2O initial' (value a 3-tuple), 'pO2' (atm),
    'CO2' or 'H2O' (the pure gas at 1 atm, dissociated)."""
    if kind in ("CO2/CO", "H2O/H2"):
        return mu_o_of_gas_ratio(T, value, kind)
    if kind == "pO2":
        return mu_o_of_po2(math.log10(value), T)
    # water-gas shift CO2 + H2 = CO + H2O, K = pCO pH2O / (pCO2 pH2)
    K = math.exp(-(_g_gas("CO", T) + _g_gas("H2O", T) - _g_gas("CO2", T) - _g_gas("H2", T)) / (em.R_NASA * T))
    if kind == "CO2/H2 initial":
        k = value
        f = lambda xi: xi * xi - K * (k - xi) * (1 - xi)
        xi = brentq(f, 1e-12, min(k, 1.0) - 1e-12)
        return mu_o_of_gas_ratio(T, (k - xi) / xi, "CO2/CO")
    if kind == "CO2:CO:H2O initial":
        c2, c1, w = value
        # CO + H2O = CO2 + H2 by xi: CO2 = c2 + xi, CO = c1 - xi, H2O = w - xi, H2 = xi
        f = lambda xi: (c1 - xi) * (w - xi) - K * (c2 + xi) * xi
        xi = brentq(f, 1e-12, min(c1, w) - 1e-12)
        return mu_o_of_gas_ratio(T, (c2 + xi) / (c1 - xi), "CO2/CO")
    if kind in ("CO2", "H2O"):
        # 2 X O = 2 X + O2 at 1 atm with p(X) = 2 pO2: solve on pO2
        red = "CO" if kind == "CO2" else "H2"
        dg = 2 * _g_gas(red, T) + _g_gas("O2", T) - 2 * _g_gas(kind, T)   # 1 atm states
        lnK = -dg / (em.R_NASA * T)
        f = lambda lp: math.log((2 * 10 ** lp) ** 2 * 10 ** lp / (1 - 3 * 10 ** lp) ** 2) - lnK
        lp = brentq(f, -30.0, math.log10(0.33))
        return mu_o_of_po2(lp, T)
    raise ValueError(kind)
