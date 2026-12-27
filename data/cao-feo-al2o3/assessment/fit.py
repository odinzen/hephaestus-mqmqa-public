"""CaO-FeO-Al2O3 ternary terms by RULE.md, fitted to Eissa et al. 1996's FeO activities at 1723 K on the
five-oxide file, Taniguchi et al. 1997 scored beside them, then the face checked for a liquid split.

a(FeO) of the liquid is the tangent construction of data/cao-feo-sio2/assessment/fit.py, against pure
liquid FeO. The measured activities are put on one reference first, the iron oxide melt saturated
with solid iron in the shipped Fe-O assessment (data/fe-o): Eissa's from his CO2/H2 ratios through
data/gas, Taniguchi's by moving his Eq. (10) for FeO(l) onto that melt.

Run:  python fit.py [--score] [--select] [--rule2] [--joint] [--at=term=a,...] [--workers=N]
--select is rule 1, --rule2 rule 2 (its grid goes to rule2_grid.csv). --joint is the diagnostic of
PROVENANCE.md, outside both rules (Taniguchi fitted too, sigma 0.6).
"""
import csv
import math
import os
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np    # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "python", ROOT / "data" / "slag5", ROOT / "data" / "fe-o"):
    sys.path.insert(0, str(p))

import split      # noqa: E402

R = 8.314462618
SIG = 0.10                     # ln a, Eissa
SIG_T = 0.6                    # ln a, Taniguchi's absolute level (rule 2)
PRIOR = 50000.0                # J
H = 2000.0                     # J, finite-difference step of the fit
STEP = 1e-4                    # composition step of the activity
FACE = ("CA", "FE", "AL")
M = {"CaO": 56.077, "Al2O3": 101.961, "Fe": 55.845}
# term -> (pair as data/slag5/liquid.py orients it, additional oxide)
TERMS = {"cafe_al": (("CaO", "FeO"), "AlO1.5"), "caal_fe": (("CaO", "AlO1.5"), "FeO"),
         "feal_ca": (("FeO", "AlO1.5"), "CaO")}


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fe_o_reference(temps):
    """{T: (mu_O of solid iron + oxide melt, dG of Fe(l) + 1/2 O2(1 atm) -> that melt)} from data/fe-o."""
    # data/fe-o and data/slag5 both have a build_dat; load this one under its own name
    fe_o = _load("fe_o_build_dat", ROOT / "data" / "fe-o" / "build_dat.py")
    import endmembers as em
    import validate
    path = Path(tempfile.gettempdir()) / f"_cfa_fe-o_{os.getpid()}.dat"
    fe_o.build(out=path, gas=True)
    f = validate.FeO(path)
    out = {}
    for T in temps:
        r = f.closed(T, 0.6)
        assert f.condensed(r) == ["BCC_A2", "FE-O-LIQUID"], f.condensed(r)
        half_o2 = 0.5 * (em.gibbs(em.o2_intervals()[0], T) + em.R_DB * T * math.log(101325.0 / 1e5))
        out[T] = (r.mu["O"], r.mu["FE"] - em.gibbs(em.fe_intervals()["LIQUID"], T) + r.mu["O"] - half_o2)
    return out


def _cations(feo, cao, al2o3):
    """Cation fractions in split.CATIONS order from moles of FeO, CaO and Al2O3."""
    x = np.zeros(len(split.CATIONS))
    x[split.CATIONS.index("CA")], x[split.CATIONS.index("FE")], x[split.CATIONS.index("AL")] = cao, feo, 2 * al2o3
    return x / x.sum()


