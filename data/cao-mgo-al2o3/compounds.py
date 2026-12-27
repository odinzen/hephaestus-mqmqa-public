"""CaO-MgO-Al2O3 solids that no binary file carries.

Ca3MgAl4O10 (C3MA2; Welch 1961, primary field by Majumdar 1964, drawn stable by de Aza et al.
1999) holds exactly the oxides of Ca3Al2O6 + MgAl2O4, so it is put on the shipped tricalcium
aluminate and spinel with a reaction enthalpy and zero reaction heat capacity and entropy. Its
three invariant points (Majumdar, quoted in de Aza Table VI) span 1344-1350 C, too narrow to set
an entropy. The enthalpy is fitted (assessment/RULE.md, rule 2). Glushko's tables, as Shornikov
2011 prints them, give the reaction -13.5 kJ at 1960 K, a check, not a fit target.

Ca12Al14O33 (C12A7) forms only with absorbed water, so the dry files leave it out
(data/cao-al2o3/build_dat.py). De Aza, Majumdar and Rankin & Merwin all worked in air, where it is
stable, so their runs are computed with AIR added. It is Coughlin's enthalpy and Bonnickson's heat
content (data/cao-al2o3) shifted by one constant, which makes it melt congruently at 1728 K
(Rankin & Wright 1915) on the shipped dry CaO-AlO1.5 liquid; nothing ternary sets it.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_ca = _load("cma_cao_al2o3", HERE.parent / "cao-al2o3" / "build_dat.py")
_sp = _load("cma_spinel", HERE.parent / "spinel" / "endmembers.py")

# J per Ca3MgAl4O10 from Ca3Al2O6 + MgAl2O4, set by the rule-2 fit (assessment/fit.py, run on Sol
# 2026-11-28; scripts/sol_slag)
C3MA2_DH = -34.5
# J per Ca12Al14O33 on Coughlin's measured value, set by C12A7_TM on the dry edge (fit.py --c12a7)
C12A7_DH_SHIFT = 20997.65
C12A7_TM = 1728.15


def c3ma2(dh=None):
    parts = (dict(_ca.SOLIDS["Ca3Al2O6"][2]), dict(_sp.ENDMEMBERS["spinel"]))
    out = {k: sum(p.get(k, 0.0) for p in parts) for k in ("dHf", "S298", "a", "b", "c", "d")}
    out["dHf"] += C3MA2_DH if dh is None else dh
    return out


def c12a7(shift=None):
    cf = dict(_ca._sil.fit(_ca.TABLES["Ca12Al14O33"]))
    cf.setdefault("d", 0.0)
    cf["dHf"] += C12A7_DH_SHIFT if shift is None else shift
    return cf


# name: (element amounts, Haas-Fisher dict), the layout of data/slag5/solids.py COMPOUNDS
COMPOUNDS = {"C3MA2": (dict(CA=3.0, MG=1.0, AL=4.0, O=10.0), c3ma2())}
AIR = {"C12A7": (dict(CA=12.0, AL=14.0, O=33.0), c12a7())}
