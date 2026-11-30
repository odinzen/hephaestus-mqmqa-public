"""Build the open FeO-SiO2 liquid-slag MQMQA database (ChemSage SUBQ .dat), v0.1.

The Fe-side counterpart of data/mgo-sio2, and the second binary the FeO-MgO-SiO2 ternary
slag needs. Iron-saturated (all iron is Fe2+ / FeO; no Fe3+), matching Bowen & Schairer's
iron-crucible phase-equilibrium conditions.

v0.1 is IDEAL (endmember-only): the two pure-oxide liquid endmembers FeO(liq) and SiO2(liq)
assembled entirely from open pure-substance data, no fitted excess. Its interior mixing is a
documented placeholder pending an open-data optimization (needs FeO-SiO2 melt activities or
an MLIP enthalpy anchor - see PROVENANCE.md).

Endmember Gibbs G_liq(T) = G_solid(T) + dHfus*(1 - T/Tm), with the solid heat capacity in
Haas-Fisher form Cp = a + b*T + c*T^-2 integrated to the six ChemSage coefficients on the
term basis (1, T, T*lnT, T^2, T^3, 1/T).
"""
import math
from pathlib import Path

T0 = 298.15

# --- open published pure-oxide data (per-number citation in PROVENANCE.md) ---
OXIDES = {
    "FeO": dict(
        # Iron-saturated wustite per mole of O: Fe0.947O + 0.053 Fe (Robie & Hemingway 1995,
        # p.190; the Fe from SGTE GHSERFE via espei, without its small magnetic term). The
        # slags here are iron-saturated, and this reproduces the iron-wustite oxygen buffer;
        # the JANAF stoichiometric FeO used before 2026-09-29 was 9-10 kJ too stable at
        # 1200-1600 K. Cp a,b,c fit 400-1600 K; dHf/S298 are the effective 298 K constants
        # of that form (G within 53 J of the table, 600-1600 K). Melting: JANAF.
        dHf=-266612.5, S298=57.1260, a=41.67195, b=1.539999e-2, c=1.01017e6,
        Tm=1650.0, dHfus=24058.0,
        cation="Fe", anion="O", charge=2.0, stoich_el={"Fe": 1.0, "O": 1.0}, quad=(1.0, 1.0),
    ),
    "SiO2": dict(  # identical to data/mgo-sio2 (Robie-Hemingway solid; NIST-JANAF fusion)
        dHf=-905588.5, S298=50.8333, a=72.75, b=1.300e-3, c=-4.132e6,
        dHf_ref=-908400.0, S298_ref=43.4,   # see dbbuild STARTER_OXIDES
        Tm=1996.0, dHfus=9581.0,
        cation="Si", anion="O", charge=4.0, stoich_el={"Si": 1.0, "O": 2.0}, quad=(1.0, 2.0),
    ),
}

ELEMENTS = [("Fe", 55.845), ("Si", 28.085), ("O", 15.9994)]
Z_PER_CHARGE = 1.3774438 / 2.0
ORDER = ["FeO", "SiO2"]


def solid_gibbs_coeffs(dHf, S298, a, b, c):
    """Six ChemSage coefficients of the solid Gibbs energy for Cp = a + b*T + c*T^-2."""
    A = dHf - a * T0 - 0.5 * b * T0 * T0 + c / T0
    B = a - S298 + a * math.log(T0) + b * T0 - 0.5 * c / (T0 * T0)
    return [A, B, -a, -0.5 * b, 0.0, -0.5 * c]


def liquid_gibbs_coeffs(ox):
    A, B, C, D, E, F = solid_gibbs_coeffs(ox["dHf"], ox["S298"], ox["a"], ox["b"], ox["c"])
    return [A + ox["dHfus"], B - ox["dHfus"] / ox["Tm"], C, D, E, F]


def _fmt(x):
    return f"{x:.12E}"


def _mqmx_block(excess):
    """Serialize MQMX excess parameters (ChemSage layout the reader parses). Each dict:
    code 'Q'/'G', li the four 1-based quadruplet species [A,B,X,Y] (cation-mixing Fe+Si on
    O = [1,2,3,3]), exp the four exponents [p,q,0,0], coeffs the six term-basis coefficients."""
    out = []
    for ex in excess:
        out.append("   1")  # per-parameter nonzero mixing-type flag
        out.append(" " + ex["code"] + "   " + "   ".join(str(i) for i in ex["li"])
                   + "   " + "   ".join(str(e) for e in ex["exp"]))
        out.append("  " + "   ".join("0.00000000" for _ in range(6)))
        out.append("  " + "   ".join("0.00000000" for _ in range(6)))
        out.append("   0   0   " + "   ".join(_fmt(c) for c in ex["coeffs"]))
    out.append("   0")  # terminate the excess block
    return out


FEO_TM = 1650.0  # FeO melting point (K); the liquid correction applies only below it

