"""CaO-MgO-Al2O3 rule-2 fits on one Sol node, then the held-out Rankin & Merwin score.

  python run_cma.py --variant=full       rule 2 as written (RULE.md); the model it selects ships
  python run_cma.py --variant=no-c12a7   check only: the same fit without the three Majumdar
                                         invariant points that carry Ca12Al14O33 (E1, E2, E3)
  python run_cma.py --check              one cost at the local baseline, to compare platforms

Writes summary.json, the fitted five-oxide file (air) and the score into OUT (the job's results
folder, from $RESULTS_DIR).
"""
import contextlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TREE = HERE / "tree"
sys.path.insert(0, str(TREE / "data" / "cao-mgo-al2o3" / "assessment"))

import fit      # noqa: E402
import score    # noqa: E402


def workers():
    return int(os.environ.get("SLURM_CPUS_ON_NODE") or os.cpu_count())


def main():
    variant = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--variant=")), "full")
    out = Path(os.environ.get("RESULTS_DIR", HERE / "local-results")) / ("check" if "--check" in sys.argv else variant)
    out.mkdir(parents=True, exist_ok=True)
    w = workers()
    if variant == "no-c12a7":
        base = fit.points
        fit.points = lambda: [p for p in base() if "C12A7" not in p[4]]
    elif variant != "full":
        sys.exit(f"unknown variant {variant}")
    t0 = time.time()
    f = fit.Fit(w)
    if "--check" in sys.argv:
        dh = -1220.0
        v = f.vector([dh], [])            # first call: searches start at the measured T
        first = list(f.hints)
        v2 = f.vector([dh], [])           # later calls start from the first call's answers
        batch = f.vectors([[dh], [dh + fit.H]], [])
        rec = {"check": "cost at dH -1220 J, no terms", "cost_first": 0.5 * float(v @ v),
               "cost_later": 0.5 * float(v2 @ v2), "pairs": len(v) - 1,
               "batch_equals_single": bool((batch[0] == v2).all()), "appear_K_first": first,
               "workers": w, "seconds": round(time.time() - t0, 1)}
        print(json.dumps(rec), flush=True)
        (out / "summary.json").write_text(json.dumps(rec, indent=1))
        return
    dh, terms, cost = fit.select(f)
    dat = out / f"CaO-FeO-MgO-Al2O3-SiO2_air_{variant}.dat"
    fit.write(dh, terms, str(dat), air=True)
    with open(out / "score.txt", "w", encoding="utf-8") as fh, contextlib.redirect_stdout(fh):
        m, hits, n_prim = score.main(dat, w)
    rec = {"variant": variant, "dH_C3MA2_J": dh, "terms_J": terms, "cost": cost,
           "points": len(f.pts), "heldout_primary_hits": int(hits), "heldout_primary_n": int(n_prim),
           "workers": w, "hours": round((time.time() - t0) / 3600, 2)}
    print(json.dumps(rec), flush=True)
    (out / "summary.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
