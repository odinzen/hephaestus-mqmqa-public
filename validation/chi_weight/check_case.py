"""Check the case file against the transcription, by routes that share nothing with build_case.py.

    python validation/chi_weight/check_case.py

1. Every Table 1 phase: the engine's G(T) of the file against H298 + int Cp dT - T (S298 + int
   Cp/T dT) integrated numerically (scipy quad) from the printed Cp strings, which are evaluated
   here by Python's own parser, at 40 temperatures from 298.15 to 3000 K.
2. Each pure liquid: gem's G at the liquid's own composition, everything else held out, against
   the same integral per mole of atoms (this checks the MQSTOI reading of each pair).
3. A planted error (S298 of NaF(s) moved by 0.01 J/K) must show.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import quad

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402
import build_case as B  # noqa: E402

COND = json.loads((HERE / "conditions.json").read_text())
DATA = COND["parameters"]["pure_phases"]["data"]
TS = np.linspace(298.15, 3000.0, 40)


def cp_function(text):
    expr = text.replace("^", "**")
    code = compile(expr, "<cp>", "eval")
    return lambda T: eval(code, {"T": T})


def g_reference(name, T, dS=0.0):
    d = DATA[name]
    segs = [(s["T_range_K"][0], s["T_range_K"][1], cp_function(s["Cp_J_per_mol_K"])) for s in d["cp"]]
    top = segs[-1][2](segs[-1][1])

    def cp(t):
        for lo, hi, f in segs:
            if lo <= t <= hi:
                return f(t)
        return top
    knots = sorted({298.15, T} | {x for lo, hi, _ in segs for x in (lo, hi) if 298.15 < x < T})
    H, S = d["dH298_J"], d["S298_J_K"] + dS
    for a, b in zip(knots[:-1], knots[1:]):
        H += quad(cp, a, b, epsabs=0, epsrel=1e-13, limit=200)[0]
        S += quad(lambda t: cp(t) / t, a, b, epsabs=0, epsrel=1e-13, limit=200)[0]
    return H - T * S


def atoms(base):
    return sum(B.FORMULA[base].values())


def main():
    db = mqmqa.Database.read(str(B.OUT))
    worst = 0.0
    for name, base in B.compounds():
        i = db.stoich.index(B.phase_name(name))
        for T in TS:
            d = db.stoich_gibbs(i, float(T)) - g_reference(name, T)
            worst = max(worst, abs(d))
    print(f"1. {len(B.compounds())} solids x {len(TS)} temperatures: worst |G_engine - G_integrated|"
          f" = {worst:.2e} J/mol")
    ok1 = worst < 1e-4

    worst2 = 0.0
    for (c, a), (name, _) in B.PAIRS.items():
        base = name.split("(")[0]
        amt = {e.upper(): float(n) for e, n in B.FORMULA[base].items()}
        for T in (1000.0, 1500.0, 2000.0, 2500.0):
            r = gem.equilibrium(db, T, amt, suspend=db.stoich)
            assert r.phases() == ["LIQUID"], r.phases()
            d = r.G - g_reference(name, T) / atoms(base)
            worst2 = max(worst2, abs(d))
    print(f"2. 4 pure liquids x 4 temperatures: worst |G_gem - G_integrated| = {worst2:.2e} J/mol of atoms")
    ok2 = worst2 < 1e-4

    i = db.stoich.index("NAF_S")
    planted = abs(db.stoich_gibbs(i, 1000.0) - g_reference("NaF(s)", 1000.0, dS=0.01))
    print(f"3. planted S298 + 0.01 J/K in NaF(s) shows as {planted:.3f} J/mol at 1000 K")
    ok3 = planted > 1.0
    return 0 if ok1 and ok2 and ok3 else 1


if __name__ == "__main__":
    sys.exit(main())
