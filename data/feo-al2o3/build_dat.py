"""FeO-Al2O3 under iron saturation (ChemSage .dat): the MQMQA liquid, wustite, corundum and the
hercynite spinel.

Every end member is imported from the builder that already ships it, so each phase has one Gibbs
function across the database:
  - liquid FeO with its below-1650 K interval: data/feo-sio2 (OXIDES["FeO"], FEO_LIQ_BETA)
  - liquid AlO1.5 and corundum: data/cao-al2o3 (ALO15, AL2O3_SOLID)
  - wustite: the iron-saturated FeO solid of data/feo-sio2 (Fe0.947O + 0.053 Fe per O)
  - hercynite FeAl2O4: data/spinel/endmembers.py
Iron saturation is carried by the FeO component itself, as in FeO-SiO2: its Gibbs energy is that of
wustite in equilibrium with metallic iron, so metallic Fe is not a separate phase on this join.

The three solids are one-lattice species solutions (ChemSage RKMP), so their measured solubilities
are modeled: Al2O3 in wustite and FeO in corundum on a per-cation basis, and the Al2O3 excess of the
spinel through the shared defect-alumina species AL8_3O4 (Al8/3O4). Assessed values are in this file; the fit is
assessment/assess.py. Provenance in PROVENANCE.md.
"""
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
sys.path.insert(0, str(DATA.parent / "python"))

from mqmqa import dbbuild                               # noqa: E402
from mqmqa.dbbuild import BinaryExcess, Component, ExcessTerm, SystemSpec  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, DATA / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_fs = _load("feal_feo_sio2", "feo-sio2/build_dat.py")
_ca = _load("feal_cao_al2o3", "cao-al2o3/build_dat.py")
_sp = _load("feal_spinel", "spinel/endmembers.py")
_mg = _load("feal_mgo_al2o3", "mgo-al2o3/build_dat.py")

_W = _fs.OXIDES["FeO"]
FEO = Component(
    name="FeO", cation="Fe", charge=2.0, n_cation=1.0, n_oxygen=1.0,
    dHf=_W["dHf"], S298=_W["S298"], a=_W["a"], b=_W["b"], c=_W["c"],
    Tm=_W["Tm"], dHfus=_W["dHfus"], liq_beta=_fs.FEO_LIQ_BETA,
    source="data/feo-sio2/build_dat.py: iron-saturated wustite, JANAF fusion, FEO_LIQ_BETA")
ALO15 = _ca.ALO15
AL2O3_SOLID = _ca.AL2O3_SOLID
WUSTITE = {k: _W[k] for k in ("dHf", "S298", "a", "b", "c")}

ELEMENTS = ["Fe", "Al", "O"]

# Assessed liquid (assessment/assess.py): (p, q, a, b) for (a + b T) chi_Fe^p chi_Al^q on the
# (Fe,Al/O,O) quadruplet, FeO first. Refitted 2026-11-26 on the refitted FeO-SiO2 liquid (was
# -10569.42, 12073.56, -25423.91).
# Refitted 2026-11-28 on the FeO(l) without its below-melting correction (data/slag5/ENDMEMBER_RULE.md,
# stage A; Sol job feoal2o3, assess.py --stage=liquid --fit): fitted liquidus RMS 12.5 K over 14,
# held out 6.3 K over 5. Was (-10621.54, 12165.41, -25440.3).
ASSESSED_EXCESS = [(0, 0, -12405.19, 0.0), (1, 0, 15154.19, 0.0), (0, 3, -23088.54, 0.0)]

# Solubilities. Aluminium enters rock salt as the AL2_3O species (Al2/3 plus a cation vacancy) and
# spinel as the defect alumina AL8_3O4; both are shared species whose energies data/mgo-al2o3 and
# data/spinel/endmembers.py set, so here only their interactions with the iron species are fitted,
# each a + b T (J, J/K) between the two species of the phase. FeO in corundum is this file's own
# species, its energy a + b T per cation relative to wustite.
WUSTITE_FE_AL_L = (26868.81, 0.0)
CORUNDUM_FEO = (-7951.15, 16.63)
CORUNDUM_L = (0.0, 0.0)
SPINEL_FE_DEFECT_L = (24499.22, 4.91)


