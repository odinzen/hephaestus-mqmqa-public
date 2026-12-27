"""The liquid at a fixed composition, solved without gem, on either energy:

- "paper": paper_energy.py, MQM Part IV with Lambotte and Chartrand's modifications, Eqs. 21 and
  22 included. This is the model the paper defines.
- "engine": Hephaestus's energy of the case file (at the engine's current chi convention), with
  Eqs. 21 and 22 added from paper_energy.py because the engine has no slot for them. Its standard
  energies of the mixed-anion quadruplets differ from Part IV (RESULTS.md), so this is reported
  as the engine as shipped, not as the paper's model.
- "file": the engine's energy alone, of a file that holds Eqs. 21 and 22 itself
  (data/lambotte2011_full.dat, build_full_dat.py; added after unsealing).

Quadruplet amounts are in paper_energy.QUADS order. `Liquid.solve(b)` minimizes G under the
element balance b by damped Newton steps in the null space of the balance (central-difference
gradient, Hessian from differences of gradients) and returns the amounts, G and the element
potentials. Charge balance leaves the potentials free along one direction; any neutral formula's
mu.a is fixed, which is all a saturation needs (`plane`).
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
from mqmqa import equilibrium as eq  # noqa: E402
import paper_energy as P  # noqa: E402

ELEMENTS = ["Na", "Si", "F", "O"]
RESID_TOL = 0.1      # J/mol; moves a saturation temperature by about 0.002 K at most
# The engine-as-shipped runs are listed, not scored; their analytic gradient stalls at a few J/mol
# where a quadruplet is near zero, which moves a temperature by well under 1 K.
RESID_TOL_ENGINE = 10.0
R_PAPER = 8.31451


def balance_matrix(params=None):
    p = params or P._DEFAULT
    A = np.zeros((4, 9))
    for q in range(9):
        e = np.zeros(9)
        e[q] = 1.0
        amt = P._ion_amounts(e, p.Z)
        A[:, q] = [amt[P._IONS.index(s)] for s in ELEMENTS]
    return A


class Liquid:
    def __init__(self, T, weight, backend="paper", db=None, params=None, reciprocal_dg0="printed"):
        self.T, self.w, self.backend, self.rdg0 = float(T), weight, backend, reciprocal_dg0
        self.params = params or P._DEFAULT
        self.A = balance_matrix(self.params)
        if backend in ("engine", "file"):
            inp = eq.build_inputs(db, db.phase_index("LIQUID"), T)
            self.inp = inp
            name = {"NA": "Na", "SI": "Si", "F": "F", "O": "O"}
            perm = np.zeros((9, 9))      # engine order -> paper order
            for k, (a, b, x, y) in enumerate(inp["quads"]):
                lab = (name[inp["cat_el"][a]], name[inp["cat_el"][b]],
                       name[inp["an_el"][x]], name[inp["an_el"][y]])
                j = next(i for i, pq in enumerate(P.QUADS)
                         if sorted(pq[:2]) == sorted(lab[:2]) and sorted(pq[2:]) == sorted(lab[2:]))
                perm[j, k] = 1.0
            self.to_engine = perm.T
        elif backend != "paper":
            raise ValueError(backend)

    def G(self, n):
        kw = dict(weight=self.w, reciprocal_dg0=self.rdg0, params=self.params)
        if self.backend == "paper":
            return P.gibbs(n, self.T, **kw)
        ne = self.to_engine @ n
        s = ne.sum()
        side = 0.0 if self.backend == "file" else (P.gibbs(n, self.T, eq21=True, eq22=True, **kw)
                                                   - P.gibbs(n, self.T, eq21=False, eq22=False, **kw))
        with _engine_weight(self.w):
            return s * eq.gibbs_per_quad(self.inp, ne / s) + side

    def _side_any(self, n):
        kw = dict(weight=self.w, reciprocal_dg0=self.rdg0, params=self.params)
        return (P.gibbs_any(n, self.T, eq21=True, eq22=True, **kw)
                - P.gibbs_any(n, self.T, eq21=False, eq22=False, **kw))

    def grad(self, n, active):
        """Exact partial derivatives: complex step on paper_energy, and for the engine its own
        analytic gradient (tests/test_energy_gradients.py) plus the complex step of the side terms."""
        h = 1e-30
        out = np.zeros(9)
        if self.backend == "paper":
            kw = dict(weight=self.w, reciprocal_dg0=self.rdg0, params=self.params)
            for q in active:
                e = n.astype(complex)
                e[q] += h * 1j
                out[q] = P.gibbs_any(e, self.T, **kw).imag / h
            return out
        ne = self.to_engine @ n
        s = ne.sum()
        x = ne / s
        with _engine_weight(self.w):
            g, dg = _engine_g_and_grad(self.inp, self.T, x)
        dg = np.where(x > 0, dg, 0.0)     # absent quadruplets: log(0) there, and not varied
        out = self.to_engine.T @ (g + dg - x @ dg)
        for q in active if self.backend == "engine" else ():
            e = n.astype(complex)
            e[q] += h * 1j
            out[q] += self._side_any(e).imag / h
        return out

    def solve(self, b, n0=None, max_iter=100, starts=40):
        """Minimum of G at element amounts b {element: mol}: (n, G, mu, iterations).

        A Newton run can stall where one amount is tiny, short of the minimum, so a result is
        accepted only if its gradient in the balance's null space is below RESID_TOL; otherwise
        it is started again from another interior point. No unconverged result is returned."""
        bv = np.array([b.get(e, 0.0) for e in ELEMENTS])
        active = [q for q in range(9) if all(bv[k] > 0 for k in range(4) if self.A[k, q] > 0)]
        A = self.A[:, active]
        _, sv, Vt = np.linalg.svd(A)
        rank = int((sv > 1e-10 * sv[0]).sum())
        N = Vt[rank:].T
        if N.shape[1] == 0:                      # a pure liquid: the balance fixes the amounts
            x = np.linalg.lstsq(A, bv, rcond=None)[0]
            return self._finish(x, active, A, 0)
        warm = n0 is not None and np.all(n0[active] > 0) and np.allclose(A @ n0[active], bv, atol=1e-10)
        centre = _interior(A, bv)
        rng = np.random.default_rng(0)
        for k in range(starts):
            if k == 0:
                x0 = n0[active].copy() if warm else centre
            elif k == 1 and warm:
                x0 = centre
            else:
                x0 = _elsewhere(centre, N, rng)
            x, resid, it = self._newton(x0, active, N, max_iter)
            if resid < (RESID_TOL if self.backend == "paper" else RESID_TOL_ENGINE):
                return self._finish(x, active, A, it)
        raise RuntimeError(f"liquid did not converge from {starts} starts (last residual {resid:.2e} J/mol)")

    def minima(self, b, starts=8, seed=1):
        """G of every converged minimization from `starts` random interior points (one value
        when there is a single minimum at this composition)."""
        bv = np.array([b.get(e, 0.0) for e in ELEMENTS])
        active = [q for q in range(9) if all(bv[k] > 0 for k in range(4) if self.A[k, q] > 0)]
        A = self.A[:, active]
        _, sv, Vt = np.linalg.svd(A)
        N = Vt[int((sv > 1e-10 * sv[0]).sum()):].T
        centre, rng, out = _interior(A, bv), np.random.default_rng(seed), []
        for _ in range(starts):
            x, resid, _ = self._newton(_elsewhere(centre, N, rng), active, N, 100)
            if resid < RESID_TOL:
                out.append(self.G(_embed(x, active)))
        return out

    def _finish(self, x, active, A, it):
        n = _embed(x, active)
        g = self.grad(n, active)
        mu = np.linalg.lstsq(A.T, g[active], rcond=None)[0]
        return n, self.G(n), dict(zip(ELEMENTS, mu)), it

    def _newton(self, x, active, N, max_iter):
        full = lambda v: _embed(v, active)
        g = lambda v: self.grad(full(v), active)[active]
        it = 0
        for it in range(1, max_iter + 1):
            gz = N.T @ g(x)
            if np.max(np.abs(gz)) < 0.01 * RESID_TOL:
                break
            k = N.shape[1]
            H = np.zeros((k, k))
            for j in range(k):
                h = 1e-6 * x.min()
                d = N[:, j] * h
                H[:, j] = N.T @ (g(x + d) - g(x - d)) / (2 * h)
            H = 0.5 * (H + H.T)
            w, V = np.linalg.eigh(H)
            w = np.maximum(w, 1e-10 * max(np.abs(w).max(), 1.0))
            step = -N @ (V @ ((V.T @ gz) / w))
            t = 1.0
            while np.any(x + t * step <= 0):
                t *= 0.5
            Gx = self.G(full(x))
            while self.G(full(x + t * step)) > Gx + 1e-4 * t * (gz @ (N.T @ step)) and t > 1e-12:
                t *= 0.5
            if t <= 1e-12:
                break
            x = x + t * step
        return x, np.max(np.abs(N.T @ g(x))), it


class _engine_weight:
    """The engine's chi convention is global; hold it at this liquid's weight for one call."""
    def __init__(self, w):
        self.want = {0.5: "published", 1.0: "pycalphad"}[w]

    def __enter__(self):
        import mqmqa
        self.before = mqmqa.chi_convention()
        mqmqa.set_chi_convention(self.want)

    def __exit__(self, *exc):
        import mqmqa
        mqmqa.set_chi_convention(self.before)


def _engine_g_and_grad(inp, T, x):
    """The engine's energy per mole of quadruplets at fractions x and its partial derivatives."""
    from mqmqa._abi import _ffi, _lib
    ex = inp["ex"]
    ints = lambda v: _ffi.new("int[]", [int(a) for a in v])
    dbl = lambda v: _ffi.new("double[]", [float(a) for a in v])
    nq = len(x)
    X = dbl(x)
    ge, gx = _ffi.new("double[]", nq), _ffi.new("double[]", nq)
    _lib.mqmqa_ideal_mixing_gradient(T, inp["ncat"], inp["nan"], nq, ints(inp["qca"]), ints(inp["qcb"]),
                                     ints(inp["qax"]), ints(inp["qay"]), X, dbl(inp["Za"]), dbl(inp["Zb"]),
                                     dbl(inp["Zx"]), dbl(inp["Zy"]), dbl(np.ravel(inp["zeta"])),
                                     int(inp["soln_type"]), float(inp["R_own"]), ge)
    _lib.mqmqa_excess_gradient(inp["ncat"], inp["nan"], nq, ints(inp["qca"]), ints(inp["qcb"]),
                               ints(inp["qax"]), ints(inp["qay"]), X, dbl(inp["Za"]), dbl(inp["Zb"]),
                               dbl(inp["Zx"]), dbl(inp["Zy"]), int(inp["soln_type"]), len(ex["A"]),
                               ints(ex["mix"]), ints(ex["code"]), ints(ex["A"]), ints(ex["B"]),
                               ints(ex["X"]), ints(ex["Y"]), dbl(ex["p"]), dbl(ex["q"]), dbl(ex["L"]),
                               dbl(ex["r"]), ints(ex["addcat"]), ints(inp["cat_group"]),
                               ints(inp["an_group"]), gx)
    ref = np.array([eq.mqmqa.reference_energy(inp["qca"], inp["qcb"], inp["qax"], inp["qay"],
                                              list(np.eye(nq)[q]), inp["pcat"], inp["pan"], inp["pG"],
                                              inp["pstoich"], inp["Ztab"]) for q in range(nq)])
    return eq.gibbs_per_quad(inp, list(x)), ref + np.array(list(ge)) + np.array(list(gx))


def _elsewhere(centre, N, rng):
    """Another strictly positive point of the same balance, a random way toward the boundary."""
    d = N @ rng.standard_normal(N.shape[1])
    room = min((c / -v for c, v in zip(centre, d) if v < 0), default=1.0)
    return centre + rng.uniform(0.05, 0.95) * room * d


def _embed(v, active):
    n = np.zeros(9)
    n[active] = v
    return n


def _interior(A, bv):
    """The balance point that maximizes the smallest amount (an LP), so every amount starts > 0."""
    from scipy.optimize import linprog
    k = A.shape[1]
    c = np.zeros(k + 1)
    c[-1] = -1.0
    r = linprog(c, A_ub=np.hstack([-np.eye(k), np.ones((k, 1))]), b_ub=np.zeros(k),
                A_eq=np.hstack([A, np.zeros((A.shape[0], 1))]), b_eq=bv,
                bounds=[(0, None)] * (k + 1), method="highs")
    if r.status != 0 or r.x[-1] <= 0:
        raise RuntimeError("no liquid with every quadruplet present at this composition")
    return r.x[:k]


def plane(mu, formula):
    """mu.a for a neutral formula {element: amount}."""
    return sum(v * mu[e] for e, v in formula.items())