# The assessed v0.4 liquid (assessment/assess.py): (p, q, a, b) for the Q term
# chi_Fe^p chi_Si^q with L = a + b*T, and the FeO(l) below-melting slope. The assessment
# writes FeO-SiO2-liquid.dat from these and the ternary builders read them from here.
# 2026-11-28 (data/slag5/ENDMEMBER_RULE.md, stage A): the FeO(l) below-melting slope moved out of
# the shared FeO liquid, which every FeO-bearing file reads, into this excess as T coefficients on
# [1,0] and [0,5], chosen one at a time where they paid (cost 48.9 with none, 38.9 with [0,5],
# 23.7 with [1,0] too; a third on [0,3] bought nothing). Total cost 23.74 against 27.44 before.
# The 2026-11-26 set was (-57104.982, 39.9646), -28367.3377, -32629.7125, 115777.5055,
# beta -27.2646; the 2026-09-29 set (-58713.8001, 40.2683), -28132.8735, -24367.8708,
# 102532.9712, beta -28.3391.
ASSESSED_EXCESS = [(0, 0, -102309.513, 58.0584), (1, 0, 136367.0636, -74.6723),
                   (0, 3, -16844.0377, 0.0), (0, 5, 360193.4804, -129.8916)]
FEO_LIQ_BETA = 0.0


def assessed_excess(li=(1, 2, 3, 3)):
    """ASSESSED_EXCESS as Q terms on the quadruplet li (FeO first, SiO2 second)."""
    return [dict(code="Q", li=list(li), exp=[p, q, 0, 0], coeffs=[a, b, 0, 0, 0, 0])
            for p, q, a, b in ASSESSED_EXCESS]


def _feo_liquid_intervals(ox, feo_liq_beta):
    """Gibbs intervals for the FeO liquid endmember.

    With no correction, a single interval (298-6000 K) = the JANAF-fusion liquid.
    With feo_liq_beta != 0, a phase-diagram calibration of the *supercooled* FeO
    liquid below its own melting point (Bjorkman 1985's method: dfG(FeO,l) below
    ~1644 K is fixed by the iron-silicate liquidus, not by fusion extrapolation).
    The correction dG = alpha + beta*T is added below FEO_TM and forced continuous
    there (alpha = -FEO_TM*beta), leaving FeO(l) at and above 1650 K untouched.
    Returns a list of (t_max, coeffs)."""
    base = liquid_gibbs_coeffs(ox)
    if not feo_liq_beta:
        return [(6000.0, base)]
    alpha = -FEO_TM * feo_liq_beta
    corr = list(base)
    corr[0] += alpha
    corr[1] += feo_liq_beta
    return [(FEO_TM, corr), (6000.0, base)]


def build(excess=None, version=None, feo_liq_beta=0.0):
    L = []
    ap = L.append
    ver = version or ("v0.2" if excess else "v0.1")
    ap(f" System FeO-SiO2  open iron-silicate slag database {ver} (provenance: data/feo-sio2/PROVENANCE.md)")
    ap(f"    {len(ELEMENTS)}    1    2    0")            # n_el, n_soln, count, n_stoich
    ap(" " + "                       ".join(e[0] for e in ELEMENTS))
    ap("   " + "              ".join(f"{m:.9f}" for _, m in ELEMENTS))
    ap("    6   1   2   3   4   5   6")
    ap("    6   1   2   3   4   5   6")

    ap(" FeO-SiO2-liquid")
    ap(" SUBQ")
    ap("   2   2")                                       # n_pairs, n_quads (MQMZ rows)
    for name in ORDER:
        ox = OXIDES[name]
        se = ox["stoich_el"]
        stoich_el = [se.get(el, 0.0) for el, _ in ELEMENTS]
        intervals = (_feo_liquid_intervals(ox, feo_liq_beta) if name == "FeO"
                     else [(6000.0, liquid_gibbs_coeffs(ox))])
        ap(f" {name}")
        ap(f"   1   {len(intervals)}   " + "   ".join(f"{s:.1f}" for s in stoich_el))
        for t_max, coeffs in intervals:
            ap(f"  {t_max:.4f}   " + "   ".join(_fmt(v) for v in coeffs))
        ap("  " + "   ".join(f"{v:.5f}" for v in [ox["quad"][0], ox["quad"][1], 0.0, 0.0, 0.0]))
        ap("  1.3774438")                                # anion-coordination base (divalent O)

    ap("   2   1")                                       # n_cat, n_an
    ap(" Fe+2                     Si+4")
    ap(" O")
    ap("  2.00000      4.00000")                         # cation charges
    ap("   1   1")                                       # cation groups
    ap("  2.00000")                                      # anion charge magnitude
    ap("   1")                                           # anion group
    ap("   1   2")                                       # pair cation indices
    ap("   1   1")                                       # pair anion indices

    z_fe, z_o = 2 * Z_PER_CHARGE, 2 * Z_PER_CHARGE
    z_si = 4 * Z_PER_CHARGE
    ap(f"   1   1   3   3   {z_fe:.7f}   {z_fe:.7f}   {z_o:.7f}   {z_o:.7f}")
    ap(f"   2   2   3   3   {z_si:.7f}   {z_si:.7f}   {z_o:.7f}   {z_o:.7f}")
    if excess:
        L.extend(_mqmx_block(excess))
    else:
        ap("   0")                                       # ideal v0.1 (no excess)
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
    from mqmqa.dbbuild import factsage_layout   # Thermochimica reads FactSage's line layout
    out = Path(__file__).with_name("FeO-SiO2-liquid.dat")
    out.write_text(factsage_layout(build()), encoding="ascii")
    print(f"wrote {out}")
    for name in ORDER:
        print(name, "liquid G coeffs =", [round(x, 4) for x in liquid_gibbs_coeffs(OXIDES[name])])
