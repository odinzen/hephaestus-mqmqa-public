"""Precompute equilibrium assemblages on a composition grid for the browser calculator.

The browser solves two- and three-oxide melts live; four or more go through the general
solver (src/gem.c), which takes minutes per point. This runs that solver on a grid ahead of
time, one point per worker, and writes a table web/index.html looks up.

    python scripts/precompute_melt.py run DB.dat LOG.jsonl     # resumable, one line per point
    python scripts/precompute_melt.py table DB.dat LOG.jsonl OUT.json

The grid: oxide mole fractions in steps of 0.05 over the slag region (SiO2 0.2-0.6,
CaO 0.1-0.6, MgO and Al2O3 at most 0.25, FeO at most 0.3), 1373.15 to 1973.15 K every 100 K.
"""
import hashlib
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

STEP = 0.05
TEMPS = [1373.15 + 100.0 * k for k in range(7)]
# oxide -> (cation element, cations per formula, oxygens per formula)
OXIDES = {"CaO": ("Ca", 1, 1), "FeO": ("Fe", 1, 1), "MgO": ("Mg", 1, 1),
          "Al2O3": ("Al", 2, 3), "SiO2": ("Si", 1, 2)}
LIMITS = {"SiO2": (0.2, 0.6), "CaO": (0.1, 0.6), "MgO": (0.0, 0.25),
          "Al2O3": (0.0, 0.25), "FeO": (0.0, 0.3)}


def oxides_of(path):
    from mqmqa import Database
    els = {e.upper() for e, _ in Database.read(str(path)).elements}
    return [o for o, (el, _, _) in OXIDES.items() if el.upper() in els]


def grid(oxides):
    n = round(1 / STEP)
    out = []

    def rec(i, left, acc):
        if i == len(oxides) - 1:
            acc = acc + [left]
            x = [k / n for k in acc]
            if all(LIMITS[o][0] - 1e-9 <= v <= LIMITS[o][1] + 1e-9 for o, v in zip(oxides, x)):
                out.append(tuple(acc))
            return
        for k in range(left + 1):
            rec(i + 1, left - k, acc + [k])
    rec(0, n, [])
    return out


def amounts(oxides, counts):
    n = round(1 / STEP)
    b = {}
    for o, k in zip(oxides, counts):
        el, nc, no = OXIDES[o]
        b[el] = b.get(el, 0.0) + nc * k / n
        b["O"] = b.get("O", 0.0) + no * k / n
    return {e: v for e, v in b.items() if v > 0}


_db = None


def _init(path):
    global _db
    from mqmqa import Database
    _db = Database.read(path)


def _solve(task):
    from mqmqa.gem import equilibrium
    oxides, counts, T = task
    t = time.time()
    try:
        r = equilibrium(_db, T, amounts(oxides, counts))
        sets = sorted(([s.phase, round(s.amount, 5)] for s in r.sets), key=lambda s: -s[1])
        rec = {"x": list(counts), "T": T, "sets": sets, "exact": r.exact,
               "residual": r.residual}
    except Exception as e:      # recorded, the table marks the point as failed
        rec = {"x": list(counts), "T": T, "error": str(e)}
    rec["s"] = round(time.time() - t, 1)
    return rec


def run(path, log, workers):
    oxides = oxides_of(path)
    done = set()
    if Path(log).exists():
        for line in open(log, encoding="utf-8"):
            r = json.loads(line)
            done.add((tuple(r["x"]), r["T"]))
    tasks = [(oxides, c, T) for c in grid(oxides) for T in TEMPS if (c, T) not in done]
    print(f"{path}: {len(oxides)} oxides, {len(tasks)} points to go, {len(done)} done", flush=True)
    t0 = time.time()
    with Pool(workers, initializer=_init, initargs=(str(path),)) as pool, \
            open(log, "a", encoding="utf-8") as f:
        for i, rec in enumerate(pool.imap_unordered(_solve, tasks, chunksize=1), 1):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            if i % 50 == 0 or i == len(tasks):
                el = time.time() - t0
                print(f"  {i}/{len(tasks)}  {el / 3600:.2f} h, about "
                      f"{el / i * (len(tasks) - i) / 3600:.1f} h left", flush=True)


def table(path, log, out):
    oxides = oxides_of(path)
    pts = {}
    for line in open(log, encoding="utf-8"):
        r = json.loads(line)
        pts[(tuple(r["x"]), r["T"])] = r
    want = [(c, T) for c in grid(oxides) for T in TEMPS]
    missing = [k for k in want if k not in pts]
    if missing:
        sys.exit(f"{len(missing)} grid points not computed yet")
    rows = []
    for c, T in want:
        r = pts[(c, T)]
        rows.append([list(c), T, r.get("sets"), r.get("exact", False), r.get("error")])
    text = Path(path).read_bytes().replace(b"\r\n", b"\n")
    doc = {"database": Path(path).name, "sha256": hashlib.sha256(text).hexdigest(), "oxides": oxides, "step": STEP, "temperatures": TEMPS,
           "limits": {o: LIMITS[o] for o in oxides},
           "amounts": "moles of atoms per mole of atoms of the system",
           "solver": "general equilibrium (src/gem.c) via python/mqmqa/gem.py, default settings",
           "points": rows}
    Path(out).write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out}: {len(rows)} points")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        run(sys.argv[2], sys.argv[3], int(os.environ.get("PRECOMPUTE_WORKERS", "13")))
    elif cmd == "table":
        table(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
