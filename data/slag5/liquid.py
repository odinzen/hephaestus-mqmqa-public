"""The CaO-FeO-MgO-AlO1.5-SiO2 oxide liquid (iron saturated, Fe2+ only), assembled from the shipped
binaries and the assessed ternary terms, for any subset of the five oxides.

Nothing is fitted or copied here. Every end member comes from the module that ships it and every
binary excess from its own builder, in that builder's (first, second) order, so each binary face of
an assembled liquid is the shipped binary liquid exactly (tests/test_slag5_liquid.py). The ternary
terms (Poschmann Eq. 25-26, r = 1) come from the ternary builders: FeO-MgO-SiO2, CaO-MgO-SiO2 and
CaO-FeO-SiO2 (through CaO-FeO-MgO-SiO2), CaO-Al2O3-SiO2, and the new aluminium ternaries in
TERNARY_NEW.

One set of oxide pairs (Michael, 2026-11-26: "Yes, one set"), the same ones the CaO-FeO-MgO-SiO2
and CaO-Al2O3-SiO2 files now use (data/slag5/PROVENANCE.md):
  - CaO-FeO: data/cao-feo (assessed); until 2026-11-26 the quaternary wrote this edge ideal.
  - CaO-MgO: data/cao-mgo (assessed on Doman et al. 1963); until 2026-11-26 the quaternary carried
    an interaction fitted to Bowen's CaO-MgO-SiO2 liquidus instead.
  - CaO-AlO1.5: data/cao-al2o3 (dry v0.2); CaO-Al2O3-SiO2 v0.3 wrote the v0.1 terms.
  - FeO-MgO: the interaction assessed with FeO-MgO-SiO2.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D.parent / "python"))

from mqmqa import dbbuild                                              # noqa: E402
from mqmqa.dbbuild import BinaryExcess, Component, ExcessTerm, SystemSpec  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, D / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_cs = _load("s5_cao_sio2", "cao-sio2/build_dat.py")
_fs = _load("s5_feo_sio2", "feo-sio2/build_dat.py")
_ms = _load("s5_mgo_sio2", "mgo-sio2/build_dat.py")
_ca = _load("s5_cao_al2o3", "cao-al2o3/build_dat.py")
_ma = _load("s5_mgo_al2o3", "mgo-al2o3/build_dat.py")
_fa = _load("s5_feo_al2o3", "feo-al2o3/build_dat.py")
_as = _load("s5_al2o3_sio2", "al2o3-sio2/build_dat.py")
_cf = _load("s5_cao_feo", "cao-feo/build_dat.py")
_cm = _load("s5_cao_mgo", "cao-mgo/build_dat.py")
_fms = _load("s5_fms", "feo-mgo-sio2/build_dat.py")
_cfms = _load("s5_cfms", "cao-feo-mgo-sio2/build_dat.py")
_cas = _load("s5_cas", "cao-al2o3-sio2/build_dat.py")


def _component(name, cation, charge, n_o, ox, src, **kw):
    return Component(name=name, cation=cation, charge=charge, n_cation=1.0, n_oxygen=n_o,
                     dHf=ox["dHf"], S298=ox["S298"], a=ox["a"], b=ox["b"], c=ox["c"],
                     Tm=ox["Tm"], dHfus=ox["dHfus"], source=src, **kw)


assert not _cs.CAO_LIQ_BETA
CAO = _component("CaO", "Ca", 2.0, 1.0, _cs.OXIDES["CaO"], _cs.OXIDES["CaO"].get("source", "data/cao-sio2"))
FEO = _component("FeO", "Fe", 2.0, 1.0, _fs.OXIDES["FeO"], "data/feo-sio2 OXIDES['FeO'] + FEO_LIQ_BETA",
                 liq_beta=_fs.FEO_LIQ_BETA)
MGO = _ma.MGO
ALO15 = _ca.ALO15
_SI = _cs.OXIDES["SiO2"]
SIO2 = _component("SiO2", "Si", 4.0, 2.0, _SI, "data/cao-sio2 OXIDES['SiO2']",
                  dHf_ref=_SI.get("dHf_ref"), S298_ref=_SI.get("S298_ref"))
# every binary builder must carry this same SiO2
for _m in (_fs, _ms):
    _o = _m.OXIDES["SiO2"]
    assert all(_o[k] == _SI[k] for k in ("dHf", "S298", "a", "b", "c", "Tm", "dHfus")), _m
ALL = {"CaO": CAO, "FeO": FEO, "MgO": MGO, "AlO1.5": ALO15, "SiO2": SIO2}
ORDER = ["CaO", "FeO", "MgO", "AlO1.5", "SiO2"]


def _pq(terms):
    out = []
    for t in terms:
        p, q, a, b = t[:4]
        assert len(t) < 5 or not t[4], "an excess heat capacity term cannot be written by dbbuild"
        out.append(ExcessTerm(a=a, b=b, p=p, q=q))
    return out


def binary_terms():
    """{(first, second): [ExcessTerm]} in each source builder's own orientation."""
    return {
        ("CaO", "SiO2"): [ExcessTerm(a=a, b=b, p=0, q=q) for q, a, b in _cs.ASSESSED_EXCESS],
        ("FeO", "SiO2"): _pq(_fs.ASSESSED_EXCESS),
        ("MgO", "SiO2"): _pq(_ms.assessed_terms()),
        ("CaO", "AlO1.5"): _ca.assessed_terms(),
        ("MgO", "AlO1.5"): _ma.liquid_terms(),
        ("FeO", "AlO1.5"): _fa.assessed_terms(),
        ("SiO2", "AlO1.5"): _as.assessed_terms(),
        ("CaO", "FeO"): _pq(_cf.ASSESSED_EXCESS),
        ("CaO", "MgO"): _cm.liquid_terms(),
        ("FeO", "MgO"): [ExcessTerm(a=_fms.TERNARY_EXCESS[2])] if _fms.TERNARY_EXCESS[2] else [],
    }


