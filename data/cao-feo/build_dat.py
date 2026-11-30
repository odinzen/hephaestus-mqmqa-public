"""Build the CaO-FeO database under iron saturation (ChemSage .dat): the MQMQA liquid
(Ca2+, Fe2+ on O), the lime-wustite rock-salt solution, and gamma and liquid iron.

All iron is Fe2+, as in data/feo-sio2: the liquid FeO end member is the iron-saturated melt and
the solid FeO is iron-saturated wustite. Both oxide end members are imported from the shipped
binary builders, never copied: CaO(l) and lime from data/cao-sio2, FeO(l) with its
below-melting correction FEO_LIQ_BETA and wustite from data/feo-sio2. The lime-wustite
solution is data/cao-feo/lime_wustite.py, iron is data/cao-feo/iron.py.

The assessed liquid excess is ASSESSED_EXCESS below (assessment/assess.py), Q terms
chi_Ca^p chi_Fe^q on (Ca,Fe/O,O) with L = a + b T.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE.parent


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, D / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_cao = _load("cf_cao_bd", "cao-sio2/build_dat.py")
_feo = _load("cf_feo_bd", "feo-sio2/build_dat.py")
lw = _load("cf_lime_wustite", "cao-feo/lime_wustite.py")
iron = _load("cf_iron", "cao-feo/iron.py")

ELEMENTS = [("Ca", 40.078), ("Fe", 55.845), ("O", 15.9994)]
Z_PER_CHARGE = _cao.Z_PER_CHARGE
assert Z_PER_CHARGE == _feo.Z_PER_CHARGE
OUT = HERE / "CaO-FeO.dat"

# (p, q, a, b): Q term chi_Ca^p chi_Fe^q on (Ca,Fe/O,O), L = a + b T (J/mol). Assessed
# 2026-11-18, refitted 2026-11-26 on the refitted FeO-SiO2 liquid (assessment/assess.py; cost 7.25
# over 14 residuals, RMS 1.06 sigma; the 2026-11-18 set was -125623.298 + 51.7035 T, -36834.4074).
# Refitted 2026-11-28 under assessment/RULE.md with Schurmann's liquidus, on the FeO(l) without its
# below-melting correction (data/slag5/ENDMEMBER_RULE.md): cost 38.91, a T coefficient on [1,0] kept.
# The 2026-11-26 set was (-125326.3314, 51.7678), -36798.0251.
ASSESSED_EXCESS = [(0, 0, -88641.9486, 22.7787), (1, 0, 12625.5432, -0.4949)]


def assessed_excess(li=(1, 2, 3, 3), terms=None):
    """ASSESSED_EXCESS as Q terms on the quadruplet li (CaO first, FeO second)."""
    return [dict(code="Q", li=list(li), exp=[p, q, 0, 0], coeffs=[a, b, 0, 0, 0, 0])
            for p, q, a, b in (ASSESSED_EXCESS if terms is None else terms)]


def _fmt(x):
    return f"{x:.12E}"


def liquid_intervals(name):
    """Gibbs intervals of the CaO or FeO liquid end member, from the shipped builders."""
    if name == "FeO":
        return _feo._feo_liquid_intervals(_feo.OXIDES["FeO"], _feo.FEO_LIQ_BETA)
    ox = _cao.OXIDES["CaO"]
    base = _cao.liquid_gibbs_coeffs(ox)
    beta = _cao.CAO_LIQ_BETA
    if not beta:
        return [(6000.0, base)]
    corr = list(base)
    corr[0] += -ox["Tm"] * beta
    corr[1] += beta
    return [(ox["Tm"], corr), (6000.0, base)]


def _mqmx_block(excess):
    out = []
    for ex in excess:
        out.append("   1")
        out.append(" " + ex["code"] + "   " + "   ".join(str(i) for i in ex["li"])
                   + "   " + "   ".join(str(e) for e in ex["exp"]))
        out.append("  " + "   ".join("0.00000000" for _ in range(6)))
        out.append("  " + "   ".join("0.00000000" for _ in range(6)))
        out.append("   0   0   " + "   ".join(_fmt(c) for c in ex["coeffs"]))
    out.append("   0")
    return out


def liquid_block(excess):
    L = [" CaO-FeO-liquid", " SUBQ", "   2   2"]
    stoich = {"CaO": {"Ca": 1.0, "O": 1.0}, "FeO": {"Fe": 1.0, "O": 1.0}}
    for name in ("CaO", "FeO"):
        ivs = liquid_intervals(name)
        L.append(f" {name}")
        L.append(f"   1   {len(ivs)}   " + "   ".join(f"{stoich[name].get(e, 0.0):.1f}"
                                                    for e, _ in ELEMENTS))
        for t_max, c in ivs:
            L.append(f"  {t_max:.4f}   " + "   ".join(_fmt(v) for v in c))
        L.append("  " + "   ".join(f"{v:.5f}" for v in (1.0, 1.0, 0.0, 0.0, 0.0)))
        L.append("  1.3774438")
    z = 2 * Z_PER_CHARGE
    L += ["   2   1", " Ca+2                     Fe+2", " O", "  2.00000      2.00000",
          "   1   1", "  2.00000", "   1", "   1   2", "   1   1",
          f"   1   1   3   3   {z:.7f}   {z:.7f}   {z:.7f}   {z:.7f}",
          f"   2   2   3   3   {z:.7f}   {z:.7f}   {z:.7f}   {z:.7f}"]
    L += _mqmx_block(excess)
    return L


def build(excess=None, solid=None, version="v0.1"):
    """The full file. `excess` (liquid Q terms) and `solid` (lime-wustite [(a, b), (a, b)])
    default to the assessed values; the assessment passes trial values."""
    excess = assessed_excess() if excess is None else excess
    elements = [e.upper() for e, _ in ELEMENTS]
    n_stoich = len(iron.PHASES)
    L = [f" System CaO-FeO  iron-saturated oxide database {version}"
         " (provenance: data/cao-feo/PROVENANCE.md)",
         f"    {len(ELEMENTS)}    2    2    2    {n_stoich}",
         " " + "                       ".join(e for e, _ in ELEMENTS),
         "   " + "              ".join(f"{m:.9f}" for _, m in ELEMENTS),
         "    6   1   2   3   4   5   6",
         "    6   1   2   3   4   5   6"]
    L += liquid_block(excess)
    L += lw.subl_block(elements, params=solid)
    L += iron.stoich_blocks(elements)
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
    from mqmqa.dbbuild import factsage_layout   # Thermochimica reads FactSage's line layout
    OUT.write_text(factsage_layout(build()), encoding="ascii")
    print(f"wrote {OUT}")
