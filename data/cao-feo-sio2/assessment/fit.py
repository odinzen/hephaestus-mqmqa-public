"""CaO-FeO-SiO2 ternary terms by RULE.md: fitted to the FetO activities of Elliott 1955, Fig. 4, at
1873 K on the five-oxide file, then the face checked for a liquid split (data/slag5/split.py).

a(FeO) of the liquid comes from the tangent of G per mole of cations toward the FeO corner,
mu_FeO = G + dG/dt along x + t (e_FeO - x), against pure liquid FeO; the derivative is the slope
of the least-squares quadratic through five solves 1e-4 apart.

Run:  python fit.py [--score] [--select] [--at=term=a,...] [--workers=N]
"""
import os
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

# one BLAS thread per worker; with the default every pool worker starts a full set and they
# thrash (26 min for a pass that takes 7 s in one process)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np    # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "data" / "slag5"))

import split      # noqa: E402

T = 1873.15
R = 8.314462618
SIG = 0.10                     # ln a
PRIOR = 50000.0                # J
H = 2000.0                     # J, finite-difference step of the fit
STEP = 1e-4                    # composition step of the activity
DATA = HERE.parent / "elliott_1955_fig4.csv"
# term -> (pair as data/slag5/liquid.py orients it, additional oxide)
TERMS = {"cafe_si": (("CaO", "FeO"), "SiO2"), "casi_fe": (("CaO", "SiO2"), "FeO"),
         "fesi_ca": (("FeO", "SiO2"), "CaO")}


def points(spacing=0.05):
    """(a, x_SiO2, x_FeO) one every `spacing` along each curve, and the mask of the fitted ones."""
    d = np.loadtxt(DATA, delimiter=",", skiprows=1)
    out = []
    for a in sorted(set(d[:, 0])):
        kept = []
        for p in d[d[:, 0] == a]:
            if all(np.hypot(p[1] - q[1], p[2] - q[2]) >= spacing - 1e-9 for q in kept):
                kept.append(p)
        out += kept
    p = np.array(out)
    xs, xf = p[:, 1], p[:, 2]
    xc = 1 - xs - xf
    fit = (np.minimum(np.minimum(xc, xf), xs) >= 0.05) & (xs <= 0.5) & (xc <= 0.55)
    return p, fit


def _cations(xs, xf):
    x = np.zeros(len(split.CATIONS))
    x[split.CATIONS.index("CA")], x[split.CATIONS.index("FE")], x[split.CATIONS.index("SI")] = 1 - xs - xf, xf, xs
    return x


def ln_a(task):
    """ln a(FeO) of the liquid at (x_SiO2, x_FeO), pure liquid FeO the reference."""
    path, xs, xf = task
    x = _cations(xs, xf)
    e = _cations(0.0, 1.0)
    g = [split._energy((path, T, x + k * STEP * (e - x)))[0] for k in range(-2, 3)]
    slope = (2 * (g[4] - g[0]) + g[3] - g[1]) / (10 * STEP)
    g0 = split._energy((path, T, e))[0]
    return (g[2] + slope - g0) / (R * T)


def new_terms(terms):
    out = {}
    for name, a in terms.items():
        pair, add = TERMS[name]
        out.setdefault(pair, []).append((float(a), 0.0, add))
    return out


def write(terms, path):
    import build_dat as B
    return B.build(out=path, new=new_terms(terms) if terms else None)