def data():
    """(label, T, cation fractions, a measured, a as the paper prints it, fitted?) for every point."""
    import phase_diagram as pdg
    ref = fe_o_reference((1673.15, 1723.15))
    rows = []
    lines = (HERE.parent / "eissa_1996_table1.csv").read_text().splitlines()
    T = 1723.15
    for r in csv.DictReader(l for l in lines if not l.startswith("#")):
        mu_gas = pdg.mu_o_of_atmosphere(T, "CO2/H2 initial", float(r["CO2_H2"]))
        a = math.exp((mu_gas - ref[T][0]) / (8.3145 * T))
        f, c, al = (float(r[k]) for k in ("FeO_mol", "CaO_mol", "Al2O3_mol"))
        rows.append((f"Eissa {f:.1f}/{c:.1f}/{al:.1f}", T, _cations(f, c, al), a, float(r["a_FeO_reported"]), True))
    for line in (HERE.parent / "taniguchi_1997.csv").read_text().splitlines():
        if line.startswith(("#", "where")):
            continue
        where, t, cao, al, tfe, n, a, g = line.split(",")
        T = float(t) + 0.15
        nc, na = float(cao) / M["CaO"], float(al) / M["Al2O3"]
        if tfe:
            nf = float(tfe) / M["Fe"]
            n = nf / (nc + na + nf)
            a = float(g) * n
        else:
            n, a = float(n), float(a)
            nf = n * (nc + na) / (1 - n)
        shift = math.exp(((-256000.0 + 53.6 * T) - ref[T][1]) / (8.3145 * T))   # Eq. (10) -> iron-saturated melt
        rows.append((f"Taniguchi {where} N_FeO {n:.4f}", T, _cations(nf, nc, na), a * shift, a, False))
    return rows


def ln_a(task):
    """ln a(FeO) of the liquid at x, pure liquid FeO the reference."""
    path, T, x = task
    e = np.zeros(len(split.CATIONS))
    e[split.CATIONS.index("FE")] = 1.0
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


_slag5 = None


def write(terms, path):
    global _slag5
    if _slag5 is None:
        _slag5 = _load("slag5_build_dat", ROOT / "data" / "slag5" / "build_dat.py")
    # every face term given, zero where unset, so {} is the file without this face's terms
    return _slag5.build(out=path, new=new_terms({**{k: 0.0 for k in TERMS}, **terms}))


class Fit:
    def __init__(self, workers, joint_sigma=None):
        """joint_sigma: the --joint diagnostic, outside RULE.md, fits Taniguchi's points too at that sigma."""
        self.rows = data()
        self.mask = np.array([r[5] for r in self.rows])
        self.sig = np.where(self.mask, SIG, joint_sigma or np.inf)
        if joint_sigma:
            self.mask[:] = True
        self.lna_meas = np.log([r[3] for r in self.rows])
        self.pool = Pool(workers)
        self.dir = Path(tempfile.mkdtemp(prefix="cfa_"))
        self.n = 0

    def model(self, terms_list):
        tasks = []
        for terms in terms_list:
            self.n += 1
            path = str(write(terms, self.dir / f"t{self.n % 64}.dat")) + f"#{self.n}"
            tasks += [(path, T, x) for _, T, x, *_ in self.rows]
        m = np.array(self.pool.map(ln_a, tasks, chunksize=1))
        return m.reshape(len(terms_list), len(self.rows))

    def residuals(self, lna, terms):
        d = (lna - self.lna_meas)[self.mask]
        return np.concatenate([d / self.sig[self.mask], [a / PRIOR for a in terms.values()]])

    def cost(self, terms):
        r = self.residuals(self.model([terms])[0], terms)
        return 0.5 * r @ r

    def solve(self, terms, iters=10):
        names = list(terms)
        p = np.array([terms[k] for k in names], float)
        for it in range(iters):
            trials = [dict(zip(names, p))] + [dict(zip(names, p + H * np.eye(len(p))[i])) for i in range(len(p))]
            ms = self.model(trials)
            r0 = self.residuals(ms[0], trials[0])
            J = np.column_stack([(self.residuals(ms[i + 1], trials[i + 1]) - r0) / H for i in range(len(p))])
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
        r = self.residuals(lna, terms)
        d = lna - self.lna_meas
        print(f"terms {({k: round(v, 1) for k, v in terms.items()})}, rule 1 cost {0.5 * r @ r:.2f}")
        e = np.array([r[5] for r in self.rows])
        print(f"  Eissa, {e.sum()} points: RMS ln a {np.sqrt((d[e] ** 2).mean()):.3f}, mean {d[e].mean():+.3f}")
        print(f"  {'point':44s} {'T':>6s} {'xFe':>5s} {'xCa':>5s} {'xAl':>5s} {'a meas':>7s} {'printed':>7s} "
              f"{'a calc':>7s} {'ln a calc-meas':>14s}")
        for (lab, T, x, a, a_p, _), l, dd in zip(self.rows, lna, d):
            print(f"  {lab:44s} {T:6.0f} {x[1]:5.3f} {x[0]:5.3f} {x[3]:5.3f} {a:7.4f} {a_p:7.4f} "
                  f"{math.exp(l):7.4f} {dd:+14.2f}")
        path = str(write(terms, self.dir / "report.dat")) + f"#r{self.n}"
        x, h = split.measure([path], (1673.0, 1773.0), 20, self.pool, face=FACE)
        interior = (x[:, [0, 1, 3]] >= 0.05 - 1e-9).all(axis=1)
        for (_, Tk), hh in h.items():
            for name, m in (("interior", interior), ("edges", ~interior)):
                hm = np.where(m, hh, 0.0)
                i = int(np.argmax(hm))
                print(f"  face split {Tk:.0f} K, {name}: {int((hm > 1.0).sum())} points above the hull by more than 1 J, "
                      f"largest {hm[i]:.1f} J at Ca {x[i, 0]:.2f} Fe {x[i, 1]:.2f} Al {x[i, 3]:.2f}")


