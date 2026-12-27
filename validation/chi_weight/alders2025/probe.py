"""Feasibility probe, before any case is built: how far apart do the two weights put the
liquidus on the paper's two sections? Solids are the printed compounds taken as pure (no solid
solution), which moves both weights' liquidus alike. If the gap is below the figures' read
uncertainty everywhere, no assumption about the solids can make Alders a test of the weight.

    python validation/chi_weight/alders2025/probe.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alders_energy as E  # noqa: E402

SOLIDS = {"NaCl(s)": {"Na": 1, "Cl": 1}, "NaI(s)": {"Na": 1, "I": 1}, "MgCl2(s)": {"Mg": 1, "Cl": 2},
          "MgI2(s)": {"Mg": 1, "I": 2}, "NaMgCl3(s)": {"Na": 1, "Mg": 1, "Cl": 3},
          "Na2MgCl4(s)": {"Na": 2, "Mg": 1, "Cl": 4}, "Na6MgCl8(s)": {"Na": 6, "Mg": 1, "Cl": 8},
          "Na2Mg3Cl8(s)": {"Na": 2, "Mg": 3, "Cl": 8}}
SOLID_DATA = {k: E.phase_data(k) for k in SOLIDS}


class Liquid:
    """The liquid at fixed ion amounts: G minimized over the quadruplets whose ions are all
    present (SLSQP from random starts, then Newton in the null space of the balance)."""

    def __init__(self, T, p, rd):
        self.T, self.p, self.rd = T, p, rd
        per = np.where(E.COUNT > 0, E.COUNT / np.where(p.Z > 0, p.Z, 1.0), 0.0)
        self.A = per.T                                   # ions x quads

    def G(self, n):
        return E.gibbs(n, self.T, self.p, self.rd)

    def grad(self, n, act):
        h = 1e-20
        g = np.zeros(9)
        for q in np.flatnonzero(act):
            e = n.astype(complex)
            e[q] += 1j * h
            g[q] = self.G(e).imag / h
        return g

    def solve(self, b, starts=4, seed=0):
        b = np.asarray(b, float)
        ions = b > 0
        act = np.array([all(ions[E.IONS.index(s)] for s in q) for q in E.QUADS])
        A = self.A[np.ix_(ions, act)]
        U, sv, _ = np.linalg.svd(A, full_matrices=False)
        keep = U[:, sv > 1e-10 * sv[0]].T
        Ac, bc = keep @ A, keep @ b[ions]
        _, s2, Vt = np.linalg.svd(Ac)
        N = Vt[int((s2 > 1e-12 * s2[0]).sum()):].T
        m = int(act.sum())

        def full(x):
            n = np.zeros(9)
            n[act] = x
            return n
        rng = np.random.default_rng(seed)
        best = None
        for _ in range(starts if N.shape[1] else 1):
            x0 = rng.uniform(0.2, 1.0, m)
            x0 = np.abs(x0 + np.linalg.lstsq(Ac, bc - Ac @ x0, rcond=None)[0]) + 1e-9
            if N.shape[1]:
                r = minimize(lambda x: self.G(full(x)).real / (E.R * self.T), x0, method="SLSQP",
                             bounds=[(1e-12, None)] * m,
                             constraints=[{"type": "eq", "fun": lambda x: Ac @ x - bc, "jac": lambda x: Ac}],
                             options={"ftol": 1e-14, "maxiter": 500})
                x0 = r.x
            x = self._newton(x0, Ac, bc, N, act, full)
            g = self.G(full(x)).real
            if best is None or g < best[0]:
                best = (g, x)
        g, x = best
        n = full(x)
        gr = self.grad(n, act)
        mu = np.zeros(4)
        mu[ions] = np.linalg.lstsq(self.A[np.ix_(ions, act)].T, gr[act], rcond=None)[0]
        resid = np.abs(N.T @ gr[act]).max() if N.shape[1] else 0.0
        return g, n, mu, resid

    def _newton(self, x, Ac, bc, N, act, full, it=40):
        x = np.maximum(x + np.linalg.lstsq(Ac, bc - Ac @ x, rcond=None)[0], 1e-12)
        if not N.shape[1]:
            return x
        for _ in range(it):
            gN = N.T @ self.grad(full(x), act)[act]
            if np.abs(gN).max() < 1e-7:
                break
            H = np.empty((len(x), N.shape[1]))
            for j in range(N.shape[1]):
                d = 1e-6 * x.min() * N[:, j]
                H[:, j] = (self.grad(full(x + d), act)[act] - self.grad(full(x - d), act)[act]) / (2e-6 * x.min())
            step = N @ np.linalg.solve(N.T @ H, -gN)
            t = 1.0
            while np.any(x + t * step <= 0) and t > 1e-12:
                t *= 0.5
            g0 = self.G(full(x)).real
            while t > 1e-12 and self.G(full(x + t * step)).real > g0 + 1e-12 * abs(g0):
                t *= 0.5
            if t <= 1e-12:
                break
            x = x + t * step
        return x


# The printed solid solutions at their most soluble reading: end members the Table 2
# compounds, Eq. 18 ideal on formula fractions X, Eqs. 19-23 excess on charge-equivalent
# fractions y, J per mole of formula. Each lives on its own edge only.
def _y(x2, q1, q2):
    return q2 * x2 / (q1 * (1 - x2) + q2 * x2)


SOLUTIONS = {
    "Na(Cl,I)": (("NaCl(s)", "NaI(s)"), (1, 1),
                 lambda y1, y2, T: y2 * y1 * (30000 - 5 * T)),
    "(Na,Mg)I": (("NaI(s)", "MgI2(s)"), (1, 2),
                 lambda y1, y2, T: y1 * y2 * -1000 + y1 * y2 ** 2 * 14000 + y1 ** 2 * y2 * 9000),
    "Mg(Cl,I)2": (("MgCl2(s)", "MgI2(s)"), (1, 1),
                  lambda y1, y2, T: y2 * y1 * (-1000 + 6.5 * T) + y2 * y1 ** 2 * 20000 + y2 ** 2 * y1 * 10 * T),
}


def solution_drive(name, T, mu):
    """Lowest G - mu.a per mole of formula over the solution's composition."""
    from scipy.optimize import minimize_scalar
    (e1, e2), (q1, q2), exc = SOLUTIONS[name]
    d1, d2 = drive(e1, T, mu), drive(e2, T, mu)

    def f(x2):
        y2 = _y(x2, q1, q2)
        return ((1 - x2) * d1 + x2 * d2 + E.R * T * ((1 - x2) * np.log(1 - x2) + x2 * np.log(x2))
                + exc(1 - y2, y2, T))
    best = min(min(d1, d2), *(minimize_scalar(f, bounds=(lo, hi), method="bounded",
                                              options={"xatol": 1e-12}).fun
                             for lo, hi in ((1e-12, 0.05), (0.05, 0.5), (0.5, 0.95), (0.95, 1 - 1e-12))))
    return best