class Fit:
    def __init__(self, workers):
        self.p, self.mask = points()
        self.pool = Pool(workers)
        self.dir = Path(tempfile.mkdtemp(prefix="cfs_"))
        self.n = 0

    def model(self, terms_list):
        """ln a at every point for each trial."""
        tasks = []
        for terms in terms_list:
            self.n += 1
            path = str(write(terms, self.dir / f"t{self.n % 64}.dat")) + f"#{self.n}"
            tasks += [(path, xs, xf) for _, xs, xf in self.p]
        m = np.array(self.pool.map(ln_a, tasks, chunksize=4))
        return m.reshape(len(terms_list), len(self.p))

    def residuals(self, lna, terms):
        """Weighted residuals of the fitted points, the offset set to its best value, and the priors."""
        d = lna[self.mask] - np.log(self.p[self.mask, 0])
        off = -d.mean()
        return np.concatenate([(d + off) / SIG, [a / PRIOR for a in terms.values()]]), off

    def cost(self, terms):
        r, _ = self.residuals(self.model([terms])[0], terms)
        return 0.5 * r @ r

    def solve(self, terms, iters=10):
        names = list(terms)
        p = np.array([terms[k] for k in names], float)
        for it in range(iters):
            trials = [dict(zip(names, p))] + [dict(zip(names, p + H * np.eye(len(p))[i])) for i in range(len(p))]
            ms = self.model(trials)
            r0, _ = self.residuals(ms[0], trials[0])
            J = np.column_stack([(self.residuals(ms[i + 1], trials[i + 1])[0] - r0) / H for i in range(len(p))])
            step = np.linalg.lstsq(J, -r0, rcond=None)[0]
            lam, c0 = 1.0, 0.5 * r0 @ r0
            while lam > 1e-3:
                trial = dict(zip(names, p + lam * step))
                c = self.cost(trial)
                if c < c0:
                    break
                lam /= 2
            else:
                break
            p = p + lam * step
            print(f"    iter {it + 1} {dict(zip(names, np.round(p).tolist()))} cost {c:.2f}", flush=True)
            if abs(c0 - c) < 0.01:
                break
        return dict(zip(names, p)), self.cost(dict(zip(names, p)))

    def report(self, terms):
        lna = self.model([terms])[0]
        r, off = self.residuals(lna, terms)
        d = lna - np.log(self.p[:, 0]) + off
        print(f"terms {({k: round(v, 1) for k, v in terms.items()})}, offset {off:+.3f}, cost {0.5 * r @ r:.2f}")
        print(f"  fitted {self.mask.sum()} points: RMS ln a {np.sqrt((d[self.mask] ** 2).mean()):.3f}; "
              f"reported {(~self.mask).sum()}: RMS {np.sqrt((d[~self.mask] ** 2).mean()):.3f}")
        for a in sorted(set(self.p[:, 0])):
            s = (self.p[:, 0] == a) & self.mask
            if s.any():
                print(f"    a = {a:.1f}: {s.sum():2d} points, mean {d[s].mean():+.3f}, worst {d[s][np.argmax(abs(d[s]))]:+.3f}")
        path = str(write(terms, self.dir / "report.dat")) + f"#r{self.n}"
        x, h = split.measure([path], (1773.0, 1873.0), 20, self.pool, face=("CA", "FE", "SI"))
        basic = x[:, split.CATIONS.index("SI")] <= 0.5
        for (_, Tk), hh in h.items():
            hb = np.where(basic, hh, 0.0)
            i = int(np.argmax(hb))
            print(f"  face split {Tk:.0f} K: {int((hb > 1.0).sum())} basic points above the hull by more than 1 J, "
                  f"largest {hb[i]:.1f} J at Ca {x[i, 0]:.2f} Fe {x[i, 1]:.2f} Si {x[i, 4]:.2f}")


def select(f):
    names, terms = [], {}
    c = f.cost(terms)
    print(f"baseline (no term): cost {c:.2f}", flush=True)
    while len(names) < len(TERMS):
        best = None
        for k in TERMS:
            if k in names:
                continue
            t, ck = f.solve({**terms, k: 0.0})
            print(f"  + {k}: cost {ck:.2f}", flush=True)
            if best is None or ck < best[2]:
                best = (k, t, ck)
        k, t, ck = best
        print(f"  best addition {k}: cost {c:.2f} -> {ck:.2f}", flush=True)
        if c - ck <= 2.0:
            break
        names.append(k)
        terms, c = t, ck
    print(f"selected: {({k: round(v, 1) for k, v in terms.items()})}, cost {c:.2f}")
    return terms


if __name__ == "__main__":
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 16)
    f = Fit(w)
    at = next((a[5:] for a in sys.argv if a.startswith("--at=")), None)
    if "--score" in sys.argv:
        f.report({})
    elif at:
        f.report({k: float(v) for k, v in (s.split("=") for s in at.split(","))})
    elif "--select" in sys.argv:
        f.report(select(f))
