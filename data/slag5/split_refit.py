"""Refit of the terms that split the five-oxide liquid, by SPLIT_RULE.md.

Stage 1 searches the MgO-Al2O3-SiO2 terms. Each candidate (a value for each of the face's three
terms) gets the face cost of data/mgo-al2o3-sio2/assessment/RULE.md (invariants X, N, W, sapphirine's
entropy re-derived), and candidates are then checked for condition S in order of cost.

Every cost and every condition check is appended to LOG (one JSON object per line), so a run can be
stopped and resumed and the log is the record of the search.

Run:  python split_refit.py stage1 LOGDIR [--workers=N]
      python split_refit.py check FILE.dat [--fe-free] [--workers=N]    condition S on one file
"""
import importlib.util
import itertools
from collections import Counter
import json
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
sys.path.insert(0, str(HERE))

import split  # noqa: E402
import split_full  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, HERE.parent / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MAS = _load("mas_assess", "mgo-al2o3-sio2/assessment/assess.py")
MAS_TERMS = tuple(MAS.TERMS)             # mgsi_al, alsi_mg, mgal_si
TEMPS = (1673.0, 1873.0)
NOISE = 0.5                              # K either side; a split must hold at all three
N = 20


# ---- stage 1 face cost ---------------------------------------------------------------------------

def mas_new(vals):
    """Every MgO-Al2O3-SiO2 term at the given values (0 removes the stored one)."""
    new = {}
    for t, a in zip(MAS_TERMS, vals):
        pair, add = MAS.TERMS[t]
        new.setdefault(pair, []).append((float(a), 0.0, add))
    return new


def mas_write(ds, path, vals):
    import build_dat as B
    st, _ = B.solids.COMPOUNDS["SAPPHIRINE"]
    B.solids.COMPOUNDS["SAPPHIRINE"] = (st, B.solids._mas.sapphirine(ds))
    return B.build(out=path, new=mas_new(vals))


def _read_once(path):
    import mqmqa
    db = mqmqa.Database.read(str(path))
    Path(path).unlink()         # a scratch file of this process, written a moment ago
    return db


