"""The five-oxide liquid (data/slag5) on one set of oxide pairs: each binary edge, the
FeO-MgO-SiO2 and CaO-Al2O3-SiO2 faces and the CaO-FeO-MgO-SiO2 interior equal the shipped files."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import mqmqa
import mqmqa._abi as ab
from mqmqa import gem

CAT = {"CaO": "CA", "FeO": "FE", "MgO": "MG", "AlO1.5": "AL", "SiO2": "SI"}
NO = {"CaO": 1.0, "FeO": 1.0, "MgO": 1.0, "AlO1.5": 1.5, "SiO2": 2.0}
D = ROOT / "data"
BINARIES = {("CaO", "SiO2"): "cao-sio2/CaO-SiO2-liquid.dat", ("FeO", "SiO2"): "feo-sio2/FeO-SiO2-liquid.dat",
            ("MgO", "SiO2"): "mgo-sio2/MgO-SiO2-liquid.dat", ("CaO", "AlO1.5"): "cao-al2o3/CaO-Al2O3.dat",
            ("MgO", "AlO1.5"): "mgo-al2o3/MgO-Al2O3.dat", ("FeO", "AlO1.5"): "feo-al2o3/FeO-Al2O3.dat",
            ("SiO2", "AlO1.5"): "al2o3-sio2/Al2O3-SiO2.dat", ("CaO", "FeO"): "cao-feo/CaO-FeO.dat",
            ("CaO", "MgO"): "cao-mgo/CaO-MgO.dat", ("FeO", "MgO"): "feo-mgo-sio2/FeO-MgO-SiO2-liquid.dat"}
FACES = {"feo-mgo-sio2/FeO-MgO-SiO2-liquid.dat": {"FeO": 0.3, "MgO": 0.3, "SiO2": 0.4},
         "cao-al2o3-sio2/CaO-Al2O3-SiO2.dat": {"CaO": 0.4, "AlO1.5": 0.25, "SiO2": 0.35},
         "cao-feo-mgo-sio2/CaO-FeO-MgO-SiO2-liquid.dat": {"CaO": 0.25, "FeO": 0.15, "MgO": 0.2, "SiO2": 0.4}}


def _load(rel, name):
    s = importlib.util.spec_from_file_location(name, D / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def five(tmp_path_factory):
    sys.path.insert(0, str(D / "slag5"))
    liquid = _load("slag5/liquid.py", "slag5_liquid_t")
    path = tmp_path_factory.mktemp("s5") / "five_liquid.dat"
    liquid.write(liquid.ORDER, path)
    return mqmqa.Database.read(str(path))


def _g_liquid(db, x):
    """Molar G of the liquid alone (everything else suspended) at cation fractions x."""
    liq = [p for p in db.phase_names if "LIQ" in p.upper()]
    sus = [p for p in db.phase_names if p not in liq]
    sus += [ab._ffi.string(ab._lib.mqmqa_db_stoich_name(db._db, j)).decode()
            for j in range(ab._lib.mqmqa_db_num_stoich(db._db))]
    el = {CAT[o]: v for o, v in x.items()}
    el["O"] = sum(NO[o] * v for o, v in x.items())
    return gem.equilibrium(db, 1900.0, el, suspend=sus).G


@pytest.mark.parametrize("pair", list(BINARIES), ids=lambda p: "-".join(p))
def test_binary_edges_equal_the_shipped_files(five, pair):
    ref = mqmqa.Database.read(str(D / BINARIES[pair]))
    a, b = pair
    for x in (0.3, 0.7):
        comp = {a: 1.0 - x, b: x}
        assert _g_liquid(five, comp) == pytest.approx(_g_liquid(ref, comp), abs=1e-3), (pair, x)


@pytest.mark.parametrize("rel", list(FACES), ids=lambda r: r.split("/")[0])
def test_ternary_and_quaternary_faces_equal_the_shipped_files(five, rel):
    ref = mqmqa.Database.read(str(D / rel))
    assert _g_liquid(five, FACES[rel]) == pytest.approx(_g_liquid(ref, FACES[rel]), abs=1e-3)
