"""MgO-Al2O3 v0.1: MQMQA liquid, periclase and spinel solid solutions, corundum.

Every Gibbs function of a pure phase is imported from the module that ships it, never copied:
the MgO liquid and periclase from data/mgo-sio2/build_dat.py (OXIDES["MgO"], with the assessed
liquid heat capacity), the AlO1.5 liquid and corundum from data/cao-al2o3/build_dat.py, and
stoichiometric spinel MgAl2O4 from data/spinel/endmembers.py. What this binary adds is assessed
here (PROVENANCE.md, assessment/assess.py):

  SPINEL     RKMP  MGAL2O4 + AL8_3O4 + MG4O4. AL8_3O4 (Al8/3O4) is the defect spinel of
             gamma-alumina composition (Mg replaced by Al2/3 and a vacancy, the 3 Mg = 2 Al + Va
             exchange), so the solution runs from MgAl2O4 to Al2O3. MG4O4 carries the MgO excess.
             Both, and their term with MgAl2O4, are shared: data/spinel/endmembers.py holds them.
  PERICLASE  RKMP  MGO + AL2_3O (Al2/3O), the same exchange on the rock-salt cation sites.

Both solids are written as species solutions so that every end member is charge neutral: the
sublattice reader takes element constituents only, and Mg/Al/Va mixing on one site cannot be
written with neutral end members that way. A species solution mixes one site per formula; the
Al2/3-plus-vacancy unit carries the rest of its configurational entropy as the constant S_INT, so
Mg, Al and vacancies are random on that site exactly (PROVENANCE.md, "Models").
"""
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))

from mqmqa import dbbuild                                       # noqa: E402
from mqmqa.dbbuild import BinaryExcess, Component, ExcessTerm, SystemSpec  # noqa: E402

R = dbbuild.R
M_MGO, M_AL2O3 = 40.304, 101.961


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_MS = _load("mgal_mgo_sio2_build", HERE.parent / "mgo-sio2" / "build_dat.py")
_CA = _load("mgal_cao_al2o3_build", HERE.parent / "cao-al2o3" / "build_dat.py")
_SP = _load("mgal_spinel_endmembers", HERE.parent / "spinel" / "endmembers.py")

_OX = _MS.OXIDES["MgO"]
MGO = Component(
    name="MgO", cation="Mg", charge=2.0, n_cation=1.0, n_oxygen=1.0,
    dHf=_OX["dHf"], S298=_OX["S298"], a=_OX["a"], b=_OX["b"], c=_OX["c"],
    Tm=_OX["Tm"], dHfus=_OX["dHfus"], liq_dcp=_OX["dCp_fus"],
    source="data/mgo-sio2/build_dat.py OXIDES['MgO'] (CODATA, JANAF; assessed liquid Cp)")
ALO15 = _CA.ALO15

# Solid Gibbs functions per formula, six coefficients on (1, T, T lnT, T^2, T^3, 1/T)
G_PERICLASE = _MS.solid_gibbs_coeffs(_OX["dHf"], _OX["S298"], _OX["a"], _OX["b"], _OX["c"])
_C = _CA.AL2O3_SOLID
G_CORUNDUM = dbbuild.solid_gibbs_coeffs(_C["dHf"], _C["S298"], _C["a"], _C["b"], _C["c"])
G_SPINEL = _SP.gibbs_coeffs("spinel")[:6]

# Configurational entropy of the Al2/3 Va1/3 unit, J/K per unit: what random Al and vacancies
# on that one site add to the species solution's own mixing term (defined with the spinel species)
assert _SP.R == R
S_INT = _SP.S_INT

# The assessment (assessment/assess.py). Energies J, entropies J/K, per formula of the species.
#   h_def, s_def  Al8/3O4 against 4/3 corundum (s_def beyond S_INT)
#   l_sp_a/b      MgAl2O4-Al8/3O4 interaction a + b T
#   h_exc, s_exc  Mg4O4 against 4 periclase
#   h_alo, s_alo  Al2/3O against 1/3 corundum (s_alo beyond S_INT); l_per periclase interaction
#   liq           (p, q, a, b): (a + b T) chi_Mg^p chi_Al^q on the (Mg,Al/O,O) quadruplet
#   ds_sp         sensitivity lever only (assess.py --spinel-entropy): an entropy added to the
#                 shipped MgAl2O4; not part of the assessment, which keeps the shipped spinel
#   sro_x         x_Al of strongest Mg-Al ordering in the liquid; None is the charge-proportional
#                 default, x = 0.4
# The spinel values are stored in data/spinel/endmembers.py, which every spinel file reads.
ASSESSED = dict(
    sro_x=0.460455,
    h_def=_SP.DEFECT_ALUMINA_DH, s_def=_SP.DEFECT_ALUMINA_DS,
    l_sp_a=_SP.SPINEL_MG_DEFECT_L[0], l_sp_b=_SP.SPINEL_MG_DEFECT_L[1],
    h_exc=_SP.MGO_EXCESS_DH, s_exc=_SP.MGO_EXCESS_DS,
    h_alo=28293.7, s_alo=6.9047, l_per=29036.5,
    liq=[(0, 0, 27225.6, -25.7356)],
)

# Species of each solid solution: (name, n_Mg, n_Al, n_O), in the order the fitting code uses.
# The file lists them by name (pycalphad's order), so both readers number them alike.
SPINEL_SPECIES = [("MGAL2O4", 1.0, 2.0, 4.0), ("AL8_3O4", 0.0, 8.0 / 3.0, 4.0),
                  ("MG4O4", 4.0, 0.0, 4.0)]
PERICLASE_SPECIES = [("MGO", 1.0, 0.0, 1.0), ("AL2_3O", 0.0, 2.0 / 3.0, 1.0)]


