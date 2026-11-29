"""FeO-Al2O3 under iron saturation (data/feo-al2o3): the file is what the builder writes, its liquid
end members are the shipped ones, and the quoted numbers come back from the file with all phases."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
FEAL = ROOT / "data" / "feo-al2o3"


# Generic module names the FeO-Al2O3 scripts import; other binaries' tests import their own modules
# of the same names, so ours must not stay in sys.modules.
LOCAL = ("phase_diagram", "build_dat", "dataset")


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    saved = {k: sys.modules.pop(k) for k in LOCAL if k in sys.modules}
    sys.path.insert(0, str(Path(path).parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(Path(path).parent))
        for k in LOCAL:
            sys.modules.pop(k, None)
        sys.modules.update(saved)
    return mod


@pytest.fixture(scope="module")
def v():
    sys.path.insert(0, str(FEAL / "assessment"))
    try:
        return _mod("feal_validate", FEAL / "validate.py")
    finally:
        sys.path.remove(str(FEAL / "assessment"))


@pytest.fixture(scope="module")
def f(v):
    return v.File(FEAL / "FeO-Al2O3.dat")


def _record(path, name):
    """The lines of one end-member record (name, stoichiometry, intervals) in a .dat, as the
    .dat writer lays it out (two lines per interval, names as the reader stores them)."""
    lines = Path(path).read_text().splitlines()
    i = lines.index(f" {name.upper()}")
    n = int(lines[i + 1].split()[1])
    return lines[i:i + 2 + 2 * n]


def test_build_reproduces_the_shipped_file(tmp_path):
    bd = _mod("feal_build", FEAL / "build_dat.py")
    out = bd.build(out=tmp_path / "rebuilt.dat")
    assert out.read_text() == (FEAL / "FeO-Al2O3.dat").read_text()


def test_liquid_end_members_are_the_shipped_ones():
    shipped = FEAL / "FeO-Al2O3.dat"
    assert _record(shipped, "FeO") == _record(ROOT / "data" / "feo-sio2" / "FeO-SiO2-liquid.dat", "FeO")
    assert _record(shipped, "AlO1.5") == _record(ROOT / "data" / "cao-al2o3" / "CaO-Al2O3.dat", "AlO1.5")


@pytest.mark.xfail(reason="TKV hercynite, kept on Michael's word 2026-11-23, is 13.3-13.6 kJ more stable "
                          "against wustite than Elrefaie & Smeltzer's EMF (PROVENANCE.md)", strict=True)
@pytest.mark.parametrize("T", [1123.0, 1273.0, 1423.0])
def test_hercynite_on_the_emf(f, v, T):
    """Elrefaie & Smeltzer 1983 cell C, against the wustite this file holds."""
    assert f.dg_hercynite(T) == pytest.approx(v.ds.dg_hercynite_e83(T), abs=500.0)


def test_wustite_spinel_eutectic(f):
    """Fischer & Hoffmann 1956 and Atlas & Sumida 1958: 1603 K, 5-6 wt% Al2O3."""
    _, xl, _, kind = f.invariant(0.3, ("WUSTITE", "SPINEL"))
    assert kind == "eutectic"
    assert 0.07 < xl < 0.10


@pytest.mark.xfail(reason="known miss (PROVENANCE.md): the wustite + spinel eutectic is 31 K high, outside "
                          "the 30 K window", strict=True)
def test_wustite_spinel_eutectic_temperature(f):
    assert f.invariant(0.3, ("WUSTITE", "SPINEL"))[0] == pytest.approx(1603.15, abs=30.0)


def test_hercynite_melts_congruently_near_2053(f):
    assert f.liquidus(2.0 / 3.0) == pytest.approx(2053.15, abs=25.0)


def test_spinel_corundum_invariant(f, v):
    """Fischer & Hoffmann 1956: a eutectic, the spinel there holding 64.2 wt% Al2O3."""
    _, _, solids, kind = f.invariant(0.85, ("SPINEL", "CORUNDUM"))
    assert kind == "eutectic"
    assert v.wt_of_x(solids["SPINEL"]) == pytest.approx(64.2, abs=1.5)


@pytest.mark.xfail(reason="known miss (PROVENANCE.md): 22 K high, outside the 20 K window", strict=True)
def test_spinel_corundum_eutectic_temperature(f):
    assert f.invariant(0.85, ("SPINEL", "CORUNDUM"))[0] == pytest.approx(2023.15, abs=20.0)


@pytest.mark.xfail(reason="known miss (PROVENANCE.md): the eutectic liquid holds 68.9 wt% Al2O3, measured 65.0, "
                          "outside the 2 wt% window", strict=True)
def test_spinel_corundum_eutectic_liquid(f, v):
    assert v.wt_of_x(f.invariant(0.85, ("SPINEL", "CORUNDUM"))[1]) == pytest.approx(65.0, abs=2.0)
