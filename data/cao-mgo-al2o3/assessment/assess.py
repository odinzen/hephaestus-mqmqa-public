"""CaO-MgO-Al2O3 ternary-level liquid term, by the rule in RULE.md: fitted to Rankin & Merwin's six
invariant points on the five-oxide file, the quench runs held out (score.py scores them).
Run:  python assess.py [--scan] [--term=caal_mg|mgal_ca|camg_al --a=J] [--workers=N]
"""
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "data" / "slag5"))

import score   # noqa: E402

PRIOR = 50000.0
# term name: (binary as oriented in data/slag5/liquid.py, additional cation)
TERMS = {"caal_mg": (("CaO", "AlO1.5"), "MgO"), "mgal_ca": (("MgO", "AlO1.5"), "CaO"),
         "camg_al": (("CaO", "MgO"), "AlO1.5")}


def new_terms(term, a):
    """term and a may be one name and value or lists of them."""
    terms, vals = ((term, a) if isinstance(term, (list, tuple)) else ([term], [a]))
    out = {}
    for t, v in zip(terms, vals):
        pair, add = TERMS[t]
        out.setdefault(pair, []).append((v, 0.0, add))
    return out


def write(term, a, path):
    import build_dat as B
    return B.build(out=path, new=new_terms(term, a) if term else None)


def invariants():
    out = []
    for r in score.rows():
        if r["kind"] == "invariant_point":
            c = (float(r["cao_wt"]), float(r["al2o3_wt"]), float(r["mgo_wt"]))
            out.append((r["field"], score.cations(*c), float(r["T_C"]) + score.K, float(r["T_unc_C"]) or 15.0))
    return out


def invariant_residuals(term, a, workers=6):
    tag = "_".join(term) if isinstance(term, (list, tuple)) else term
    path = write(term, a, Path(tempfile.gettempdir()) / f"_cma_{tag}.dat")
    inv = invariants()
    with Pool(workers, initializer=score._init, initargs=(str(path),)) as pool:
        res = pool.map(score.liquidus, [x for _, x, _, _ in inv], chunksize=1)
    r = np.array([(Tl - T) / max(sig, 15.0) for (_, _, T, sig), (Tl, _) in zip(inv, res)])
    return r, res


def cost(term, a, workers=6):
    r, _ = invariant_residuals(term, a, workers)
    c = 0.5 * float(r @ r) + 0.5 * float(np.sum((np.atleast_1d(a) / PRIOR) ** 2))
    print(f"    {term} a={np.round(a, 1).tolist()}  cost {c:8.3f}  invariant misses {np.round(r * 15).astype(int).tolist()} K",
          flush=True)
    return c


def fit(term, workers=6):
    sol = minimize_scalar(lambda a: cost(term, a, workers), bounds=(-200000.0, 100000.0),
                          method="bounded", options=dict(xatol=500.0, maxiter=25))
    return sol.x, sol.fun


def fit_two(terms, a0, workers=6):
    from scipy.optimize import minimize
    sol = minimize(lambda v: cost(list(terms), list(v), workers), a0, method="Nelder-Mead",
                   options=dict(initial_simplex=[a0, [a0[0] + 15000, a0[1]], [a0[0], a0[1] - 30000]],
                                xatol=500.0, fatol=0.05, maxfev=45))
    return sol.x, sol.fun


if __name__ == "__main__":
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 6)
    two = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--two=")), None)
    if two:
        a0 = [float(v) for v in next(a.split("=")[1] for a in sys.argv if a.startswith("--a0=")).split(",")]
        x, f = fit_two(two, a0, w)
        print(f"  {two}: a = {np.round(x, 1).tolist()} J, cost {f:.3f}", flush=True)
    elif "--scan" in sys.argv:
        best = {}
        for term in TERMS:
            print(f"  fitting {term}", flush=True)
            best[term] = fit(term, w)
            print(f"  {term}: a = {best[term][0]:.1f} J, cost {best[term][1]:.3f}", flush=True)
        t = min(best, key=lambda k: best[k][1])
        print(f"best single term: {t}, a = {best[t][0]:.1f} J")
    else:
        term = next((a.split("=")[1] for a in sys.argv if a.startswith("--term=")), None)
        a = next((float(x.split("=")[1]) for x in sys.argv if x.startswith("--a=")), 0.0)
        r, res = invariant_residuals(term, a, w)
        for (f, _, T, _), (Tl, prim), e in zip(invariants(), res, r):
            print(f"  {f:8s} {T - score.K:6.0f} C  model {Tl - score.K:6.0f} C  {e:+.2f} sigma  {'/'.join(prim)}")
        print(f"  invariant RMS {np.sqrt(np.mean((r * 15) ** 2)):.1f} K")
