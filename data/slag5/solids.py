"""Every solid of the CaO-FeO-MgO-Al2O3-SiO2 system under iron saturation, as ChemSage blocks for
the element order of the five-oxide file, each taken from the module that ships it.

Shared phases are merged, never redefined. The rock salt is one phase over CAO, FEO, MGO and
AL2_3O (lime, wustite, periclase), with the interactions of the binary files that assessed them
(cao-feo, cao-mgo, magnesiowustite, mgo-al2o3, feo-al2o3) and none between Ca and Al, which no
data constrain. The spinel is one phase over MGAL2O4, FEAL2O4, AL8_3O4 and MG4O4 (mgo-al2o3,
feo-al2o3, data/spinel). Where two modules carry the same end member, this module asserts that
their Gibbs coefficients agree to the last digit, so a drift in one of them fails the build.
"""
import importlib.util
import math
from pathlib import Path

D = Path(__file__).resolve().parents[1]
T0 = 298.15


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, D / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_lp = _load("s5s_lime_periclase", "cao-mgo/lime_periclase.py")
_lw = _load("s5s_lime_wustite", "cao-feo/lime_wustite.py")
_mw = _load("s5s_mw", "magnesiowustite/magnesiowustite.py")
_ma = _load("s5s_mgo_al2o3", "mgo-al2o3/build_dat.py")
_fa = _load("s5s_feo_al2o3", "feo-al2o3/build_dat.py")
_sp = _load("s5s_spinel", "spinel/endmembers.py")
_ca = _load("s5s_cao_al2o3", "cao-al2o3/build_dat.py")
_cs = _load("s5s_cao_sio2", "cao-sio2/build_dat.py")
_sil = _load("s5s_ca_silicates", "cao-sio2/silicates.py")
_as = _load("s5s_al2o3_sio2", "al2o3-sio2/build_dat.py")
_cas = _load("s5s_cas", "cao-al2o3-sio2/build_dat.py")
_iron = _load("s5s_iron", "cao-feo/iron.py")
_cef = _load("s5s_cef", "olivine-opx-cpx/build_dat.py")
_mas = _load("s5s_mas", "mgo-al2o3-sio2/compounds.py")
_cma = _load("s5s_cma", "cao-mgo-al2o3/compounds.py")
_cms = _load("s5s_cms", "cao-feo-mgo-sio2/ca_mg_silicates.py")
_mel = _load("s5s_melilite", "slag5/melilite.py")


def _same(*vs):
    for v in vs[1:]:
        assert len(v) >= 6 and all(a == b for a, b in zip(vs[0][:6], v[:6])), (vs[0], v)
    return list(vs[0][:6])


def _fmt(x):
    return f"{x:.12E}"


# ---------------------------------------------------------------- rock salt and spinel species
_fa_sp = {ph: {s: c for s, _, c in v} for ph, v in _fa.species().items()}
_ma_sp = _ma.species_coeffs()

HALITE = {
    "AL2_3O": (dict(AL=2.0 / 3.0, O=1.0), _same(_ma_sp["AL2_3O"], _fa_sp["WUSTITE"]["AL2_3O"])),
    "CAO": (dict(CA=1.0, O=1.0), _same(_lp.coeffs("CAO"), _lw.coeffs("CAO"))),
    "FEO": (dict(FE=1.0, O=1.0), _same(_lw.coeffs("FEO"), _mw.coeffs("FEO"), _fa_sp["WUSTITE"]["FEO"])),
    "MGO": (dict(MG=1.0, O=1.0), _same(_lp.coeffs("MGO"), _mw.coeffs("MGO"), _ma_sp["MGO"])),
}


def halite_terms():
    """[(species i, species j, [[a, b] per Redlich-Kister order]]); i < j alphabetically, the
    order every binary module writes its odd terms in."""
    a0, b0, a1 = _lp.L
    (c0a, c0b), (c1a, c1b) = _lw.L
    out = [("AL2_3O", "FEO", [list(_fa.WUSTITE_FE_AL_L)]),
           ("AL2_3O", "MGO", [[_ma.ASSESSED["l_per"], 0.0]]),
           ("CAO", "FEO", [[c0a, c0b], [c1a, c1b]]),
           ("CAO", "MGO", [[a0, b0], [a1, 0.0]]),
           ("FEO", "MGO", [[_mw.L0, 0.0], [_mw.L1, 0.0]])]
    return [(i, j, [o for o in orders]) for i, j, orders in out if any(any(o) for o in orders)]