def quad_z():
    z = {}
    zms = _ms.mgsi_mixed_z()
    if zms is not None:
        z[("MgO", "SiO2")] = zms
    zma = _ma.mgal_mixed_z(_ma.p_sro(None)) if _ma.p_sro(None) is not None else None
    if zma is not None:
        z[("MgO", "AlO1.5")] = zma
    zcs = _cs.casi_mixed_z()
    if zcs is not None:
        z[("CaO", "SiO2")] = zcs
    return z


# New ternary terms of the aluminium ternaries: {(first, second): [(a, b, additional)]} on the
# binary (first, second) as oriented in binary_terms(). Assessed in data/slag5/assessment.
# The aluminium ternaries with no shipped file of their own, J (Poschmann r = 1):
#   MgO-Al2O3-SiO2, Mg-Si with Al: fitted to Keith & Schairer's three invariants with compositions,
#     sapphirine's entropy re-derived at each trial (data/mgo-al2o3-sio2/assessment, RULE.md);
#   CaO-MgO-Al2O3: by rule 2 of data/cao-mgo-al2o3/assessment/RULE.md (fit.py), on de Aza et al.
#     1999 and Lee et al. 2023 with Ca3MgAl4O10 in the solids, all three terms kept by the greedy
#     selection (run on Sol 2026-11-28). Quench runs held out in both;
#   CaO-FeO-Al2O3: by rule 2 of data/cao-feo-al2o3/assessment/RULE.md (fit.py --rule2), on
#     Taniguchi et al. 1997's FeO activities with the face kept in one liquid; Eissa et al. 1996
#     reported, not fitted (2026-12-02).
TERNARY_NEW = {("MgO", "SiO2"): [(-95157.7, 0.0, "AlO1.5")],
               ("CaO", "MgO"): [(-269723.9, 0.0, "AlO1.5")],
               ("CaO", "AlO1.5"): [(146136.3, 0.0, "MgO")],
               ("MgO", "AlO1.5"): [(-39743.9, 0.0, "CaO")],
               ("CaO", "FeO"): [(-16000.0, 0.0, "AlO1.5")],
               ("FeO", "AlO1.5"): [(92000.0, 0.0, "CaO")]}


def ternary_terms():
    """{(first, second): [ExcessTerm with add_cat]} from the ternary builders and TERNARY_NEW."""
    t_fesi_mg, t_mgsi_fe, _ = _fms.TERNARY_EXCESS
    (casi_mg, _), (mgsi_ca, _) = _cfms.CMS_TERNARY
    cafe_si, casi_fe, fesi_ca = _cfms.CFS_TERNARY
    cas = _cas.TERNARY
    raw = {("FeO", "SiO2"): [(t_fesi_mg, 0.0, "MgO"), (*fesi_ca, "CaO")],
           ("MgO", "SiO2"): [(t_mgsi_fe, 0.0, "FeO"), (mgsi_ca, 0.0, "CaO")],
           ("CaO", "SiO2"): [(casi_mg, 0.0, "MgO"), (cas["casi_al"], 0.0, "AlO1.5"), (*casi_fe, "FeO")],
           ("SiO2", "AlO1.5"): [(cas["alsi_ca"], 0.0, "CaO")],
           ("CaO", "AlO1.5"): [(cas["caal_si"], 0.0, "SiO2")],
           ("CaO", "FeO"): [(*cafe_si, "SiO2")]}
    for k, v in TERNARY_NEW.items():
        raw.setdefault(k, []).extend(v)
    return {k: [ExcessTerm(a=a, b=b, add_cat=c, r=1) for a, b, c in v if a or b] for k, v in raw.items()}


def spec(oxides, si_group=2, ternary=True, new=None):
    """SystemSpec of the liquid with these oxides (ORDER is kept). si_group 2 puts SiO2 in its own
    chemical group, as every shipped silicate file now does; 1 puts every cation in one."""
    names = [o for o in ORDER if o in oxides]
    assert len(names) == len(set(oxides)), oxides
    comps = []
    for n in names:
        c = ALL[n]
        if n == "SiO2":
            c = Component(**{**c.__dict__, "group": si_group})
        comps.append(c)
    tern = ternary_terms() if ternary else {}
    if new:
        # a trial term replaces the stored one on the same pair and additional cation, so the fit
        # tools can rerun a fit (a value of 0 gives the prediction without it)
        for k, v in new.items():
            adds = {c for _, _, c in v}
            tern[k] = [t for t in tern.get(k, []) if t.add_cat not in adds]
            tern[k].extend(ExcessTerm(a=a, b=b, add_cat=c, r=1) for a, b, c in v if a or b)
    bins = []
    for (f, s), terms in binary_terms().items():
        if f in names and s in names:
            extra = [t for t in tern.get((f, s), []) if t.add_cat in names]
            if terms or extra:
                bins.append(BinaryExcess(f, s, list(terms) + extra))
    qz = {k: v for k, v in quad_z().items() if k[0] in names and k[1] in names}
    name = "-".join(names)
    if len(name) + len("-LIQUID") > 24:     # a ChemSage name field holds 24 characters
        name = "Slag"
    return SystemSpec(name, comps, bins, version="v0.1", quad_z=qz,
                      provenance="data/slag5/PROVENANCE.md")


def write(oxides, out, **kw):
    text = dbbuild.write_dat(spec(oxides, **kw))
    Path(out).write_text(text, encoding="ascii")
    return out
