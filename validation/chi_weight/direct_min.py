"""A direct minimization of the total Gibbs energy, written for the solver check and sharing
nothing with gem but the energy of each phase.

The liquid is taken as quadruplet amounts (one or two copies, so a miscibility gap can open),
the compounds as amounts, and scipy's SLSQP minimizes their summed G under the element balance
from many random starts. The liquid's energy is equilibrium.gibbs_per_quad, the energy that
tests/test_reciprocal_chi_vs_pycalphad.py checks term by term against Eq. A.9 at the 0.5
weight and against pycalphad at 1.0.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "python"))
from mqmqa import equilibrium as eq  # noqa: E402

R = 8.31451


@dataclass
class Direct:
    G: float                 # J, for the element amounts given
    liquids: list            # per liquid copy: (moles of atoms, {element: mole fraction})
    compounds: dict          # name -> moles of formula units
    mu: dict                 # element -> J/mol, from the gradient at the minimum (the
                             # least-norm set where charge balance leaves a direction free)
    heights: list            # (element vector, mu.a) for every quadruplet of the liquid
    starts: int
    spread: float            # J, worst minus best of the converged starts within 1 J of best


def _liquid_terms(db, liquid, T, elements):
    p = db.phase_index(liquid)
    inp = eq.build_inputs(db, p, T, components=elements)
    nq = len(inp["quads"])
    A = np.zeros((len(elements), nq))
    for q in range(nq):
        e = np.zeros(nq)
        e[q] = 1.0
        for el, n in eq.element_moles(inp, e).items():
            A[elements.index(el), q] = n

    def g(n):
        s = n.sum()
        if s <= 0.0:
            return 0.0
        return s * eq.gibbs_per_quad(inp, n / s)
    return inp, A, g


def minimize_total(db, T, amounts, liquid, compounds, copies=None, starts=40, seed=1):
    """Lowest total G of liquid copies plus compounds for element amounts {el: mol}. By
    default as many liquid copies as the phase rule allows (independent element rows)."""
    elements = [e for e, _ in db.elements if amounts.get(e, 0.0) > 0.0]
    b = np.array([amounts[e] for e in elements])
    inp, AL, gL = _liquid_terms(db, liquid, T, elements)
    if copies is None:
        copies = int(np.linalg.matrix_rank(AL))
    nq = AL.shape[1]
    all_el = [e for e, _ in db.elements]
    names, AS, GS = [], [], []
    for i, name in enumerate(db.stoich):
        if name not in compounds:
            continue
        v = db.stoich_elements(i)
        if any(v[k] > 0 and all_el[k] not in elements for k in range(len(v))):
            continue
        names.append(name)
        AS.append([v[all_el.index(e)] for e in elements])
        GS.append(db.stoich_gibbs(i, T))
    AS = np.array(AS).T if names else np.zeros((len(elements), 0))
    GS = np.array(GS)
    A = np.hstack([AL] * copies + [AS])
    scale = R * T * b.sum()

    def f(v):
        tot = sum(gL(v[c * nq:(c + 1) * nq]) for c in range(copies))
        return (tot + float(GS @ v[copies * nq:])) / scale

    # Charge balance makes the element rows dependent (Na + K = Cl + F in moles of charge),
    # which SLSQP's subproblem does not survive, so constrain an independent set of rows.
    U, sv, _ = np.linalg.svd(A, full_matrices=False)
    keep = U[:, sv > 1e-10 * sv[0]].T
    Ac, bc = keep @ A, keep @ b
    cons = {"type": "eq", "fun": lambda v: Ac @ v - bc, "jac": lambda v: Ac}
    rng = np.random.default_rng(seed)
    best, found = None, []
    for _ in range(starts):
        v0 = rng.uniform(0.0, 1.0, A.shape[1]) * rng.integers(0, 2, A.shape[1])
        v0 += 1e-3
        v0 *= b.sum() / max((A @ v0).sum(), 1e-300)
        r = minimize(f, v0, method="SLSQP", bounds=[(0.0, None)] * A.shape[1],
                     constraints=[cons], options={"ftol": 1e-15, "maxiter": 2000})
        if not np.all(np.abs(A @ r.x - b) < 1e-9 * b.sum()):
            continue
        # polish from the converged point: a second pass removes SLSQP's early stops
        r2 = minimize(f, r.x, method="SLSQP", bounds=[(0.0, None)] * A.shape[1],
                      constraints=[cons], options={"ftol": 1e-16, "maxiter": 2000})
        x = r2.x if r2.fun <= r.fun and np.all(np.abs(A @ r2.x - b) < 1e-9 * b.sum()) else r.x
        val = f(x) * scale
        found.append(val)
        if best is None or val < best[0]:
            best = (val, x)
    if best is None:
        raise RuntimeError("no start met the element balance")
    G, v = best
    # SLSQP meets the balance to about 1e-10 mol, which is worth 1e-4 J here, so the best
    # point is moved onto the balance exactly before its energy is compared with gem's.
    v = _feasible(v, Ac, bc)
    G = f(v) * scale
    near = [g for g in found if g - G < 1.0]
    liquids = []
    for c in range(copies):
        n = v[c * nq:(c + 1) * nq]
        el = AL @ n
        if el.sum() > 1e-9 * b.sum():
            liquids.append((el.sum(), {e: el[k] / el.sum() for k, e in enumerate(elements)}))
    comp = {names[k]: v[copies * nq + k] for k in range(len(names))
            if v[copies * nq + k] > 1e-9 * b.sum()}
    mu = _potentials(v, nq, copies, gL, AL, AS, GS, elements, b)
    heights = [({e: AL[k, q] for k, e in enumerate(elements)}, float(AL[:, q] @ mu))
               for q in range(nq)]
    return Direct(G, liquids, comp, dict(zip(elements, map(float, mu))), heights,
                  len(found), max(near) - G)


def _feasible(v, Ac, bc, rounds=5):
    """Least-norm move onto Ac v = bc keeping v >= 0 (components at their bound stay there)."""
    v = v.copy()
    free = v > 0.0
    for _ in range(rounds):
        M = Ac[:, free]
        v[free] += np.linalg.lstsq(M, bc - Ac @ v, rcond=None)[0]
        neg = v < 0.0
        if not neg.any():
            break
        v[neg] = 0.0
        free &= ~neg
    return v


def plane_check(db, T, amounts, liquid, compounds, mu, starts=40, seed=2):
    """Lowest G - mu.a per mole of atoms over every liquid composition (SLSQP from random
    starts over quadruplet fractions) and over every compound, for element potentials mu.
    Nonnegative everywhere means no state of either lies below gem's plane, which is the
    condition for gem's result to be the global minimum."""
    elements = [e for e, _ in db.elements if amounts.get(e, 0.0) > 0.0]
    m = np.array([mu.get(e, 0.0) for e in elements])
    inp, AL, gL = _liquid_terms(db, liquid, T, elements)
    nq = AL.shape[1]
    scale = R * T

    def df(x):
        x = np.abs(x)
        a = AL @ x
        return (gL(x) - m @ a) / a.sum()
    cons = {"type": "eq", "fun": lambda x: np.array([x.sum() - 1.0]), "jac": lambda x: np.ones((1, nq))}
    rng = np.random.default_rng(seed)
    lowest, where = np.inf, None
    for _ in range(starts):
        x0 = rng.dirichlet(np.ones(nq) * 0.5) + 1e-6
        x0 /= x0.sum()
        r = minimize(lambda x: df(x) / scale, x0, method="SLSQP", bounds=[(0.0, 1.0)] * nq,
                     constraints=[cons], options={"ftol": 1e-15, "maxiter": 2000})
        val = df(r.x / r.x.sum())
        if val < lowest:
            lowest, where = val, r.x / r.x.sum()
    all_el = [e for e, _ in db.elements]
    solids = {}
    for i, name in enumerate(db.stoich):
        if name not in compounds:
            continue
        v = db.stoich_elements(i)
        if any(v[k] > 0 and all_el[k] not in elements for k in range(len(v))):
            continue
        a = np.array([v[all_el.index(e)] for e in elements])
        solids[name] = (db.stoich_gibbs(i, T) - m @ a) / a.sum()
    a = AL @ where
    return {"liquid_lowest": float(lowest),
            "liquid_at": {e: float(a[k] / a.sum()) for k, e in enumerate(elements)},
            "compound_lowest": min(solids.values()) if solids else None,
            "compound_name": min(solids, key=solids.get) if solids else None}


def _potentials(v, nq, copies, gL, AL, AS, GS, elements, b):
    """Element potentials that make every present species sit on the plane: dG/dn of each
    quadruplet holding more than 1e-7 of its copy (central differences, G being first order
    homogeneous in the amounts) and G of each compound present, solved in least squares."""
    rows, rhs = [], []
    for c in range(copies):
        n = v[c * nq:(c + 1) * nq].copy()
        s = n.sum()
        if s <= 1e-9 * b.sum():
            continue
        for q in range(nq):
            if n[q] < 1e-7 * s:
                continue
            h = 1e-6 * s
            up, dn = n.copy(), n.copy()
            up[q] += h
            dn[q] -= h
            rows.append(AL[:, q])
            rhs.append((gL(up) - gL(dn)) / (2 * h))
    for k in range(AS.shape[1]):
        if v[copies * nq + k] > 1e-9 * b.sum():
            rows.append(AS[:, k])
            rhs.append(GS[k])
    M, y = np.array(rows), np.array(rhs)
    return np.linalg.lstsq(M, y, rcond=None)[0]


def atoms(amounts):
    return sum(amounts.values())