SPINEL = {
    "AL8_3O4": (dict(AL=8.0 / 3.0, O=4.0), _same(_ma_sp["AL8_3O4"], _fa_sp["SPINEL"]["AL8_3O4"])),
    "FEAL2O4": (dict(FE=1.0, AL=2.0, O=4.0), _same(_fa_sp["SPINEL"]["FEAL2O4"])),
    "MG4O4": (dict(MG=4.0, O=4.0), _same(_ma_sp["MG4O4"])),
    "MGAL2O4": (dict(MG=1.0, AL=2.0, O=4.0), _same(_ma_sp["MGAL2O4"])),
}


def spinel_terms():
    out = [("AL8_3O4", "FEAL2O4", [list(_fa.SPINEL_FE_DEFECT_L)]),
           ("AL8_3O4", "MGAL2O4", [[_ma.ASSESSED["l_sp_a"], _ma.ASSESSED["l_sp_b"]]])]
    return [t for t in out if any(any(o) for o in t[2])]


CORUNDUM = {
    "ALO1.5": (dict(AL=1.0, O=1.5), _same(_fa_sp["CORUNDUM"]["ALO1.5"])),
    "FEO": (dict(FE=1.0, O=1.0), _same(_fa_sp["CORUNDUM"]["FEO"])),
}


def corundum_terms():
    return [("ALO1.5", "FEO", [list(_fa.CORUNDUM_L)])] if any(_fa.CORUNDUM_L) else []


def rkmp_block(name, species, terms, elements):
    names = sorted(species)
    at = {n: k + 1 for k, n in enumerate(names)}
    L = [f" {name}", " RKMP"]
    for n in names:
        st, g = species[n]
        if isinstance(g, dict) or isinstance(g[0], tuple):
            eq, k, rows = _gibbs_rows(g)    # a compound's data, as compound_block writes it
        else:
            eq, k, rows = 1, 1, ["  6000.0000   " + "   ".join(_fmt(v) for v in g)]
        L += [f" {n}", f"   {eq}   {k}   " + "   ".join(f"{st.get(e, 0.0):.15f}" for e in elements)] + rows
    for i, j, orders in terms:
        assert at[i] < at[j]
        L += ["   2", f"   {at[i]}   {at[j]}   {len(orders)}"]
        L += ["  " + "   ".join(_fmt(v) for v in (o[0], o[1], 0, 0, 0, 0)) for o in orders]
    L.append("   0")
    return L


# ---------------------------------------------------------------- stoichiometric compounds
def _coeffs_sqrt(cf):
    """Seven coefficients [A..F, T^0.5] for Cp = a + bT + c/T^2 + d/sqrt(T)."""
    A, B, C, Dd, E, F = _cs.solid_gibbs_coeffs(cf["dHf"], cf["S298"], cf["a"], cf["b"], cf["c"])
    d = cf.get("d", 0.0)
    return [A - 2.0 * d * math.sqrt(T0), B - 2.0 * d / math.sqrt(T0), C, Dd, E, F, 4.0 * d]


def _ivs(cf):
    return cf if isinstance(cf, list) else [(6000.0, cf)]


_SI = _cs.OXIDES["SiO2"]
_AS = {k: v for k, v in _as.SOLIDS.items()}
_CAS = _cas.SOLIDS
assert _CAS["Al6Si2O13"][3] == dict(_AS["Al6Si2O13"][2], d=_AS["Al6Si2O13"][2]["d"])

