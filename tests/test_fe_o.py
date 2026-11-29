"""Fe-O with ferric iron (data/fe-o): the written file against the measurements it rests on.

The full comparison is data/fe-o/validate.py; these are the few numbers that would expose a
broken build or a regression in the engine's handling of Fe+2/Fe+3, wustite's vacancy species
and magnetite's defect sublattices."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402

DAT = ROOT / "data" / "fe-o" / "Fe-O.dat"


def _fe_o(name):
    """data/fe-o/<name>.py under its own module name: other systems have a build_dat too.
    Its own imports (endmembers) resolve from data/fe-o while it loads."""
    import importlib.util
    here = str(ROOT / "data" / "fe-o")
    saved = {k: sys.modules.pop(k) for k in ("build_dat", "endmembers") if k in sys.modules}
    sys.path.insert(0, here)
    try:
        spec = importlib.util.spec_from_file_location(f"_fe_o_{name}", Path(here) / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(here)
        for k in ("build_dat", "endmembers"):
            sys.modules.pop(k, None)
        sys.modules.update(saved)


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    """The shipped phases plus O2 gas, as validate.py uses them (the shipped file has no gas)."""
    path = tmp_path_factory.mktemp("fe-o") / "Fe-O-gas.dat"
    _fe_o("build_dat").build(out=path, gas=True)
    with_gas = mqmqa.Database.read(str(path))
    shipped = mqmqa.Database.read(str(DAT))
    assert with_gas.phase_names == ["GAS"] + shipped.phase_names
    # the gas file keeps the builder's layout, so it lacks the shipped file's '#' dummy of O
    assert with_gas.stoich == [s for i, s in enumerate(shipped.stoich) if not shipped.stoich_dummy(i)]
    return with_gas


def _o2(T):
    em = _fe_o("endmembers")
    return em.gibbs(em.o2_intervals()[0], T)


def test_written_file_is_the_build(tmp_path):
    bd = _fe_o("build_dat")
    out = bd.build(out=tmp_path / "Fe-O.dat")
    assert out.read_text() == DAT.read_text()


@pytest.mark.parametrize("T", [1000.0, 1200.0, 1300.0])
def test_iron_wustite_matches_sjoden_1986(db, T):
    """x Fe + 1/2 O2 = FexO at iron saturation, Sjoden, Seetharaman & Staffansson 1986 Eqs. 16,
    17 (+-210 J), held out of the fit."""
    r = gem.equilibrium(db, T, {"Fe": 1.0, "O": 0.9})
    assert "WUSTITE" in r.phases()
    dg = r.mu["O"] - 0.5 * (_o2(T) + db.R * T * math.log(101325.0 / 1.0e5))
    ref = (-251480 - 18.100 * T + 10.187 * T * math.log(T) if T < 1184
           else -286248 + 181.419 * T - 13.858 * T * math.log(T))
    assert dg == pytest.approx(ref, abs=400.0)


def test_iron_wustite_liquid_near_1371_C(db):
    """Darken & Gurry 1946: wustite melts at 1371 +- 1 C in an iron crucible."""
    def liquid(T):
        return "FE-O-LIQUID" in gem.equilibrium(db, T, {"Fe": 1.0, "O": 1.03}).phases()
    assert not liquid(1371.0 + 273.15 - 5.0)
    assert liquid(1371.0 + 273.15 + 5.0)


def test_magnetite_hematite_in_oxygen(db):
    """Darken & Gurry 1946 Table IV C: hematite gives magnetite at 1457 +- 2 C in 1 atm O2."""
    def hem_mu_o(T):
        r = gem.equilibrium(db, T, {"Fe": 1.0, "O": 1.49}, suspend=["GAS"])
        assert r.phases() == ["HEMATITE", "MAGNETITE"]
        return r.mu["O"]
    o2 = lambda T: 0.5 * (_o2(T) + db.R * T * math.log(101325.0 / 1.0e5))
    assert hem_mu_o(1457.0 + 273.15 - 6.0) < o2(1457.0 + 273.15 - 6.0)
    assert hem_mu_o(1457.0 + 273.15 + 6.0) > o2(1457.0 + 273.15 + 6.0)


@pytest.mark.parametrize("T", [700.0, 1100.0, 1500.0])
def test_magnetite_never_passes_maghemite(db, T):
    """However oxidizing the gas, magnetite stays below O/Fe 1.5 (it oxidizes to hematite)."""
    P = 45.0 * 101325.0
    r = gem.equilibrium(db, T, {"Fe": 1.0, "O": 6.0}, P=P)
    for s in r.sets:
        if s.phase == "MAGNETITE":
            assert s.x["O"] / s.x["FE"] < 1.45
