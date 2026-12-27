"""The five-oxide file's solids are the shipped ones: every compound equals the file it comes
from, and each solid solution equals the shipped binary on that binary's species."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import mqmqa

D = ROOT / "data"
S5 = D / "slag5" / "CaO-FeO-MgO-Al2O3-SiO2.dat"
CAS = D / "cao-al2o3-sio2" / "CaO-Al2O3-SiO2.dat"
QUAT = D / "cao-feo-mgo-sio2" / "CaO-FeO-MgO-SiO2-combined.dat"
TEMPS = (800.0, 1300.0, 1800.0, 2200.0)

COMPOUNDS = [("C3A", CAS, "CA3AL2O6"), ("CA", CAS, "CAAL2O4"), ("CA2", CAS, "CAAL4O7"),
             ("CA6", CAS, "CAAL12O19"), ("MULLITE", CAS, "AL6SI2O13"),
             ("ANORTHITE", CAS, "CAAL2SI2O8"), ("CRISTOBALITE", QUAT, "CRISTOBALITE"),
             ("WOLLASTONITE", QUAT, "WOLLASTONITE"), ("RANKINITE", QUAT, "RANKINITE"),
             ("LARNITE", QUAT, "LARNITE"), ("HATRURITE", QUAT, "HATRURITE"),
             ("MERWINITE", QUAT, "MERWINITE"),
             ("MONTICELLITE", QUAT, "MONTICELLITE")]

# (five-oxide phase, shipped file, its phase, {five-oxide species: shipped species})
SOLUTIONS = [
    ("HALITE", D / "cao-mgo" / "CaO-MgO.dat", "LIME_PERICLASE", {"CAO": "CAO", "MGO": "MGO"}),
    ("HALITE", D / "mgo-al2o3" / "MgO-Al2O3.dat", "PERICLASE", {"AL2_3O": "AL2_3O", "MGO": "MGO"}),
    ("HALITE", D / "feo-al2o3" / "FeO-Al2O3.dat", "WUSTITE", {"AL2_3O": "AL2_3O", "FEO": "FEO"}),
    ("HALITE", D / "cao-feo" / "CaO-FeO.dat", "LIME_WUSTITE", {"CAO": "CA", "FEO": "FE"}),
    ("SPINEL", D / "mgo-al2o3" / "MgO-Al2O3.dat", "SPINEL",
     {"AL8_3O4": "AL8_3O4", "MG4O4": "MG4O4", "MGAL2O4": "MGAL2O4"}),
    ("SPINEL", D / "feo-al2o3" / "FeO-Al2O3.dat", "SPINEL", {"AL8_3O4": "AL8_3O4", "FEAL2O4": "FEAL2O4"}),
    ("CORUNDUM", D / "feo-al2o3" / "FeO-Al2O3.dat", "CORUNDUM", {"ALO1.5": "ALO1.5", "FEO": "FEO"}),
]


@pytest.fixture(scope="module")
def dbs():
    paths = {S5, CAS, QUAT} | {s[1] for s in SOLUTIONS}
    return {p: mqmqa.Database.read(str(p)) for p in paths}


@pytest.mark.parametrize("name,path,ref", COMPOUNDS, ids=[c[0] for c in COMPOUNDS])
def test_compound_equals_its_source(dbs, name, path, ref):
    s5, db = dbs[S5], dbs[path]
    for T in TEMPS:
        assert s5.stoich_gibbs(s5.stoich.index(name), T) == pytest.approx(
            db.stoich_gibbs(db.stoich.index(ref), T), abs=1e-3), (name, T)


def _y(db, phase, fractions):
    """Site fractions in the file's constituent order, every sublattice; a one-constituent
    sublattice (the anion) is filled."""
    out = []
    for sub in db.cef_sublattices(db.phase_index(phase)):
        c = sub["constituents"]
        out += [1.0] if len(c) == 1 else [fractions.get(k, 0.0) for k in c]
    return out


@pytest.mark.parametrize("phase,path,ref,species", SOLUTIONS, ids=[f"{s[0]}:{s[2]}:{s[1].stem}" for s in SOLUTIONS])
def test_solution_equals_the_shipped_binary(dbs, phase, path, ref, species):
    s5, db = dbs[S5], dbs[path]
    names = list(species)
    for w in (0.0, 0.3, 0.7, 1.0):
        # the first two species carry the composition, any third a fixed 0.1
        f = {names[0]: (1.0 - w) * (0.9 if len(names) > 2 else 1.0),
             names[1]: w * (0.9 if len(names) > 2 else 1.0)}
        if len(names) > 2:
            f[names[2]] = 0.1
        for T in (1300.0, 2200.0):
            g5 = s5.cef_gibbs(s5.phase_index(phase), _y(s5, phase, f), T, per_mole_atoms=False)
            gr = db.cef_gibbs(db.phase_index(ref), _y(db, ref, {species[k]: v for k, v in f.items()}), T,
                              per_mole_atoms=False)
            assert g5 == pytest.approx(gr, abs=1e-2), (phase, ref, w, T, g5 - gr)


@pytest.mark.parametrize("path,ref,x", [(CAS, "CA2AL2SIO7", [1.0, 0.0]), (QUAT, "AKERMANITE", [0.0, 1.0])])
def test_melilite_end_members_equal_their_sources(dbs, path, ref, x):
    s5, db = dbs[S5], dbs[path]
    for T in TEMPS:
        assert s5.cef_gibbs(s5.phase_index("MELILITE"), x, T, per_mole_atoms=False) == pytest.approx(
            db.stoich_gibbs(db.stoich.index(ref), T), abs=1e-3), (ref, T)


def test_melilite_mixing_is_the_charlu_fit(dbs):
    """Ideal mixing plus the Redlich-Kister terms fitted in data/slag5/melilite.py."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("melilite", D / "slag5" / "melilite.py")
    mel = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mel)
    (l0, _), (l1, _) = mel.L
    s5 = dbs[S5]
    ph = s5.phase_index("MELILITE")
    R = s5.gas_constant
    for T in TEMPS:
        g_ge, g_ak = (s5.cef_gibbs(ph, y, T, per_mole_atoms=False) for y in ([1.0, 0.0], [0.0, 1.0]))
        for x in (0.25, 0.5, 0.75):
            mix = s5.cef_gibbs(ph, [x, 1 - x], T, per_mole_atoms=False) - x * g_ge - (1 - x) * g_ak
            expect = R * T * (x * math.log(x) + (1 - x) * math.log(1 - x)) + x * (1 - x) * (l0 + l1 * (2 * x - 1))
            assert mix == pytest.approx(expect, abs=1e-2), (T, x, mix - expect)