def condition(x, h):
    """Rule 2's condition: (met?, worst counted height, the exempt points) over the face lattice x."""
    ca, fe, al = x[:, 0], x[:, 1], x[:, 3]
    interior = (x[:, [0, 1, 3]] >= 0.05 - 1e-9).all(axis=1)
    worst, exempt = 0.0, []
    for (_, Tk), hh in h.items():
        on_edge = {(round(c, 2), round(a, 2)) for c, f_, a, v in zip(ca, fe, al, hh) if f_ < 1e-9 and v > 1.0}
        for i in np.flatnonzero(interior & (hh > 1.0)):
            c, a = round(ca[i], 2), round(al[i], 2)
            if abs(fe[i] - 0.05) < 1e-9 and ({(round(c + 0.05, 2), a), (c, round(a + 0.05, 2))} & on_edge):
                exempt.append((Tk, c, a, hh[i]))
            else:
                worst = max(worst, hh[i])
    return worst == 0.0, worst, exempt


def rule2(f, out=HERE / "rule2_grid.csv"):
    """RULE.md rule 2: Taniguchi fitted at SIG_T, the face condition enforced, a grid search."""
    tan = ~np.array([r[5] for r in f.rows])
    rows = [r for r, t in zip(f.rows, tan) if t]
    meas = f.lna_meas[tan]
    seen = {}
    log = out.open("w")
    log.write("# rule 2 grid, every term set evaluated: terms in J, cost, condition met, worst counted height J\n")
    log.write("cafe_al,caal_fe,feal_ca,cost,met,worst_J\n")

    def evaluate(sets):
        sets = [s for s in sets if tuple(sorted(s.items())) not in seen]
        for lo in range(0, len(sets), 48):
            batch = sets[lo:lo + 48]
            paths = []
            for j, t in enumerate(batch):
                f.n += 1
                paths.append(str(write(t, f.dir / f"g{j}.dat")) + f"#g{f.n}")
            tasks = [(p, T, x) for p in paths for _, T, x, *_ in rows]
            lna = np.array(f.pool.map(ln_a, tasks, chunksize=1)).reshape(len(batch), len(rows))
            x, h = split.measure(paths, (1673.0, 1773.0), 20, f.pool, face=FACE)
            for t, p, l in zip(batch, paths, lna):
                met, worst, _ = condition(x, {k: v for k, v in h.items() if k[0] == p})
                r = (l - meas) / SIG_T
                c = 0.5 * r @ r + 0.5 * sum((a / PRIOR) ** 2 for a in t.values())
                seen[tuple(sorted(t.items()))] = (c, met)
                log.write(",".join(f"{t.get(k, 0.0):.0f}" for k in TERMS) + f",{c:.3f},{int(met)},{worst:.1f}\n")
            log.flush()

    def best(names, values):
        import itertools
        sets = [dict(zip(names, v)) for v in itertools.product(values, repeat=len(names))]
        evaluate(sets)
        ok = [(seen[tuple(sorted(s.items()))][0], s) for s in sets if seen[tuple(sorted(s.items()))][1]]
        return min(ok, key=lambda o: o[0]) if ok else None

    grid = np.arange(-100e3, 100e3 + 1, 10e3)
    import itertools
    chosen, found = [], None
    for k in range(1, len(TERMS) + 1):
        tries = [b for names in itertools.combinations(TERMS, k) if (b := best(names, grid))]
        if tries:
            found = min(tries, key=lambda o: o[0])
            chosen = list(found[1])
            print(f"fewest terms meeting the condition: {k}, best {_kj(found[1])} cost {found[0]:.2f}", flush=True)
            break
    if found is None:
        print("no term set on the grid meets the condition")
        log.close()
        return None
    while len(chosen) < len(TERMS):
        tries = [b for extra in TERMS if extra not in chosen if (b := best(chosen + [extra], grid))]
        if not tries:
            print("no larger set meets the condition", flush=True)
            break
        nxt = min(tries, key=lambda o: o[0])
        print(f"  + {[k for k in nxt[1] if k not in chosen][0]}: best {_kj(nxt[1])} cost {nxt[0]:.2f} "
              f"(from {found[0]:.2f})", flush=True)
        if found[0] - nxt[0] <= 2.0:
            break
        found, chosen = nxt, list(nxt[1])
    centre = found[1]
    fine = [dict(zip(chosen, v)) for v in itertools.product(
        *[centre[k] + np.arange(-10e3, 10e3 + 1, 2e3) for k in chosen])]
    evaluate(fine)
    ok = [(seen[tuple(sorted(s.items()))][0], s) for s in fine if seen[tuple(sorted(s.items()))][1]]
    found = min(ok, key=lambda o: o[0])
    log.close()
    print(f"selected: {_kj(found[1])}, cost {found[0]:.2f}; no term: {_no_term_cost(f, tan, meas):.2f}", flush=True)
    return found[1]


