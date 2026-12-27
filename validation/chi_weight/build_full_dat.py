"""Lambotte and Chartrand's liquid with Eqs. 21 and 22 as a ChemSage file (post hoc, after unsealing).

    python validation/chi_weight/build_full_dat.py          # writes data/lambotte2011_full.dat
    python validation/chi_weight/build_full_dat.py --check  # and checks its energy against paper_energy

The case file (lambotte2011.utdb) leaves out Eqs. 21 and 22, which uTDB cannot hold. This writes the
case as .dat and adds them as the engine reads them (src/cs_dat.c): Eq. 21 as R terms on Na,Si/F,O
(the constant, and powers of the Na2/F2 and Si2/O2 quadruplet fractions, MQM Part IV eq 49), Eq. 22
as a G term on NaSi/O2 with exponents 0,3 and F as its additional anion (Part IV eq 46, last term).
The two integers before each term's coefficients name its cation and anion, anions numbered after the
cations. The encoding of the R terms follows a published FactSage-format file (the Na-K-Cl-I liquid
of doi 10.1080/00295639.2026.2653362); that of an additional anion is the same convention, which the
engine reads only in files Hephaestus wrote (RECIPROCAL_TERMS.md).
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "python"), str(HERE)]
import build_case as B  # noqa: E402
import paper_energy as P  # noqa: E402

OUT = HERE / "data" / "lambotte2011_full.dat"
NA, SI, F, O = 1, 2, 3, 4                   # the liquid's ions as the .dat numbers them
C = P.SIDE_COEF


def term(lead, code, ions, exps, tail, a, b=0.0):
    return [f"   {lead}", f" {code}   " + "   ".join(map(str, ions + exps)),
            "   0   0   0   0   0   0", "   0   0   0   0   0   0",
            f"   {tail[0]}   {tail[1]}   {a!r}   {b!r}   0   0", "   0   0"]


EXTRA = (term(3, "G", [NA, SI, O, O], [0, 3, 1, 0], (0, F), C["eq22_a"], C["eq22_b"])       # Eq. 22
         + term(4, "R", [NA, SI, F, O], [0, 0, 0, 0], (0, 0), C["eq21_a"], C["eq21_b"])     # Eq. 21
         + term(4, "R", [NA, SI, F, O], [1, 0, 0, 0], (NA, F), C["eq21_naf"])
         + term(4, "R", [NA, SI, F, O], [3, 0, 0, 0], (NA, F), 0.0, C["eq21_naf3_T"])
         + term(4, "R", [NA, SI, F, O], [1, 0, 0, 0], (SI, O), C["eq21_sio"]))


def build():
    db = B.load()
    p = db.phase_index("LIQUID")
    assert [c["name"] for c in db.cations(p)] == ["NA+1", "SI+4"]
    assert [a["name"] for a in db.anions(p)] == ["F-1", "O-2"]
    OUT.parent.mkdir(exist_ok=True)
    db.write_dat(str(OUT))
    lines = OUT.read_text().splitlines()
    heads = [i for i, l in enumerate(lines) if re.match(r"\s*[QGRB]\s+\d+\s+\d+\s+\d+\s+\d+\s+-?\d+", l)]
    end = heads[-1] + 5                         # the liquid's excess list ends with "0" here
    assert lines[end].strip() == "0", lines[end]
    OUT.write_text("\n".join(lines[:end] + EXTRA + lines[end:]) + "\n")
    return OUT


def check():
    """The file's liquid against paper_energy with Eqs. 21 and 22, at both weights."""
    import mqmqa
    import liquid as Lq
    db = mqmqa.Database.read(str(OUT))
    rng = np.random.default_rng(21)
    worst = 0.0
    for w in (0.5, 1.0):
        for T in (900.0, 1300.0, 1800.0):
            L = Lq.Liquid(T, w, "engine", db)
            for _ in range(40):
                n = rng.dirichlet(np.full(9, 0.7)) * rng.uniform(0.5, 3.0)
                ne = L.to_engine @ n
                s = ne.sum()
                with Lq._engine_weight(w):
                    mine = s * Lq.eq.gibbs_per_quad(L.inp, ne / s)
                theirs = P.gibbs(n, T, weight=w)
                worst = max(worst, abs(mine / theirs - 1))
    print(f"engine reading {OUT.name} against paper_energy (Eqs. 21, 22 on), 240 mixtures: "
          f"worst relative difference {worst:.1e}")
    return worst < 1e-12


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    print("wrote", build().relative_to(HERE.parents[1]))
    if args.check:
        sys.exit(0 if check() else 1)
