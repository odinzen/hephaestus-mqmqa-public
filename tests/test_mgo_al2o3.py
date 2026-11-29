"""MgO-Al2O3 (data/mgo-al2o3): the shipped file is what build_dat.py writes, every species is
charge neutral, the fitting code's solid solutions are the engine's, and the invariants quoted in
PROVENANCE.md come out of the shipped file (gem, all phases)."""
import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "data" / "mgo-al2o3"
DAT = HERE / "MgO-Al2O3.dat"
sys.path.insert(0, str(ROOT / "python"))

import mqmqa  # noqa: E402

LOCAL = ("phase_diagram", "build_dat", "validate", "dataset")


@pytest.fixture(scope="module")
def mods():
    for name in LOCAL:
        sys.modules.pop(name, None)
    sys.path[:0] = [str(HERE), str(HERE / "assessment")]
    try:
        yield {n: importlib.import_module(n) for n in ("build_dat", "phase_diagram", "validate")}
    finally:
        for p in (str(HERE), str(HERE / "assessment")):
            sys.path.remove(p)
        for name in LOCAL:
            sys.modules.pop(name, None)


@pytest.fixture(scope="module")
def db():
    return mqmqa.Database.read(str(DAT))


def test_shipped_file_is_the_build(mods, tmp_path):
    out = mods["build_dat"].build(out=tmp_path / "x.dat")
    assert Path(out).read_text() == DAT.read_text()


def test_every_species_is_neutral(mods):
    bd = mods["build_dat"]
    for name, mg, al, o in bd.SPINEL_SPECIES + bd.PERICLASE_SPECIES:
        assert 2 * mg + 3 * al == pytest.approx(2 * o, abs=1e-12), name


@pytest.mark.parametrize("phase,ys", [("SPINEL", [(0.6, 0.3, 0.1), (0.98, 0.01, 0.01),
                                                  (0.2, 0.79, 0.01)]),
                                      ("PERICLASE", [(0.5, 0.5), (0.97, 0.03)])])
def test_fit_tool_solutions_are_the_engine(mods, db, phase, ys):
    m = mods["phase_diagram"].Model()
    sol = m.solution(phase)
    in_file = sorted(sol.names)                 # the file lists species by name
    for y in ys:
        yf = [y[sol.names.index(n)] for n in in_file]
        for T in (1500.0, 2000.0, 2600.0):
            g = db.cef_gibbs(db.phase_index(phase), yf, T, per_mole_atoms=False)
            assert sol.gibbs(y, T) == pytest.approx(g, abs=1e-4)


def test_shared_spinel_species_rest_on_the_shipped_oxides(mods):
    """data/spinel/endmembers.py copies the corundum and periclase constants it builds the
    defect-alumina and MgO-excess species on; they must stay the shipped ones."""
    bd = mods["build_dat"]
    sp = bd._SP
    for T in (400.0, 1500.0, 2500.0):
        d = (sp.gibbs("defect_alumina", T) - 4.0 / 3.0 * bd.gibbs(bd.G_CORUNDUM, T)
             - sp.DEFECT_ALUMINA_DH + T * (sp.DEFECT_ALUMINA_DS + sp.S_INT))
        e = (sp.gibbs("mgo_excess", T) - 4.0 * bd.gibbs(bd.G_PERICLASE, T)
             - sp.MGO_EXCESS_DH + T * sp.MGO_EXCESS_DS)
        assert abs(d) < 1e-6 and abs(e) < 1e-6, (T, d, e)


def test_quoted_invariants_come_from_the_file(mods, db):
    v = mods["validate"]
    T, _ = v.spinel_melting(db)
    assert T == pytest.approx(QUOTED["spinel_melting"], abs=1.0)
    T, sol, _ = v.eutectic(db, 0.50, 2000.0, 2400.0)
    assert T == pytest.approx(QUOTED["eutectic_per_sp"], abs=1.0)
    T, _, _ = v.eutectic(db, 0.93, 2000.0, 2320.0)
    assert T == pytest.approx(QUOTED["eutectic_sp_cor"], abs=1.0)


# PROVENANCE.md, "Results", recomputed by validate.py
QUOTED = {"spinel_melting": 2356.7, "eutectic_per_sp": 2284.9, "eutectic_sp_cor": 2262.4}
