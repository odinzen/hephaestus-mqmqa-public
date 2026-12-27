"""The interior targets on the engine after the reference-energy fix (ENGINE_FINDING.md), post hoc.

    python validation/chi_weight/engine_after_fix.py [--workers 8] [--file]

Runs predict.py's "engine" backend (the engine's own liquid energy with Eqs. 21 and 22 added,
since the engine has no slot for them) at both weights, starting each target from the paper
model's printed-parameter result in predictions.json, and writes engine_after_fix.json beside
the paper model's values and the published ones. With --file the engine reads Eqs. 21 and 22 from
data/lambotte2011_full.dat itself (backend "file") and the output is engine_from_file.json.
predictions.json and comparison.json are not touched; the first result stays the record.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import predict as Pr  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--file", action="store_true")
    args = ap.parse_args()
    backend = "file" if args.file else "engine"
    pred = json.loads((HERE / "predictions.json").read_text())["results"]
    published = {(r["id"], r["quantity"]): r["published"]
                 for r in json.loads((HERE / "comparison.json").read_text())["rows"]}
    jobs = []
    for tid, rec in pred.items():
        if Pr.TARGETS[tid][0] in Pr.EDGE_KINDS:
            continue
        for w in (0.5, 1.0):
            base = rec["paper"][str(w)]["0"]
            if "error" not in base:
                jobs.append((tid, Pr.start_from(base, tid), 0, w, backend, False))
    out = {"engine_commit": Pr.git("rev-parse", "--short", "HEAD"),
           "files_dirty": bool(Pr.git("status", "--porcelain", "--", "src", "python")), "rows": []}
    with ProcessPoolExecutor(args.workers) as ex:
        for tid, _, w, _, rec in ex.map(Pr.job, jobs, chunksize=1):
            paper = pred[tid]["paper"][str(w)]["0"]
            for q in ("T_K", "x", "x_NaF", "x_Na2O", "x_SiO2"):
                if q in paper:
                    row = {"id": tid, "weight": w, "quantity": q, "paper_model": paper[q],
                           "engine": rec.get(q), "published": published.get((tid, q)),
                           "error": rec.get("error")}
                    out["rows"].append(row)
                    print(row, flush=True)
    out["rows"].sort(key=lambda r: (r["id"], r["weight"], r["quantity"]))
    name = "engine_from_file.json" if args.file else "engine_after_fix.json"
    (HERE / name).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
