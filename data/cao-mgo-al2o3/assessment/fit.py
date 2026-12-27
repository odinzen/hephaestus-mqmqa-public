"""CaO-MgO-Al2O3 by rule 2 of RULE.md: the Ca3MgAl4O10 enthalpy and, where they earn it, ternary
liquid terms, fitted to de Aza et al. 1999 (with Majumdar's points it quotes) and Lee, Park & Jung
2023 on the five-oxide file with Ca12Al14O33 (air). Rankin & Merwin stay held out (score.py).

Each measured liquid scores every solid it was saturated with: the temperature at which that
solid first appears in the measured liquid composition, the other solids held out, minus the
measured temperature.
Run:  python fit.py [--select] [--at=dH[,term=a,...]] [--write=dH[,term=a,...]] [--workers=N]
"""
import csv
import os
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "data" / "slag5"))

import score     # noqa: E402
from assess import TERMS, new_terms   # noqa: E402

PRIOR = 50000.0
H = 2000.0                     # J, finite-difference step
HALITE_GRID = 50
SOLID = {"MgO": "periclase", "CaO": "lime", "MgAl2O4": "SPINEL", "CaAl2O4": "CA",
         "CaAl4O7": "CA2", "Ca3Al2O6": "C3A", "Ca12Al14O33": "C12A7", "Ca3MgAl4O10": "C3MA2"}


def _cations(cao, al2o3, mgo):
    return score.cations(float(cao), float(al2o3), float(mgo))


def points():
    """[(label, cations, T in K, sigma K, [solid names as score.solids reports them])]"""
    out = []
    for r in csv.DictReader(open(HERE.parent / "deaza_1999.csv", encoding="utf-8")):
        if r["source"].startswith(("Rankin", "Ramakrishna")):
            continue                       # held out, and superseded (RULE.md rule 2)
        T = float(r["T_C"]) + score.K
        if r["kind"] == "univariant_liquid":
            sig = 15.0
            lab = f"deAza {r['table']} {r['T_C']} C"
        else:
            sig = max(float(r["T_unc_C"] or 0.0), 10.0)
            lab = f"{r['point']} {r['T_C']} C"
        out.append((lab, _cations(r["cao_wt"], r["al2o3_wt"], r["mgo_wt"]), T, sig,
                    [SOLID[s.strip()] for s in r["solids"].split("+")]))
    lee = {}
    for r in csv.DictReader(open(HERE.parent / "lee_park_jung_2023.csv", encoding="utf-8")):
        lee.setdefault(r["sample"], {})[r["phase(Gl=glass/liquid)"]] = r
    for s, ph in lee.items():
        g = ph["Gl"]
        out.append((f"Lee {s} {g['T_C']} C", _cations(g["CaO_wt_pct"], g["Al2O3_wt_pct"], g["MgO_wt_pct"]),
                    float(g["T_C"]) + score.K, 15.0, [SOLID[k] for k in ("CaO", "MgO") if k in ph]))
    return out


_db = {}


def _database(key):
    """One file per trial slot, rewritten in place; the key carries the trial number."""
    if key not in _db:
        import mqmqa
        if len(_db) >= 8:
            _db.clear()
        _db[key] = mqmqa.Database.read(key.split("#")[0])
    return _db[key]


def _present(db, T, x, solid):
    from mqmqa import gem
    phase = "HALITE" if solid in ("lime", "periclase") else solid
    hold = [p for p in db.phase_names if "LIQUID" not in p and p != phase] + \
           [c for c in db.stoich if c != phase]
    # Lime and periclase are two composition sets of HALITE. The solver's default start grid
    # (6 steps per edge) can miss a small periclase set beside lime, as at Lee sample 6 near
    # 1960 K, where the state it returns lies 0.1 J/mol above the true one. 20 steps still
    # missed it at Lee 1-4; 50, 100 and 200 agree at every lime and periclase pair.
    r = gem.equilibrium(db, T, score.amounts(x), suspend=hold, grid=HALITE_GRID if phase == "HALITE" else 0)
    for s in r.sets:
        if s.phase != phase:
            continue
        if phase != "HALITE":
            return True
        is_lime = s.x.get("CA", 0) > s.x.get("MG", 0)
        if is_lime == (solid == "lime"):
            return True
    return False


def appear(task):
    """Temperature at which `solid` first appears in liquid x, to 0.5 K, searched from `hint` (the
    last trial's answer) outward and capped 300 K either side of the measured T."""
    path, x, T, solid, hint = task
    db = _database(path)
    cap_lo, cap_hi = T - 300.0, T + 300.0
    step = 8.0
    lo, hi = max(hint - step, cap_lo), min(hint + step, cap_hi)
    while _present(db, hi, x, solid):
        if hi >= cap_hi:
            return cap_hi
        lo, step = hi, step * 2
        hi = min(hi + step, cap_hi)
    while not _present(db, lo, x, solid):
        if lo <= cap_lo:
            return cap_lo
        hi, step = lo, step * 2
        lo = max(lo - step, cap_lo)
    while hi - lo > 0.5:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if _present(db, m, x, solid) else (lo, m)
    return 0.5 * (lo + hi)


def write(dh, terms, path, air=True):
    import build_dat as B
    import solids as S
    S.COMPOUNDS["C3MA2"] = (S.COMPOUNDS["C3MA2"][0], S._cma.c3ma2(dh))
    names, vals = list(terms), list(terms.values())
    return B.build(out=path, new=new_terms(names, vals) if names else None, air=air)


