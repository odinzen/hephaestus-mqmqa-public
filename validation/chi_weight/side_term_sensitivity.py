"""How much Eqs. 21 and 22 move the tabulated and resolving targets (post hoc, after unsealing).

    python validation/chi_weight/side_term_sensitivity.py [--workers 8]

If dropping a term moves a target far beyond its precision bar, the paper model's agreement with
FactSage at that target (RESULTS.md) also checks that term's form: Eq. 21's composition terms as
powers of quadruplet fractions, Eq. 22 as Y_F chi^3 shared by IV-38. Each target is solved with the
paper model at weight 0.5, from its printed-parameter result, with the term's coefficients set to
zero. Writes side_term_sensitivity.json.
"""
import argparse
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paper_energy as P  # noqa: E402
import predict as Pr  # noqa: E402

DROPS = {"Eq. 22": ("eq22_a", "eq22_b"), "Eq. 21 composition terms": ("eq21_naf", "eq21_naf3_T", "eq21_sio")}
TARGETS = ("L19", "L20", "L21", "L32", "L36", "L41", "L45")


def _patch(keys):
    original = P._excess

    def excess(n, T, p, weight, eq21, eq22):
        side = dict(p.side)
        for k in keys:
            side[k] = 0.0
        return original(n, T, dataclasses.replace(p, side=side), weight, eq21, eq22)
    P._excess = excess


def run(variant, workers):
    pred = json.loads((HERE / "predictions.json").read_text())["results"]
    jobs = [(t, Pr.start_from(pred[t]["paper"]["0.5"]["0"], t), 0, 0.5, "paper", False) for t in TARGETS]
    with ProcessPoolExecutor(workers, initializer=_patch, initargs=(DROPS[variant],)) as ex:
        return {tid: rec for tid, _, _, _, rec in ex.map(Pr.job, jobs, chunksize=1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=7)
    args = ap.parse_args()
    pred = json.loads((HERE / "predictions.json").read_text())["results"]
    published = {(r["id"], r["quantity"]): (r["published"], r["h"] + r["r"])
                 for r in json.loads((HERE / "comparison.json").read_text())["rows"]}
    out = []
    for variant in DROPS:
        for tid, rec in run(variant, args.workers).items():
            base = pred[tid]["paper"]["0.5"]["0"]
            for q in ("T_K", "x", "x_NaF", "x_Na2O", "x_SiO2"):
                if q in base:
                    pub, bar = published[(tid, q)]
                    row = {"dropped": variant, "id": tid, "quantity": q, "published": pub, "bar": bar,
                           "with_term": base[q], "without_term": rec.get(q), "error": rec.get("error")}
                    out.append(row)
                    print(row, flush=True)
    (HERE / "side_term_sensitivity.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
