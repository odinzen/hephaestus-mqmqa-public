"""Why the engine's mixed-anion quadruplets differ from MQM Part IV (ENGINE_FINDING.md).

    python validation/chi_weight/standard_energy_form.py

The engine's reference energy (mqmqa_reference_energy, Ztab in equil.c) gives a quadruplet A2/XY
the pure-quadruplet energies weighted by the cation's coordination numbers,
    g(A2/XY) = 1/2 (Z^A_A2X2 / Z^A_A2XY g(A2/X2) + Z^A_A2Y2 / Z^A_A2XY g(A2/Y2)),
where Part IV Eq. 35 weights them by the anions',
    g(A2/XY) = 1/2 (Z^X_A2X2 / Z^X_A2XY g(A2/X2) + Z^Y_A2Y2 / Z^Y_A2XY g(A2/Y2)).
For cation-mixed quadruplets (Eq. 33) both use the cations' numbers, so they agree there.
This prints the difference of the two forms, which must equal the d_k that check_energy.py
measures on the engine itself, and the composition each form's mixture of pure quadruplets
carries, against the quadruplet's own composition.
"""
import numpy as np

import paper_energy as P

NA, SI, F, O = (P._IONS.index(s) for s in ("Na", "Si", "F", "O"))
CASES = ((NA, P._NA2F2, P._NA2O2, P._NA2FO), (SI, P._SI2F2, P._SI2O2, P._SI2FO))
MEASURED = {900.0: -3.204e4, 1300.0: -3.304e4, 1800.0: -3.459e4}   # check_energy.py, Na2/FO


def coefficients(Z, cat, a2f2, a2o2, a2fo, form):
    if form == "cation":
        return 0.5 * Z[a2f2, cat] / Z[a2fo, cat], 0.5 * Z[a2o2, cat] / Z[a2fo, cat]
    return 0.5 * Z[a2f2, F] / Z[a2fo, F], 0.5 * Z[a2o2, O] / Z[a2fo, O]


def main():
    p = P._DEFAULT
    Z = p.Z
    zero = dict.fromkeys(("NaSi/F2", "NaSi/O2", "Na2/FO", "Si2/FO", "NaSi/FO"), 0.0)
    ok = True
    for T, want in MEASURED.items():
        g = P._standard_g(T, p, zero, "printed")
        for cat, a2f2, a2o2, a2fo in CASES:
            cc = coefficients(Z, cat, a2f2, a2o2, a2fo, "cation")
            ca = coefficients(Z, cat, a2f2, a2o2, a2fo, "anion")
            d = (cc[0] - ca[0]) * g[a2f2] + (cc[1] - ca[1]) * g[a2o2]
            print(f"{T:.0f} K {P._label(P.QUADS[a2fo])}: cation form minus Part IV {d:+.1f} J")
            if cat == NA:
                ok &= abs(d - want) < 5.0          # check_energy prints four figures
            else:
                ok &= abs(d) < 1e-9
    print("composition carried by one mole of Na2/FO (Na, F, O):")
    own = np.array([2 / Z[P._NA2FO, NA], 1 / Z[P._NA2FO, F], 1 / Z[P._NA2FO, O]])
    print(f"   the quadruplet itself   {np.round(own, 4)}")
    for form in ("anion", "cation"):
        a, b = coefficients(Z, NA, P._NA2F2, P._NA2O2, P._NA2FO, form)
        mix = a * np.array([2 / Z[P._NA2F2, NA], 2 / Z[P._NA2F2, F], 0]) + \
            b * np.array([2 / Z[P._NA2O2, NA], 0, 2 / Z[P._NA2O2, O]])
        print(f"   {'Part IV Eq. 35' if form == 'anion' else 'engine (cation)':22s}  {np.round(mix, 4)}")
        if form == "anion":
            ok &= np.allclose(mix, own)
    print("passed" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