# name: (element amounts, Haas-Fisher dict or [(T_upper, dict)])
COMPOUNDS = {
    "CRISTOBALITE": (dict(SI=1.0, O=2.0), dict(dHf=_SI["dHf"], S298=_SI["S298"], a=_SI["a"], b=_SI["b"],
                                                c=_SI["c"], d=0.0)),
    "WOLLASTONITE": (dict(CA=1.0, SI=1.0, O=3.0), _sil.intervals("CaSiO3")),
    "RANKINITE": (dict(CA=3.0, SI=2.0, O=7.0), _sil.intervals("Ca3Si2O7")),
    "LARNITE": (dict(CA=2.0, SI=1.0, O=4.0), _sil.intervals("Ca2SiO4")),
    "HATRURITE": (dict(CA=3.0, SI=1.0, O=5.0), _sil.intervals("Ca3SiO5")),
    "C3A": (dict(CA=3.0, AL=2.0, O=6.0), _ca.SOLIDS["Ca3Al2O6"][2]),
    "CA": (dict(CA=1.0, AL=2.0, O=4.0), _ca.SOLIDS["CaAl2O4"][2]),
    "CA2": (dict(CA=1.0, AL=4.0, O=7.0), _ca.SOLIDS["CaAl4O7"][2]),
    "CA6": (dict(CA=1.0, AL=12.0, O=19.0), _ca.SOLIDS["CaAl12O19"][2]),
    "MULLITE": (dict(AL=6.0, SI=2.0, O=13.0), _AS["Al6Si2O13"][2]),
    "GEHLENITE": (dict(CA=2.0, AL=2.0, SI=1.0, O=7.0), _CAS["Ca2Al2SiO7"][3]),
    "ANORTHITE": (dict(CA=1.0, AL=2.0, SI=2.0, O=8.0), _CAS["CaAl2Si2O8"][3]),
}
COMPOUNDS.update({nm: (dict(CA=float(ca), MG=float(mg), SI=float(si), O=float(ca + mg + 2 * si)),
                        _cms.INTERVALS[f]) for f, (nm, ca, mg, si) in _cms.PHASES.items()})
COMPOUNDS.update(_mas.COMPOUNDS)
COMPOUNDS.update(_cma.COMPOUNDS)


def _gibbs_rows(cf):
    """(equation type, intervals, lines) of a Haas-Fisher dict or [(T_upper, dict)]: one row of
    six coefficients per interval, and with type 4 the T^0.5 term under each."""
    ivs = [(t, _coeffs_sqrt(c)) for t, c in _ivs(cf)]
    eq = 4 if any(c[6] for _, c in ivs) else 1
    rows = []
    for t, c in ivs:
        rows.append(f"  {t:.4f}   " + "   ".join(_fmt(v) for v in c[:6]))
        if eq == 4:
            rows.append(f"   1   {_fmt(c[6])}   5.000000000000E-01")
    return eq, len(ivs), rows


def compound_block(name, st, cf, elements):
    eq, n, rows = _gibbs_rows(cf)
    return [f" {name}", f"   {eq}   {n}   " + "   ".join(f"{st.get(e, 0.0):.6f}" for e in elements)] + rows


# Melilite (MELILITE_RULE.md): gehlenite and akermanite with their compound data, mixing on one site,
# enthalpy terms from melilite.py (Charlu, Newton & Kleppa 1981).
MELILITE_FROM = {"CA2AL2SIO7": "GEHLENITE", "CA2MGSI2O7": "AKERMANITE"}
MELILITE = {sp: COMPOUNDS[c] for sp, c in MELILITE_FROM.items()}


def melilite_terms():
    return [("CA2AL2SIO7", "CA2MGSI2O7", _mel.L)]


def solution_blocks(elements):
    """[(name, n_species, lines)] of every solid solution, in file order."""
    out = [("HALITE", len(HALITE), rkmp_block("HALITE", HALITE, halite_terms(), elements)),
           ("SPINEL", len(SPINEL), rkmp_block("SPINEL", SPINEL, spinel_terms(), elements)),
           ("CORUNDUM", len(CORUNDUM), rkmp_block("CORUNDUM", CORUNDUM, corundum_terms(), elements)),
           ("MELILITE", len(MELILITE), rkmp_block("MELILITE", MELILITE, melilite_terms(), elements))]
    cef = _cef.phase_blocks(elements)
    # olivine (2 end members), orthopyroxene (4), clinopyroxene (2), as the CEF file lists them
    starts = [k for k, l in enumerate(cef) if l.strip() == "SUBL"]
    bounds = [s - 1 for s in starts] + [len(cef)]
    for (name, n), a, b in zip((("OLIVINE", 2), ("ORTHOPYROXENE", 4), ("CLINOPYROXENE", 2)),
                               bounds[:-1], bounds[1:]):
        assert cef[a].strip() == name, cef[a]
        out.append((name, n, cef[a:b]))
    return out


def compound_lines(elements, air=False):
    """With `air`, Ca12Al14O33 joins the compounds (cao-mgo-al2o3/compounds.py, AIR)."""
    comps = {k: v for k, v in dict(COMPOUNDS, **(_cma.AIR if air else {})).items()
             if k not in MELILITE_FROM.values()}
    lines = []
    for name, (st, cf) in comps.items():
        lines += compound_block(name, st, cf, elements)
    lines += _iron.stoich_blocks(elements)
    return lines, len(comps) + len(_iron.PHASES)