def mas_cost(vals):
    """(cost, sapphirine entropy, invariant misses in K) for one candidate, serially."""
    tmp = Path(tempfile.gettempdir()) / f"_split_refit_{'_'.join(str(int(v)) for v in vals)}"
    db = _read_once(mas_write(0.0, tmp.with_suffix(".ds0.dat"), vals))
    each = []
    for tag in ("X", "W"):
        r = MAS.invariants()[tag]
        x = MAS.cations(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"]))
        T = float(r["T_C"]) + MAS.K
        mu = MAS.liquid_mu(db, x, T)
        g, st = MAS.gibbs_compound("SAPPHIRINE", T)
        each.append((g - sum(n * mu.get(e, 0.0) for e, n in st.items())) / T)
    ds = float(np.mean(each))
    MAS._db = _read_once(mas_write(ds, tmp.with_suffix(".dat"), vals))
    misses = []
    for r in MAS.invariants().values():
        x = MAS.cations(float(r["MgO_wt"]), float(r["Al2O3_wt"]), float(r["SiO2_wt"]))
        Tl, _ = MAS.liquidus(x)
        misses.append(Tl - (float(r["T_C"]) + MAS.K))
    cost = 0.5 * sum((d / MAS.SIG_INV) ** 2 for d in misses) + 0.5 * sum((a / MAS.PRIOR) ** 2 for a in vals)
    return cost, ds, misses


def _mas_cost_task(vals):
    try:
        c, ds, m = mas_cost(vals)
        return {"kind": "cost", "vals": list(vals), "cost": c, "ds": ds, "misses_K": [round(v, 1) for v in m]}
    except Exception as e:      # a failed candidate is logged, never dropped silently
        return {"kind": "cost", "vals": list(vals), "cost": None, "error": f"{type(e).__name__}: {e}"}


# ---- condition S ---------------------------------------------------------------------------------

def _is_split(res):
    i, liqs, sol, err = res
    return err is not None or len(liqs) >= 2


def edge_neighbours(x, n=N):
    """The binary-edge lattice points one step from x (two cations above 1/n, a third at 1/n)."""
    big = [k for k, v in enumerate(x) if v > 1.5 / n]
    small = [k for k, v in enumerate(x) if 0 < v <= 1.5 / n]
    if len(big) != 2 or len(small) != 1:
        return []
    out = []
    for k in big:
        y = np.array(x, float)
        y[k] += y[small[0]]
        y[small[0]] = 0.0
        out.append(tuple(np.round(y * n).astype(int)))
    return out


def condition_s(path, pool, fe_free=False, temps=TEMPS, prior=None):
    """{T: dict(split=[points], edge=[points reported, not counted], solved=n)} for one file.

    With `prior` ({T: Counter of lattice keys}), those points are solved first, without the hull screen
    (the screen only picks points; condition S is the solver holding two liquids). If any of them is
    split at T and T +/- NOISE the check stops there ("quick"), failing the file exactly as the full
    check would. Edge points are not exempted here, so `prior` must hold only points that were
    counted, never ones reported as next to a split edge (the ternary terms vanish on the edges, so
    which points are edge-exempt does not change between candidates).
    """
    if prior:
        # most often split first, a pool's width at a time, stopping at the first confirmed split
        batch = getattr(pool, "_processes", 8)
        for T in temps:
            pts = [k for k, _ in sorted(prior.get(T, {}).items(), key=lambda kv: -kv[1])]
            for lo in range(0, len(pts), batch):
                keep = set(range(lo, min(lo + batch, len(pts))))
                for dT in (0.0, -NOISE, NOISE):
                    if not keep:
                        break
                    again = pool.map(split_full._solve, [(i, T + dT, np.array(pts[i], float) / N)
                                                         for i in sorted(keep)], chunksize=1)
                    keep = {r[0] for r in again if _is_split(r)}
                if keep:
                    hit = [{c: round(v / N, 2) for c, v in zip(split.CATIONS, pts[i])} for i in sorted(keep)]
                    return {t: {"split": hit if t == T else [], "edge": [], "above": None, "quick": True}
                            for t in temps}
    face = ("CA", "MG", "AL", "SI") if fe_free else None
    x, h = split.measure([str(path)], temps, N, pool, face)
    basic = x[:, split.CATIONS.index("SI")] <= 0.5
    return _split_at(x, h, path, pool, temps, basic, None)


def _split_at(x, h, path, pool, temps, basic, only):
    out = {}
    for T in temps:
        hh = h[(str(path), T)]
        above = np.flatnonzero(basic & (hh > 1.0))
        if only is not None:
            above = np.intersect1d(above, np.array(only[T], int))
        first = pool.map(split_full._solve, [(int(i), T, x[i]) for i in above], chunksize=1)
        cand = [r[0] for r in first if _is_split(r)]
        keep = set(cand)
        for dT in (-NOISE, NOISE):
            if not keep:
                break
            again = pool.map(split_full._solve, [(i, T + dT, x[i]) for i in sorted(keep)], chunksize=1)
            keep = {r[0] for r in again if _is_split(r)}
        # an edge splitting by more than 1 J at T: points one step from it are reported only
        split_edge = {tuple(np.round(x[i] * N).astype(int)) for i in np.flatnonzero(hh > 1.0)
                      if np.count_nonzero(x[i]) == 2}
        counted, edge = [], []
        for i in sorted(keep):
            pt = {c: round(float(v), 2) for c, v in zip(split.CATIONS, x[i])}
            near = any(e in split_edge for e in edge_neighbours(x[i]))
            (edge if near else counted).append(pt)
        out[T] = {"split": counted, "edge": edge, "above": len(above)}
    return out


def _pool(path, workers):
    return Pool(workers, initializer=split_full._init, initargs=(str(path),))


def check_file(path, workers, fe_free=False, prior=None):
    with _pool(path, workers) as pool:
        return condition_s(path, pool, fe_free, prior=prior)


def _key(pt):
    return tuple(int(round(pt[c] * N)) for c in split.CATIONS)


# ---- stage 1 search ------------------------------------------------------------------------------

GRID = np.arange(-150000.0, 150001.0, 10000.0)
INVARIANT_RMS_MAX = 30.0


def read_log(log):
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text().splitlines() if line.strip()]


def append(log, rec):
    with open(log, "a") as f:
        f.write(json.dumps(rec) + "\n")


def candidates(active, grid=GRID):
    """Every candidate with exactly the `active` terms nonzero (indices into MAS_TERMS)."""
    nz = [g for g in grid if g != 0.0]
    for combo in itertools.product(nz, repeat=len(active)):
        v = [0.0] * len(MAS_TERMS)
        for k, a in zip(active, combo):
            v[k] = a
        yield tuple(v)


def costs_for(cands, log, workers):
    done = {tuple(r["vals"]): r for r in read_log(log) if r["kind"] == "cost"}
    todo = [c for c in cands if c not in done]
    if todo:
        print(f"  costing {len(todo)} candidates ({len(done)} in the log)", flush=True)
        with Pool(workers) as pool:
            for n, rec in enumerate(pool.imap_unordered(_mas_cost_task, todo), 1):
                append(log, rec)
                done[tuple(rec["vals"])] = rec
                if n % 50 == 0:
                    print(f"    {n}/{len(todo)}", flush=True)
    return {c: done[c] for c in cands}


def _rms(rec):
    return float(np.sqrt(np.mean(np.square(rec["misses_K"]))))