def g_coeffs(cf):
    """Six ChemSage coefficients for a Haas-Fisher solid dict."""
    return dbbuild.solid_gibbs_coeffs(cf["dHf"], cf["S298"], cf["a"], cf["b"], cf["c"])


def g_eval(c6, T):
    return c6[0] + c6[1] * T + c6[2] * T * math.log(T) + c6[3] * T * T + c6[4] * T ** 3 + c6[5] / T


def _plus(c6, scale, ab):
    out = [scale * v for v in c6]
    out[0] += ab[0]
    out[1] += ab[1]
    return out


def species():
    """{phase: [(species, element amounts Fe/Al/O, six Gibbs coefficients), ...]}"""
    cor, wus = g_coeffs(AL2O3_SOLID), g_coeffs(WUSTITE)
    herc = _sp.gibbs_coeffs("hercynite")[:6]
    return {
        "WUSTITE": [("FEO", (1.0, 0.0, 1.0), wus),
                    ("AL2_3O", (0.0, 2.0 / 3.0, 1.0), list(_mg.species_coeffs()["AL2_3O"]))],
        "CORUNDUM": [("ALO1.5", (0.0, 1.0, 1.5), _plus(cor, 0.5, (0.0, 0.0))),
                     ("FEO", (1.0, 0.0, 1.0), _plus(wus, 1.0, CORUNDUM_FEO))],
        "SPINEL": [("FEAL2O4", (1.0, 2.0, 4.0), herc),
                   ("AL8_3O4", (0.0, 8.0 / 3.0, 4.0), _sp.gibbs_coeffs("defect_alumina")[:6])],
    }


L0 = {"WUSTITE": lambda: WUSTITE_FE_AL_L, "CORUNDUM": lambda: CORUNDUM_L,
      "SPINEL": lambda: SPINEL_FE_DEFECT_L}


def _fmt(x):
    return f"{x:.12E}"


def _rkmp_block(name, members, l0):
    out = [f" {name}", " RKMP"]
    for sp, el, c6 in members:
        out.append(f" {sp}")
        out.append("   1   1   " + "   ".join(f"{v:.15f}" for v in el))
        out.append("  6000.0000   " + "   ".join(_fmt(v) for v in c6))
    if any(l0):
        out.append("   2")
        out.append("   1   2   1")
        out.append("  " + "   ".join(_fmt(v) for v in (l0[0], l0[1], 0.0, 0.0, 0.0, 0.0)))
    out.append("   0")
    return out


def assessed_terms():
    return [ExcessTerm(a=a, b=b, p=p, q=q) for p, q, a, b in ASSESSED_EXCESS]


def build(terms=None, out=None, version="v0.1"):
    """Write the .dat; terms None means the assessed liquid."""
    terms = assessed_terms() if terms is None else terms
    spec = SystemSpec("FeO-AlO1.5", [FEO, ALO15],
                      [BinaryExcess("FeO", "AlO1.5", list(terms))] if terms else [],
                      version=version,
                      provenance="iron-saturated FeO-Al2O3; see data/feo-al2o3/PROVENANCE.md")
    lines = dbbuild.write_dat(spec).splitlines()
    sp = species()
    lines[1] = (f"    {len(ELEMENTS)}    {1 + len(sp)}    2    "
                + "    ".join(str(len(m)) for m in sp.values()) + "    0")
    for name, members in sp.items():
        # species in alphabetical order, the order pycalphad lists a phase's constituents in, so
        # site-fraction vectors mean the same thing to both readers (a two-species L0 is symmetric)
        lines += _rkmp_block(name, sorted(members, key=lambda m: m[0]), L0[name]())
    path = Path(out) if out else HERE / "FeO-Al2O3.dat"
    path.write_text(dbbuild.factsage_layout("\n".join(lines) + "\n"), encoding="ascii")
    return path


if __name__ == "__main__":
    print("wrote", build())