def _kj(t):
    return {k: round(v / 1e3, 1) for k, v in t.items()}


def _no_term_cost(f, tan, meas):
    r = (f.model([{}])[0][tan] - meas) / SIG_T
    return 0.5 * r @ r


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
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 13)
    joint = "--joint" in sys.argv
    f = Fit(w, joint_sigma=0.6 if joint else None)
    at = next((a[5:] for a in sys.argv if a.startswith("--at=")), None)
    if joint:
        # diagnostic outside RULE.md (all three terms from zero, then the greedy path, on all 13 points)
        f.report(f.solve({k: 0.0 for k in TERMS}, iters=15)[0])
        f.report(select(f))
    elif "--score" in sys.argv:
        f.report({})
    elif at:
        f.report({k: float(v) for k, v in (s.split("=") for s in at.split(","))})
    elif "--select" in sys.argv:
        f.report(select(f))
    elif "--rule2" in sys.argv:
        t = rule2(f)
        if t:
            f.report(t)
            path = str(write(t, f.dir / "cond.dat")) + "#cond"
            x, h = split.measure([path], (1673.0, 1773.0), 20, f.pool, face=FACE)
            met, worst, exempt = condition(x, h)
            print(f"  condition met: {met}; exempt points (T, Ca, Al, J): {exempt}")
