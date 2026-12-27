"""Feasibility probe, part 3: Table 8 rows 1, 2, 4 and 5 at both weights.

Each of those invariants ends a univariant line (liquid + two chloride compounds) that starts at
a NaCl-MgCl2 edge invariant and runs into the square as iodide is added, until the NaI-based
solid saturates. The line is traced in steps of the iodide equivalent fraction y_I; the
invariant is where the NaI-based solid's driving force changes sign. The NaI-based solid is
taken as pure NaI, or (--solutions) as the printed (Na,Mg)I solution with Na(Cl,I) for NaCl.

    python validation/chi_weight/alders2025/probe_invariants.py [--solutions]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alders_energy as E  # noqa: E402
import probe as P  # noqa: E402

ROWS = {1: ("NaCl(s)", "Na6MgCl8(s)"), 2: ("Na2MgCl4(s)", "Na6MgCl8(s)"),
        4: ("Na2Mg3Cl8(s)", "NaMgCl3(s)"), 5: ("Na2MgCl4(s)", "NaMgCl3(s)")}


def comp(y_mg, y_i):
    return np.array([1 - y_mg, y_mg / 2, 1 - y_i, y_i])


class Model:
    def __init__(self, w, solutions, reading=None):
        self.p, self.rd, self.sol = E.Params(), E.Reading(weight=w, **(reading or {})), solutions

    def mu(self, T, b):
        return P.Liquid(T, self.p, self.rd).solve(b)[2]

    def drive(self, s, T, mu):
        if self.sol and s == "NaCl(s)":
            return P.solution_drive("Na(Cl,I)", T, mu)
        if s == "NaI":
            return P.solution_drive("(Na,Mg)I", T, mu) if self.sol else P.drive("NaI(s)", T, mu)
        return P.drive(s, T, mu)

    def sat_T(self, s, b, T0=1000.0):
        f = lambda T: self.drive(s, T, self.mu(T, b))
        hi = T0 + 60
        while f(hi) < 0:
            hi += 60
        lo = hi - 20
        while f(lo) > 0:
            hi, lo = lo, lo - 20
            if lo < 300:
                raise RuntimeError(f"{s} does not saturate")
        return brentq(f, lo, hi, xtol=1e-4)

    def two_solid_point(self, pair, y_i, y_lo, y_hi, T0):
        g = lambda y: self.sat_T(pair[0], comp(y, y_i), T0) - self.sat_T(pair[1], comp(y, y_i), T0)
        y = brentq(g, y_lo, y_hi, xtol=1e-7)
        return y, self.sat_T(pair[0], comp(y, y_i), T0)


def edge_start(m, pair):
    grid = np.linspace(0.05, 0.95, 37)
    d = []
    for y in grid:
        try:
            d.append(m.sat_T(pair[0], comp(y, 0.0)) - m.sat_T(pair[1], comp(y, 0.0)))
        except RuntimeError:
            d.append(np.nan)
    for k in range(len(grid) - 1):
        if np.isfinite(d[k]) and np.isfinite(d[k + 1]) and d[k] * d[k + 1] < 0:
            return grid[k], grid[k + 1]
    raise RuntimeError(f"no edge crossing for {pair}: {np.round(d, 1)}")


def run(args):
    row, w, solutions, reading = (args + (None,))[:4]
    m = Model(w, solutions, reading)
    pair = ROWS[row]
    try:
        a, b = edge_start(m, pair)
        y, T = m.two_solid_point(pair, 0.0, a, b, 900.0)
        edge = (y, T)
        y_i, step, prev = 0.0, 0.02, None
        while y_i < 0.9:
            yi2 = y_i + step
            y2, T2 = m.two_solid_point(pair, yi2, y - 0.08, y + 0.08, T)
            d = m.drive("NaI", T2, m.mu(T2, comp(y2, yi2)))
            if d < 0:
                def f(t):
                    yy, TT = m.two_solid_point(pair, t, y - 0.1, y + 0.1, T)
                    return m.drive("NaI", TT, m.mu(TT, comp(yy, t)))
                yi = brentq(f, y_i, yi2, xtol=1e-6)
                yy, TT = m.two_solid_point(pair, yi, y - 0.1, y + 0.1, T)
                return args, dict(edge=edge, T=TT, y_mg=yy, y_i=yi)
            y_i, y, T = yi2, y2, T2
        return args, dict(edge=edge, error="the NaI-based solid never saturates")
    except Exception as e:
        return args, dict(error=f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    sol = "--solutions" in sys.argv
    if "--variants" in sys.argv:
        V = [{"reciprocal_dg0": "half"}, {"recip": "first"}, {"anion_chi": "second"}]
        jobs = [(r, w, sol, v) for r in ROWS for v in V for w in (0.5, 1.0)]
    else:
        jobs = [(r, w, sol) for r in ROWS for w in (0.5, 1.0)]
    with ProcessPoolExecutor(8) as ex:
        for a, out in ex.map(run, jobs):
            print(f"row {a[0]} w={a[1]} solutions={a[2]} {a[3] if len(a) > 3 else 'primary'}: {out}", flush=True)
