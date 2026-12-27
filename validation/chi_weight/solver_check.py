"""Solver check: gem against a direct minimization of the same energy, at the 0.5 weight.

    python validation/chi_weight/solver_check.py [--weight published|pycalphad]

For every point in POINTS, gem.equilibrium on the case file (phases other than the MQMQA
liquid and the compounds held out) is checked two ways, both independent of gem:

- direct_min.minimize_total minimizes the summed Gibbs energy of liquid copies (as many as the
  phase rule allows) and the compounds by SLSQP from 40 random starts, its best point moved
  exactly onto the element balance. gem passes when it is not above that minimum by more than
  G_TOL. (A direct minimum above gem's says only that SLSQP stopped short; it is reported.)
- direct_min.plane_check minimizes G - mu.a over every liquid composition and every compound
  for gem's potentials mu. gem passes when nothing lies below its plane by more than DF_TOL,
  which is the condition for a global minimum.

The plane height mu.a of every quadruplet is also compared between the two sides, for
information only: the direct side's potentials come from central differences.
Writes solver_check.json beside this file.

This tests gem, not the weight: both sides use the same energy.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
sys.path.insert(0, str(HERE))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402
import direct_min as D  # noqa: E402

LIQUID = "LIQUID"


def _amt(**kw):
    return {k.upper(): v for k, v in kw.items()}


# (label, T in K, element amounts in mol): the two edges, and the reciprocal interior on both
# sides of the liquidus, near the section eutectics and in the middle of the square. The energy
# is the engine's as shipped (its mixed-anion standard energies are not Part IV's,
# check_energy.py), which is what gem minimizes; the check is of the minimizer.
POINTS = [
    ("edge-ox-1", 1250.0, _amt(na=1.1, si=0.45, o=1.45)),          # Na2O-SiO2, x SiO2 0.45
    ("edge-ox-2", 1500.0, _amt(na=0.8, si=0.6, o=1.6)),
    ("edge-f-1", 1100.0, _amt(na=0.8, si=0.2, f=1.6)),             # NaF-SiF4, x SiF4 0.2
    ("naf-ns-1", 1000.0, _amt(na=1.45, si=0.45, o=1.35, f=0.55)),  # 0.55 NaF + 0.45 Na2SiO3
    ("naf-ns-2", 1400.0, _amt(na=1.45, si=0.45, o=1.35, f=0.55)),
    ("naf-sio2-1", 1300.0, _amt(na=0.5, si=0.5, o=1.0, f=0.5)),    # 0.5 NaF + 0.5 SiO2
    ("ternary-1", 1100.0, _amt(na=0.9, si=0.4, o=1.1, f=0.3)),     # NaF 0.3, Na2O 0.3, SiO2 0.4
    ("centre-1", 1600.0, _amt(na=0.5, si=0.125, o=0.25, f=0.5)),   # middle of the square
]

G_TOL = 1e-6     # J per mole of atoms of the system
DF_TOL = 1e-6    # J per mole of atoms


def run(db, T, amounts):
    names = list(db.phase_names)
    hold = [n for n in names if n != LIQUID]
    compounds = [c for i, c in enumerate(db.stoich) if not db.stoich_dummy(i)]
    r = gem.equilibrium(db, T, amounts, suspend=hold)
    d = D.minimize_total(db, T, amounts, LIQUID, compounds)
    n = D.atoms(amounts)
    dG = (r.G - d.G / n)
    dmu = max(abs(sum(a[e] * r.mu.get(e, 0.0) for e in a) - h) for a, h in d.heights)
    plane = D.plane_check(db, T, amounts, LIQUID, compounds, r.mu)
    below = min(v for v in (plane["liquid_lowest"], plane["compound_lowest"]) if v is not None)
    return {
        "gem": {"G_per_atom": r.G, "sets": [(s.phase, s.amount) for s in r.sets],
                "exact": r.exact, "residual": r.residual},
        "direct": {"G_per_atom": d.G / n, "liquids": d.liquids, "compounds": d.compounds,
                   "starts": d.starts, "spread_J": d.spread},
        "dG_per_atom": dG, "dmu_height_info": dmu, "plane": plane, "lowest_below_plane": below,
        "pass": dG <= G_TOL and below >= -DF_TOL,
    }


def _point(job):
    weight, label, T, amounts = job
    mqmqa.set_chi_convention(weight)
    import build_case as B
    return label, run(B.load(), T, amounts) | {"T": T, "amounts": amounts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weight", default="published", choices=mqmqa._abi.CHI_CONVENTIONS)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    out = {}
    with ProcessPoolExecutor(args.workers) as ex:
        done = list(ex.map(_point, [(args.weight,) + p for p in POINTS]))
    for label, o in done:
        out[label] = o
        T = o["T"]
        print(f"{label:8s} {T:8.2f} K  gem-direct {o['dG_per_atom']:+.2e}  below plane "
              f"{o['lowest_below_plane']:+.2e} J/mol-atoms  {'pass' if o['pass'] else 'FAIL'}  "
              f"gem {[p for p, _ in o['gem']['sets']]} direct "
              f"{len(o['direct']['liquids'])} liquid(s) + {sorted(o['direct']['compounds'])}")
    tag = "" if args.weight == "published" else "_" + args.weight
    (HERE / f"solver_check{tag}.json").write_text(json.dumps(out, indent=1, default=float))
    bad = [k for k, o in out.items() if not o["pass"]]
    print(f"{len(out) - len(bad)} of {len(out)} pass" + (f"; failing: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