SOLID_SOLUTIONS = False


def solid_G(name, T):
    return E.gibbs_phase(SOLID_DATA[name], T)


def drive(name, T, mu):
    f = SOLIDS[name]
    return solid_G(name, T) - sum(v * mu[E.IONS.index(k)] for k, v in f.items())


def liquidus(b, p, rd, hi=1400.0, lo=500.0, step=10.0):
    present = {E.IONS[k] for k in range(4) if b[k] > 0}
    cands = [s for s, f in SOLIDS.items() if set(f) <= present]

    def worst(T):
        _, _, mu, _ = Liquid(T, p, rd).solve(b)
        d = {s: drive(s, T, mu) for s in cands}
        if SOLID_SOLUTIONS:
            for name, ((e1, e2), _, _) in SOLUTIONS.items():
                if set(SOLIDS[e1]) <= present and set(SOLIDS[e2]) <= present:
                    d[name] = solution_drive(name, T, mu)
        s = min(d, key=d.get)
        return d[s], s
    T = hi
    v, s = worst(T)
    if v < 0:
        raise RuntimeError(f"solid {s} stable at {hi} K")
    while T > lo:
        v2, s2 = worst(T - step)
        if v2 < 0:
            dr = (lambda t: solution_drive(s2, t, Liquid(t, p, rd).solve(b)[2])) if s2 in SOLUTIONS else                  (lambda t: drive(s2, t, Liquid(t, p, rd).solve(b)[2]))
            Tl = brentq(dr, T - step, T, xtol=1e-3)
            return Tl, s2
        T -= step
    raise RuntimeError("no saturation")


def section(a, b_, x):
    """x of formula b_ + (1 - x) of formula a, as ion amounts [Na, Mg, Cl, I]."""
    v = np.zeros(4)
    for f, w in ((a, 1 - x), (b_, x)):
        for k, m in f.items():
            v[E.IONS.index(k)] += w * m
    return v


if __name__ == "__main__":
    SOLID_SOLUTIONS = "--solutions" in sys.argv
    p = E.Params()
    print("reciprocal Z (Na, Mg, Cl, I):", p.Z[E.NAMGCLI], "zeta", p.zeta)
    pts = [("NaCl-MgI2", x) for x in (0.05, 0.15, 0.40, 0.45, 0.60, 0.65, 0.80, 0.85, 0.90)] + \
          [("NaI-MgCl2", x) for x in (0.10, 0.25, 0.35, 0.40, 0.55, 0.65, 0.85, 0.90)]
    for sec, x in pts:
        a, b_ = ({"Na": 1, "Cl": 1}, {"Mg": 1, "I": 2}) if sec == "NaCl-MgI2" else \
                ({"Na": 1, "I": 1}, {"Mg": 1, "Cl": 2})
        bb = section(a, b_, x)
        out = []
        for w in (0.5, 1.0):
            try:
                T, s = liquidus(bb, p, E.Reading(weight=w))
                out.append(f"{T:8.2f} {s:12s}")
            except Exception as e:
                out.append(f"error {e}")
        print(sec, f"{x:.2f}", " | ".join(out), flush=True)
