"""Feasibility probe, part 2: at the section points where the two weights differ most, how far
do the unprinted readings move the liquidus (pure solids)? Compared with the weight gap.

    python validation/chi_weight/alders2025/probe_variants.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alders_energy as E  # noqa: E402
import probe as P  # noqa: E402

POINTS = [("NaCl-MgI2", 0.40), ("NaCl-MgI2", 0.60), ("NaCl-MgI2", 0.65), ("NaI-MgCl2", 0.25), ("NaI-MgCl2", 0.40)]
VARIANTS = {"primary": {}, "Eq37 half": {"reciprocal_dg0": "half"}, "Eqs15-16 first": {"recip": "first"},
            "anion chi second": {"anion_chi": "second"}}


def job(a):
    sec, x, var, w = a
    f1, f2 = ({"Na": 1, "Cl": 1}, {"Mg": 1, "I": 2}) if sec == "NaCl-MgI2" else ({"Na": 1, "I": 1}, {"Mg": 1, "Cl": 2})
    try:
        T, s = P.liquidus(P.section(f1, f2, x), E.Params(), E.Reading(weight=w, **VARIANTS[var]))
        return a, f"{T:8.2f} {s}"
    except Exception as e:
        return a, f"error {e}"


if __name__ == "__main__":
    jobs = [(s, x, v, w) for s, x in POINTS for v in VARIANTS for w in (0.5, 1.0)]
    with ProcessPoolExecutor(8) as ex:
        for (s, x, v, w), r in ex.map(job, jobs):
            print(f"{s} {x:.2f} {v:18s} w={w}: {r}", flush=True)
