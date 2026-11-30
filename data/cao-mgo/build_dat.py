"""CaO-MgO v0.1: the MQMQA liquid and the lime-periclase solid solution.

Every Gibbs function is imported from the module that ships it: the CaO liquid and lime from
data/cao-sio2, the MgO liquid (with its assessed heat capacity) and periclase from data/mgo-sio2
through data/mgo-al2o3. The solid's L0 and L1 are assessed on Doman's subsolidus gap
(lime_periclase.py), then the liquid's Ca-Mg terms on Doman's liquidus and eutectic with the
solid fixed (assessment/assess.py). The shipped CaO-FeO-MgO-SiO2 liquid carries its own CaO-MgO
interaction (CMS_TERNARY there, assessed on Bowen's 1914 diopside-forsterite-silica liquidus);
predicted with it, Doman's eutectic comes out 53 K low (PROVENANCE.md), so this edge does not
use it.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))

from mqmqa import dbbuild                                        # noqa: E402
from mqmqa.dbbuild import BinaryExcess, Component, ExcessTerm, SystemSpec  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_CS = _load("cm_cao_sio2", HERE.parent / "cao-sio2" / "build_dat.py")
_MA = _load("cm_mgo_al2o3", HERE.parent / "mgo-al2o3" / "build_dat.py")
lp = _load("cm_lime_periclase", HERE / "lime_periclase.py")

_OX = _CS.OXIDES["CaO"]
assert not _CS.CAO_LIQ_BETA, "a CaO(l) correction would need a second interval here"
CAO = Component(
    name="CaO", cation="Ca", charge=2.0, n_cation=1.0, n_oxygen=1.0,
    dHf=_OX["dHf"], S298=_OX["S298"], a=_OX["a"], b=_OX["b"], c=_OX["c"],
    Tm=_OX["Tm"], dHfus=_OX["dHfus"], source="data/cao-sio2/build_dat.py OXIDES['CaO']")
MGO = _MA.MGO

# the CaO-MgO interaction the CaO-FeO-MgO-SiO2 liquid carried until 2026-11-26 (assessed there on
# Bowen's 1914 liquidus), (a, b) J: the baseline prediction only
QUATERNARY_CAMG = (11522.639412785236, 0.0)
# Assessed liquid (assessment/assess.py): (p, q, a, b) for (a + b T) chi_Ca^p chi_Mg^q on (Ca,Mg/O,O)
ASSESSED_EXCESS = [(0, 0, 51495.9453, 0.0), (1, 0, -36825.9027, 0.0)]
OUT = HERE / "CaO-MgO.dat"


def liquid_terms(terms=None):
    return [ExcessTerm(a=a, b=b, p=p, q=q) for p, q, a, b in (terms or ASSESSED_EXCESS) if a or b]


def build(solid=None, out=None, liquid=None):
    spec = SystemSpec("CaO-MgO", [CAO, MGO], [BinaryExcess("CaO", "MgO", liquid_terms(liquid))],
                      version="v0.1", provenance="Doman et al. 1963; see data/cao-mgo/PROVENANCE.md")
    lines = dbbuild.write_dat(spec).splitlines()
    head = lines[1].split()
    els = lines[2].split()
    assert [e.upper() for e in els] == ["CA", "MG", "O"], els
    # one more solution phase (the RKMP solid, two species)
    lines[1] = f"    {head[0]}    2    {head[2]}    2    0"
    lines += lp.rkmp_block([e.upper() for e in els], params=solid)
    path = out or OUT
    Path(path).write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


if __name__ == "__main__":
    print("wrote", build())