def _shift(coeffs, scale, h, s):
    out = [scale * c for c in coeffs]
    out[0] += h
    out[1] -= s
    return out


def species_coeffs(params=None):
    """{species: six Gibbs coefficients per formula} of both solid solutions."""
    p = dict(ASSESSED, **(params or {}))
    # the fit moves the shared spinel species by its trial values less the stored ones
    return {
        "MGAL2O4": _shift(G_SPINEL, 1.0, 0.0, p.get("ds_sp", 0.0)),
        "AL8_3O4": _shift(_SP.gibbs_coeffs("defect_alumina")[:6], 1.0,
                          p["h_def"] - _SP.DEFECT_ALUMINA_DH, p["s_def"] - _SP.DEFECT_ALUMINA_DS),
        "MG4O4": _shift(_SP.gibbs_coeffs("mgo_excess")[:6], 1.0,
                        p["h_exc"] - _SP.MGO_EXCESS_DH, p["s_exc"] - _SP.MGO_EXCESS_DS),
        "MGO": list(G_PERICLASE),
        "AL2_3O": _shift(G_CORUNDUM, 1.0 / 3.0, p["h_alo"], p["s_alo"] + S_INT),
    }


def gibbs(coeffs, T):
    A, B, C, D, E, F = coeffs
    return A + B * T + C * T * math.log(T) + D * T * T + E * T ** 3 + F / T


def excess(params=None):
    """{phase: [(i, j, [L0 coeffs], ...)]}: Redlich-Kister pairs by 1-based species index."""
    p = dict(ASSESSED, **(params or {}))
    out = {"SPINEL": [], "PERICLASE": []}
    if p["l_sp_a"] or p["l_sp_b"]:
        out["SPINEL"].append((1, 2, [[p["l_sp_a"], p["l_sp_b"], 0, 0, 0, 0]]))
    if p["l_per"]:
        out["PERICLASE"].append((1, 2, [[p["l_per"], 0, 0, 0, 0, 0]]))
    return out


def mgal_mixed_z(x):
    """(Z_Mg, Z_Al, Z_O, Z_O) of the (Mg,Al/O,O) quadruplet ordering most at x_Al = x, the
    quadruplet charge balance 2/Z_Mg + 3/Z_Al = 4/Z_O kept (as mgo-sio2 mgsi_mixed_z)."""
    z_o = 2 * dbbuild.Z_PER_CHARGE
    r = x / (1.0 - x)                        # Z_Mg / Z_Al
    z_mg = (2.0 + 3.0 * r) * z_o / 4.0
    return (z_mg, z_mg / r, z_o, z_o)


def liquid_terms(params=None):
    p = dict(ASSESSED, **(params or {}))
    return [ExcessTerm(a=a, b=b, p=pp, q=q) for pp, q, a, b in p["liq"] if a or b]


def _fmt(x):
    return f"{x:.12E}"


def _record(name, stoich, coeffs):
    """A species or compound record, Gibbs type 1, one range (elements Mg, Al, O)."""
    return [f" {name}",
            "   1   1   " + "   ".join(f"{s:.15f}" for s in stoich),
            "  6000.0000   " + "   ".join(_fmt(v) for v in coeffs)]


def _rkmp(name, species, coeffs, terms):
    """Species written by name; term indices (1-based, in `species` order) follow them."""
    order = sorted(range(len(species)), key=lambda k: species[k][0])
    at = {k: n + 1 for n, k in enumerate(order)}
    L = [f" {name}", " RKMP"]
    for k in order:
        sp, mg, al, o = species[k]
        L += _record(sp, (mg, al, o), coeffs[sp])
    for i, j, orders in terms:
        if any(any(r) for r in orders[1::2]):
            raise ValueError("odd Redlich-Kister orders depend on the species order")
        # with even orders only the pair's order is free; ascending is what readers sort to
        lo, hi = sorted((at[i - 1], at[j - 1]))
        L += ["   2", f"   {lo}   {hi}   {len(orders)}"]
        L += ["  " + "   ".join(_fmt(v) for v in row) for row in orders]
    L.append("   0")
    return L


def p_sro(params):
    return dict(ASSESSED, **(params or {}))["sro_x"]


def build(params=None, out=None, liquid_only=False):
    """Write the .dat; params override ASSESSED (the fit passes trial values)."""
    spec = SystemSpec(
        "MgO-AlO1.5", [MGO, ALO15],
        [BinaryExcess("MgO", "AlO1.5", liquid_terms(params))] if liquid_terms(params) else [],
        version="v0.1",
        quad_z=({} if p_sro(params) is None else {("MgO", "AlO1.5"): mgal_mixed_z(p_sro(params))}),
        provenance="Alper et al. 1962, Fujii et al. 2000, Rankin & Merwin 1916, Navrotsky et al. "
                   "calorimetry; see PROVENANCE.md")
    lines = dbbuild.write_dat(spec).splitlines()
    if not liquid_only:
        cf = species_coeffs(params)
        xs = excess(params)
        lines[1] = (f"    3    3    2    {len(PERICLASE_SPECIES)}    {len(SPINEL_SPECIES)}    1")
        lines += _rkmp("PERICLASE", PERICLASE_SPECIES, cf, xs["PERICLASE"])
        lines += _rkmp("SPINEL", SPINEL_SPECIES, cf, xs["SPINEL"])
        lines += _record("Al2O3_corundum", (0.0, 2.0, 3.0), G_CORUNDUM)
    path = out or (HERE / "MgO-Al2O3.dat")
    Path(path).write_text(dbbuild.factsage_layout("\n".join(lines) + "\n"), encoding="ascii")
    return path


if __name__ == "__main__":
    print("wrote", build())