def first_passing(cands, log, workers, logdir, fe_free=True):
    """The lowest-cost candidate meeting condition S (checked in cost order), or None."""
    cost = costs_for(cands, log, workers)
    checked = {tuple(r["vals"]): r for r in read_log(log) if r["kind"] == "S" and r["fe_free"] == fe_free}
    # SPLIT_RULE.md amendment of 2026-12-19: a candidate missing the invariants by more than
    # INVARIANT_RMS_MAX is not checked and cannot be selected
    order = sorted((c for c in cands if cost[c]["cost"] is not None and _rms(cost[c]) <= INVARIANT_RMS_MAX),
                   key=lambda c: cost[c]["cost"])
    failed = [c for c in cands if cost[c]["cost"] is None]
    if failed:
        print(f"  {len(failed)} candidates failed to cost (in the log)", flush=True)
    for c in order:
        if c not in checked:
            rec = cost[c]
            path = mas_write(rec["ds"], logdir / "candidate.dat", c)
            prior = {T: Counter(_key(p) for r in checked.values() for p in r["split"].get(str(T), []))
                     for T in TEMPS}
            res = check_file(path, workers, fe_free, prior)
            ok = all(not r["split"] for r in res.values())
            checked[c] = {"kind": "S", "fe_free": fe_free, "vals": list(c), "cost": rec["cost"], "pass": ok,
                          "quick": any(r.get("quick") for r in res.values()),
                          "split": {str(T): r["split"] for T, r in res.items()},
                          "edge": {str(T): r["edge"] for T, r in res.items()}}
            append(log, checked[c])
            print(f"  S {'pass' if ok else 'fail'} at {c}, cost {rec['cost']:.2f}, split "
                  f"{[len(r['split']) for r in res.values()]}", flush=True)
        if checked[c]["pass"]:
            return c, cost[c]["cost"]
    return None


def stage1(logdir, workers):
    logdir.mkdir(parents=True, exist_ok=True)
    log = logdir / "stage1.jsonl"
    best = None
    for k in range(0, len(MAS_TERMS) + 1):          # fewest terms first
        cands = [c for act in itertools.combinations(range(len(MAS_TERMS)), k) for c in candidates(act)]
        best = first_passing(cands, log, workers, logdir)
        if best:
            break
    if best is None:
        print("no candidate meets condition S")
        return None
    print(f"fewest terms meeting S: {best[0]}, cost {best[1]:.2f}", flush=True)
    rms = _rms({tuple(r["vals"]): r for r in read_log(log) if r["kind"] == "cost"}[tuple(best[0])])
    if rms > INVARIANT_RMS_MAX:
        # the rule would go on with a candidate that cannot plausibly meet the 30 K pass mark; that
        # call is Michael's, so stop here with the evidence in the log
        print(f"HALT: it misses the invariants by {rms:.0f} K RMS (over {INVARIANT_RMS_MAX:.0f} K); "
              f"stopping for a decision", flush=True)
        return None
    while True:                                     # one more term at a time
        act = [k for k, v in enumerate(best[0]) if v != 0.0]
        free = [k for k in range(len(MAS_TERMS)) if k not in act]
        if not free:
            break
        more = first_passing([c for k in free for c in candidates(sorted(act + [k]))], log, workers, logdir)
        if not more or best[1] - more[1] <= 2.0:
            break
        best = more
        print(f"one more term kept: {best[0]}, cost {best[1]:.2f}", flush=True)
    act = [k for k, v in enumerate(best[0]) if v != 0.0]
    steps = np.arange(-10000.0, 10001.0, 2000.0)
    refine = []
    for d in itertools.product(steps, repeat=len(act)):
        v = list(best[0])
        for k, s in zip(act, d):
            v[k] += s
        if all(v[k] != 0.0 for k in act):
            refine.append(tuple(v))
    best = first_passing(refine, log, workers, logdir) or best
    print(f"refined: {best[0]}, cost {best[1]:.2f}; now condition S on the whole lattice", flush=True)
    rec = {tuple(r["vals"]): r for r in read_log(log) if r["kind"] == "cost"}[tuple(best[0])]
    path = mas_write(rec["ds"], logdir / "stage1_selected.dat", best[0])
    res = check_file(path, workers, fe_free=False)
    append(log, {"kind": "S", "fe_free": False, "vals": list(best[0]), "cost": best[1],
                 "pass": all(not r["split"] for r in res.values()),
                 "split": {str(T): r["split"] for T, r in res.items()},
                 "edge": {str(T): r["edge"] for T, r in res.items()}})
    for T, r in res.items():
        print(f"  whole lattice {T:.0f} K: {len(r['split'])} split, {len(r['edge'])} next to a split edge")
    return best


def main():
    a = sys.argv[1:]
    w = next((int(s.split("=")[1]) for s in a if s.startswith("--workers=")), 16)
    pos = [s for s in a if not s.startswith("--")]
    if pos[0] == "stage1":
        stage1(Path(pos[1]), w)
    elif pos[0] == "check":
        res = check_file(Path(pos[1]), w, "--fe-free" in a)
        for T, r in res.items():
            print(f"{T:.0f} K: {r['above']} basic points above the hull, {len(r['split'])} split, "
                  f"{len(r['edge'])} next to a split edge")
            for p in r["split"][:10]:
                print("   ", p)


if __name__ == "__main__":
    main()