class Fit:
    def __init__(self, workers):
        self.pts = points()
        self.pool = Pool(workers)
        self.n = 0
        self.hints = None      # answers of the first trial, where every later search starts

    def residuals_many(self, trials):
        """Residuals of several (dH, terms) trials in one pool pass, so a Jacobian's columns
        run side by side."""
        tasks = []
        for slot, (dh, terms) in enumerate(trials):
            self.n += 1
            path = str(Path(tempfile.gettempdir()) / f"_cma_fit_{os.getpid()}_{slot}.dat")
            write(dh, terms, path)
            tasks.append([(f"{path}#{self.n}", x, T, s) for _, x, T, _, sols in self.pts for s in sols])
        hints = self.hints or [T for _, _, T, _ in tasks[0]]
        flat = [t + (h,) for ts in tasks for t, h in zip(ts, hints)]
        allT = self.pool.map(appear, flat, chunksize=1)
        m = len(hints)
        out = []
        for i in range(len(trials)):
            Ts = allT[i * m:(i + 1) * m]
            if self.hints is None:
                self.hints = Ts
            r, k = [], 0
            for _, _, T, sig, sols in self.pts:
                for _ in sols:
                    r.append((Ts[k] - T) / sig)
                    k += 1
            out.append((np.array(r), Ts))
        return out

    def residuals(self, dh, terms):
        return self.residuals_many([(dh, terms)])[0]

    def vectors(self, ps, names):
        res = self.residuals_many([(p[0], dict(zip(names, p[1:]))) for p in ps])
        return [np.concatenate([r, np.asarray(p) / PRIOR]) for (r, _), p in zip(res, ps)]

    def vector(self, p, names):
        return self.vectors([p], names)[0]

    def cost(self, p, names):
        v = self.vector(p, names)
        return 0.5 * float(v @ v)

    def solve(self, p0, names, iters=8):
        """Levenberg-Marquardt with a fixed-step Jacobian."""
        p = np.array(p0, float)
        v = self.vector(p, names)
        lam = 1e-3
        for it in range(iters):
            J = np.column_stack([(vp - v) / H for vp in self.vectors([p + H * e for e in np.eye(len(p))], names)])
            A, g = J.T @ J, J.T @ v
            while True:
                step = -np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), g)
                v2 = self.vector(p + step, names)
                if v2 @ v2 < v @ v:
                    p, v, lam = p + step, v2, lam / 5
                    break
                lam *= 10
                if lam > 1e6:
                    return p, 0.5 * float(v @ v)
            print(f"    iter {it + 1} {dict(zip(['dH'] + names, np.round(p).tolist()))} cost {0.5 * v @ v:.2f}",
                  flush=True)
            if np.max(np.abs(step)) < 300.0:
                break
        return p, 0.5 * float(v @ v)

    def report(self, dh, terms):
        r, Ts = self.residuals(dh, terms)
        k = 0
        for lab, _, T, sig, sols in self.pts:
            row = []
            for s in sols:
                row.append(f"{s} {Ts[k] - T:+5.0f}")
                k += 1
            print(f"  {lab:24s} " + "   ".join(row))
        miss = r * np.array([sig for *_, sig, sols in self.pts for _ in sols])
        print(f"  RMS {np.sqrt(np.mean(miss ** 2)):.1f} K over {len(miss)} solid-liquid pairs, "
              f"cost {0.5 * r @ r + 0.5 * (dh / PRIOR) ** 2 + 0.5 * sum((a / PRIOR) ** 2 for a in terms.values()):.2f}")


def select(f):
    """Rule 2's greedy selection: the enthalpy alone, then the best remaining term while it pays."""
    names = []
    p, c = f.solve([-13530.0], names)
    print(f"baseline: dH {p[0]:.0f} J, cost {c:.2f}", flush=True)
    f.report(p[0], {})
    while len(names) < len(TERMS):
        trials = {}
        for t in TERMS:
            if t in names:
                continue
            print(f"  trying {t}", flush=True)
            trials[t] = f.solve(list(p) + [-20000.0], names + [t])
        best = min(trials, key=lambda t: trials[t][1])
        pb, cb = trials[best]
        print(f"  best addition {best}: cost {c:.2f} -> {cb:.2f}", flush=True)
        if c - cb <= 2.0:
            print("  not kept (gain 2 or less)", flush=True)
            break
        names, p, c = names + [best], pb, cb
    print(f"selected: dH {p[0]:.1f} J, terms {dict(zip(names, np.round(p[1:], 1).tolist()))}, cost {c:.2f}")
    f.report(p[0], dict(zip(names, p[1:])))
    return p[0], dict(zip(names, p[1:])), c


def _parse(s):
    parts = s.split(",")
    return float(parts[0]), {k: float(v) for k, v in (q.split("=") for q in parts[1:])}


if __name__ == "__main__":
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 18)
    at = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--at=")), None)
    out = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--write=")), None)
    if out:
        dh, terms = _parse(out)
        print("wrote", write(dh, terms, Path(tempfile.gettempdir()) / "_cma_air.dat"))
        sys.exit()
    f = Fit(w)
    if at:
        f.report(*_parse(at))
    elif "--select" in sys.argv:
        select(f)
