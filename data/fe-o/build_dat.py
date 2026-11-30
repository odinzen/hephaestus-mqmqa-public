"""Write the Fe-O database with ferric iron (ChemSage .dat), from iron saturation to 1 atm O2.

Phases (Gibbs functions in endmembers.py, sources in PROVENANCE.md):
- GAS: O2, ideal, 1 bar data; only with build(gas=True), not in the shipped file.
- FE-O-LIQUID: MQMQA oxide melt, Fe+2 and Fe+3 on O. FeO is the data/feo-sio2 liquid; FeO1.5
  is half of R&H hematite plus an assessed a + b T.
- WUSTITE: Fe(1-v)O as the ionic model (Fe+2, Fe+3, Va)1(O-2)1 with charge balance, written as
  the exactly equivalent solution of FEO and FE2_3O (Fe2/3O) per mole of O (PROVENANCE.md shows the
  equivalence: the cation-site entropy is the species entropy plus a linear term, carried by
  the FE2/3O endmember).
- MAGNETITE: (Fe,Va)3(Va,Fe)1(O)4, stoichiometric Fe3O4 from R&H with cation vacancies on the
  normal sites and iron on interstitial sites, the defects Dieckmann 1982 measured.
- HEMATITE, Fe2O3 from R&H, stoichiometric.
- BCC_A2, FCC_A1 and FE_LIQUID: pure iron as compounds, the SGTE magnetism of bcc and fcc
  written out exactly as power terms; no dissolved oxygen.

The assessed numbers are PARAMS below, written by assessment/assess.py.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
from mqmqa.dbbuild import factsage_layout  # noqa: E402  (Thermochimica reads FactSage's layout)
sys.path.insert(0, str(HERE))

import endmembers as em  # noqa: E402

ELEMENTS = [("Fe", 55.845), ("O", 15.9994)]
Z_PER_CHARGE = 1.3774438 / 2.0
TWO_THIRDS = 2.0 / 3.0

# Assessed parameters (assessment/assess.py). Energies J, entropies J/K, per formula unit of
# the endmember named.
PARAMS = {
    # wustite: G(FEO) = G(Fe0.947O, R&H) + 0.053 GHSERFE + a + b T
    "ws_feo": (21.445634158357954, 0.18186294755275995),
    # G(FE2/3O) = G(hematite)/3 + a + b T
    "ws_fe23o": (36358.62901843018, -17.22616690626111),
    # Redlich-Kister L0, L1 between FEO and FE2/3O, each a + b T
    "ws_L": [(-56574.90242501875, 26.045600835352325), (37621.3243037807, -12.480862115251647)],
    # hematite phase: R&H + a + b T (the wustite and liquid endmembers keep R&H unshifted)
    "hem_shift": (3955.8475645472568, -2.75242299424552),
    # magnetite: G(Va3O4) = G(Fe3O4) - 3 GHSERFE + a + b T ; G(Fe4O4) = G(Fe3O4) + GHSERFE + a + b T
    "mt_vac": (1525987.2740339066, 118.39594975162798),
    # Redlich-Kister L0 between Fe and Va on the normal sites, interstitial site vacant
    "mt_LV": (-1076586.6072190423, 0.0),
    "mt_int": (73991.48522324987, -38.3600235630428),
    # liquid: the data/feo-sio2 FeO liquid + a + b T, a correction found here and NOT carried
    # into data/feo-sio2 (PROVENANCE.md, design note: Michael decides)
    "liq_feo_shift": (10037.660071171837, -6.495548885439943),
    # liquid: G(FeO1.5) = G(hematite)/2 + a + b T
    "liq_feo15": (72579.52398363249, -37.71793006222754),
    # Q terms on (Fe+2, Fe+3 / O, O): (p, q, a, b)
    "liq_Q": [(0, 0, -70830.15890251349, 25.449032039029305), (1, 0, 21439.81310372471, 0.0)],
}


def _fmt(x):
    return f"{x:.12E}"


def _record(name, intervals, stoich):
    """A species record. Type 4 (with additional terms) when any interval needs one."""
    extra = any(ex for _, _, ex in intervals)
    eq = 4 if extra else 1
    L = [f" {name}",
         f"  {eq:2d}   {len(intervals)}   " + "   ".join(repr(float(s)) for s in stoich)]
    for t_max, c, ex in intervals:
        L.append(f"  {t_max:.4f}   " + "   ".join(_fmt(v) for v in c))
        if extra:
            L.append(f"   {len(ex)}   " + "   ".join(f"{_fmt(v)}   {p:.2f}" for v, p in ex))
    return L


def _coeff_row(a, b):
    return "  " + "   ".join(_fmt(v) for v in (a, b, 0.0, 0.0, 0.0, 0.0))


def solids(params=None):
    """Gibbs intervals of every solid endmember, from the same functions the fit uses."""
    p = params or PARAMS
    fe = em.fe_intervals()
    wus, hem, mag = em.rh_intervals("wustite"), em.rh_intervals("hematite"), em.rh_intervals("magnetite")
    a, b = p["ws_feo"]
    feo = em.shift(em.combine((1.0, wus), (0.053, fe["BCC"])), a, b)
    a, b = p["ws_fe23o"]
    fe23o = em.shift(hem, a, b, scale=1.0 / 3.0)
    a, b = p["mt_vac"]
    va3o4 = em.shift(em.combine((1.0, mag), (-3.0, fe["BCC"])), a, b)
    a, b = p["mt_int"]
    fe4o4 = em.shift(em.combine((1.0, mag), (1.0, fe["BCC"])), a, b)
    fe1o4 = em.combine((1.0, va3o4), (1.0, fe4o4), (-1.0, mag))
    a, b = p.get("hem_shift", (0.0, 0.0))
    m = em.fe_magnetic()
    # pure iron carries its magnetism as exact power terms, so the iron phases are compounds
    bcc = em.combine((1.0, fe["BCC"]), (1.0, em.magnetic_intervals(*m["BCC"])))
    fcc = em.combine((1.0, fe["FCC"]), (1.0, em.magnetic_intervals(*m["FCC"])))
    return dict(FEO=feo, FE23O=fe23o, FE3O4=mag, VA3O4=va3o4, FE4O4=fe4o4, FE1O4=fe1o4,
                HEMATITE=em.shift(hem, a, b), BCC=bcc, FCC=fcc, FE_LIQ=fe["LIQUID"])


def feo_liquid(params=None):
    a, b = (params or PARAMS).get("liq_feo_shift", (0.0, 0.0))
    return em.shift(em.feo_liquid_intervals(), a, b)


def feo15_liquid(params=None):
    a, b = (params or PARAMS)["liq_feo15"]
    return em.shift(em.rh_intervals("hematite"), a, b, scale=0.5)


def build(params=None, out=None, gas=False):
    """Write the database. The shipped file has no gas phase: the format writers do not carry
    ChemSage ideal gases yet, and every tracked .dat must convert. gas=True adds O2 (for
    fixed-pressure work: validate.py, the fit, tests/test_fe_o.py), written to scratch."""
    p = params or PARAMS
    s = solids(p)
    o2, _ = em.o2_intervals()
    stoich = [("BCC_A2", s["BCC"], (1.0, 0.0)), ("FCC_A1", s["FCC"], (1.0, 0.0)),
              ("FE_LIQUID", s["FE_LIQ"], (1.0, 0.0)), ("HEMATITE", s["HEMATITE"], (2.0, 3.0))]
    L = []
    ap = L.append
    ap(" System Fe-O with ferric iron, open database v0.1 (provenance: data/fe-o/PROVENANCE.md)")
    counts = ([1] if gas else []) + [2, 2, 4]
    ap(f"    2    {len(counts)}    " + "    ".join(str(c) for c in counts) + f"    {len(stoich)}")
    ap(" " + "                       ".join(e for e, _ in ELEMENTS))
    ap("   " + "              ".join(f"{m:.9f}" for _, m in ELEMENTS))
    ap("    6   1   2   3   4   5   6")
    ap("    6   1   2   3   4   5   6")

    if gas:
        ap(" GAS")
        ap(" IDMX")
        L += _record("O2", o2, (0.0, 2.0))

    ap(" FE-O-LIQUID")
    ap(" SUBQ")
    ap("   2   2")
    for name, ivs, st, q in (("FeO", feo_liquid(p), (1.0, 1.0), (1.0, 1.0)),
                             ("FeO1.5", feo15_liquid(p), (1.0, 1.5), (1.0, 1.5))):
        L += _record(name, ivs, st)
        ap("  " + "   ".join(f"{v:.5f}" for v in (q[0], q[1], 0.0, 0.0, 0.0)))
        ap("  1.3774438")
    ap("   2   1")
    ap(" Fe+2                     Fe+3")
    ap(" O")
    ap("  2.00000      3.00000")
    ap("   1   1")
    ap("  2.00000")
    ap("   1")
    ap("   1   2")
    ap("   1   1")
    z2, z3, zo = 2 * Z_PER_CHARGE, 3 * Z_PER_CHARGE, 2 * Z_PER_CHARGE
    ap(f"   1   1   3   3   {z2:.7f}   {z2:.7f}   {zo:.7f}   {zo:.7f}")
    ap(f"   2   2   3   3   {z3:.7f}   {z3:.7f}   {zo:.7f}   {zo:.7f}")
    for pq, qq, a, b in p["liq_Q"]:
        ap("   1")
        ap(f" Q   1   2   3   3   {pq}   {qq}   0   0")
        ap("  " + "   ".join("0.00000000" for _ in range(6)))
        ap("  " + "   ".join("0.00000000" for _ in range(6)))
        ap("   0   0   " + "   ".join(_fmt(v) for v in (a, b, 0.0, 0.0, 0.0, 0.0)))
    ap("   0")

    ap(" WUSTITE")
    ap(" RKMP")
    # species in name order (FE2_3O, FEO) for the TDB writers; the PARAMS terms are in
    # powers of (y_FEO - y_FE2_3O), so the odd orders change sign as written
    L += _record("FE2_3O", s["FE23O"], (TWO_THIRDS, 1.0))
    L += _record("FEO", s["FEO"], (1.0, 1.0))
    if p["ws_L"]:
        ap("   2")
        ap(f"   1   2   {len(p['ws_L'])}")
        for k, (a, b) in enumerate(p["ws_L"]):
            sign = -1.0 if k % 2 else 1.0
            ap(_coeff_row(sign * a, sign * b))
    ap("   0")

    ap(" MAGNETITE")
    ap(" SUBL")
    for name, key, st in (("FE3O4", "FE3O4", (3.0, 4.0)), ("VA3O4", "VA3O4", (0.0, 4.0)),
                          ("FE4O4", "FE4O4", (4.0, 4.0)), ("FE1O4", "FE1O4", (1.0, 4.0))):
        L += _record(name, s[key], st)
    ap("   3")
    ap("   3.000000   1.000000   4.000000")
    ap("   2   2   1")
    ap("   FE   VA")            # constituents in name order on every site (TDB writers)
    ap("   FE   VA")
    ap("   O")
    ap("   1   2   1   2")     # sublattice 1 constituent of each endmember
    ap("   2   2   1   1")     # sublattice 2 (the interstitial site: Va for Fe3O4 and Va3O4)
    ap("   1   1   1   1")     # sublattice 3
    a, b = p["mt_LV"]
    if a or b:
        ap("   4")
        ap("   1   2   4   5   1")  # Fe, Va on the normal sites : Va : O, one order
        ap(_coeff_row(a, b))
    ap("   0")


    for name, ivs, st in stoich:
        L += _record(name, ivs, st)
    text = "\n".join(L) + "\n"
    path = Path(out) if out else HERE / "Fe-O.dat"
    # the .dat writer does not carry an IDMX gas yet, so the file with O2 (a test fixture, not
    # shipped) keeps the builder's own layout, which Hephaestus and pycalphad read
    path.write_text(text if gas else factsage_layout(text), encoding="ascii")
    return path


if __name__ == "__main__":
    print("wrote", build())
