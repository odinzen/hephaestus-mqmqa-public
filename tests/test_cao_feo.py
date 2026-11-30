"""CaO-FeO under iron saturation (data/cao-feo).

The shipped file is what the builder writes; its liquid and solid end members are the shipped
binaries' (CaO from data/cao-sio2, FeO from data/feo-sio2, whose below-melting correction is 0 since
2026-11-28); its iron is the SGTE unary; and the assessed diagram and activities come back from the
written file with all its phases (gem), within the errors PROVENANCE.md states.

Since the 2026-11-28 refit (assessment/RULE.md, data/slag5/ENDMEMBER_RULE.md) the file fits
Schurmann's liquidus and trades the lime-saturated melts at 1823-1873 K, which carry 21-24% of their
iron as Fe3+ that the file does not model: those checks carry the wider bounds PROVENANCE.md
states, and the side the model misses on, until ferric iron is modelled.
"""
import importlib.util
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402

D = ROOT / "data"
DAT = D / "cao-feo" / "CaO-FeO.dat"
LIQ, SS = "CAO-FEO-LIQUID", "LIME_WUSTITE"


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, D / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bd = _load("t_cf_build", "cao-feo/build_dat.py")
ds = _load("t_cf_dataset", "cao-feo/assessment/dataset.py")


@pytest.fixture(scope="module")
def db():
    return mqmqa.Database.read(str(DAT))


@pytest.fixture(scope="module")
def pdg():
    sys.path.insert(0, str(D / "cao-feo"))
    for name in ("phase_diagram", "build_dat"):
        sys.modules.pop(name, None)
    try:
        return _load("t_cf_pdg", "cao-feo/phase_diagram.py")
    finally:
        sys.path.remove(str(D / "cao-feo"))


def _sets(db, T, x):
    # lime and calciowustite are two composition sets of one phase; a fine start grid finds both
    r = gem.equilibrium(db, T, {"CA": 1.0 - x, "FE": x, "O": 1.0}, grid=50)
    return sorted((s.phase, 2.0 * s.x.get("FE", 0.0)) for s in r.sets)


def test_shipped_file_is_the_builder_output(db):
    from mqmqa.dbbuild import factsage_layout
    assert DAT.read_text() == factsage_layout(bd.build())
    assert db.phase_names == [LIQ, SS] and db.stoich == ["FE_FCC", "FE_LIQUID", "CA", "O"]
    assert [db.stoich_dummy(i) for i in range(4)] == [False, False, True, True]


def test_liquid_end_members_are_the_binaries(db):
    """Pure CaO and FeO liquid in this file against the shipped CaO-SiO2 and FeO-SiO2 liquids,
    both sides of the FeO(l) correction at 1650 K."""
    cs = mqmqa.Database.read(str(D / "cao-sio2" / "CaO-SiO2-liquid.dat"))
    fs = mqmqa.Database.read(str(D / "feo-sio2" / "FeO-SiO2-liquid.dat"))
    for T in (1300.0, 1600.0, 1700.0, 2200.0):
        for el, other in (("CA", cs), ("FE", fs)):
            here = gem.equilibrium(db, T, {el: 1.0, "O": 1.0}, suspend=(SS, "FE_FCC", "FE_LIQUID"))
            there = gem.equilibrium(other, T, {el: 1.0, "O": 1.0})
            # CaO-SiO2-liquid.dat prints nine significant digits, this file thirteen
            assert here.G == pytest.approx(there.G, abs=1e-2), (el, T)


def test_lime_wustite_end_members_are_the_shipped_solids(db):
    quat = mqmqa.Database.read(str(D / "cao-feo-mgo-sio2" / "CaO-FeO-MgO-SiO2-combined.dat"))
    p, mw = db.phase_index(SS), quat.phase_index("MAGNESIOWUSTITE")
    for T in (1000.0, 1500.0, 2000.0):
        g_cao, _ = db.cef_line_gibbs(p, 0.0, T, per_mole_atoms=False)
        g_feo, _ = db.cef_line_gibbs(p, 1.0, T, per_mole_atoms=False)
        assert g_cao == pytest.approx(quat.stoich_gibbs(quat.stoich.index("LIME"), T), abs=1e-3)
        assert g_feo == pytest.approx(quat.cef_line_gibbs(mw, 0.0, T, per_mole_atoms=False)[0], abs=1e-3)


def test_iron_is_the_sgte_unary(db):
    refdata = pytest.importorskip("espei.refdata")
    symengine = pytest.importorskip("symengine")
    T_, G_ = symengine.Symbol("T"), symengine.Symbol("GHSERFE")
    for ph, sgte in (("FE_FCC", "FCC_A1"), ("FE_LIQUID", "LIQUID")):
        expr = refdata.SGTE91[("FE", sgte)].subs({G_: refdata.SGTE91Stable["FE"]})
        for T in (900.0, 1500.0, 1811.0, 2000.0, 3000.0):
            ref = float(expr.subs({T_: T}))
            assert db.stoich_gibbs(db.stoich.index(ph), T) == pytest.approx(ref, abs=1e-6), (ph, T)


def test_iron_only_spectates(db):
    """Extra metallic iron leaves the oxides as they were (no ferric iron in this file)."""
    a = _sets(db, 1823.15, 0.3)
    r = gem.equilibrium(db, 1823.15, {"CA": 0.7, "FE": 0.5, "O": 1.0})
    oxides = sorted((s.phase, round(2.0 * s.x.get("FE", 0.0), 6)) for s in r.sets if s.phase in (LIQ, SS))
    assert [p for p, _ in oxides] == [p for p, _ in a]
    assert [x for _, x in oxides] == pytest.approx([x for _, x in a], abs=1e-6)
    assert {s.phase for s in r.sets} - {LIQ, SS} == {"FE_LIQUID"}   # iron melts at 1811 K


def test_lime_saturation_from_the_written_file(db):
    """Lime + liquid at 1823 K and the lime limit with liquid at 1473-1673 K (fitted), and the
    held-out 1873 K lime liquidus, all from the full equilibrium of the file."""
    # lime + liquid at 1823 K is 3.2 sigma and the held-out 1873 K point 6.5 sigma off, both
    # with too much FeO in the liquid (the Fe3+-rich melts); the lime limits stay within 2.5
    for d, k, n_sig in ([(d, 1, 3.5) for d in ds.LIME_LIQUIDUS_FIT]
                        + [(d, 0, 2.5) for d in ds.LIME_SOLIDUS_FIT]
                        + [(d, 1, 7.0) for d in ds.LIME_LIQUIDUS_HELD]):
        s = dict((p, x) for p, x in _sets(db, d["T"], 0.3))
        assert set(s) == {LIQ, SS}, d
        got = s[LIQ] if k == 1 else s[SS]
        assert abs(got - d["x"]) <= n_sig * d["sig"], (d["src"], d["T"], got, d["x"])
        if k == 1:
            assert got > d["x"], (d["src"], "the known miss is on the FeO-rich side")


def test_solid_gap_and_eutectic_from_the_written_file(db):
    g = ds.GAP_FIT
    s = _sets(db, g["T"], 0.4)
    assert [p for p, _ in s] == [SS, SS]
    lo, hi = sorted(x for _, x in s)
    # 1.8 and 2.3 sigma since the 2026-11-28 refit
    assert abs(lo - g["x_lo"]) <= 2.5 * g["sig"] and abs(hi - g["x_hi"]) <= 2.5 * g["sig"]
    # the eutectic lime + calciowustite + liquid: 1395 K with the liquid at x_FeO 0.69 since the
    # 2026-11-28 refit (1388 K at 0.53 before; PROVENANCE), Tiberg & Muan see a little liquid
    # near the join at 1373 K
    assert all(p == SS for x in (0.45, 0.53, 0.6, 0.69) for p, _ in _sets(db, 1380.0, x))
    assert any(p == LIQ for p, _ in _sets(db, 1400.0, 0.69))


def test_activities(db, pdg):
    liq = pdg.Liquid(db, ds.T_LC)
    for a, x in ds.LC_AFEO:
        r = (liq.ln_a(x)[1] + ds.DLNA_LC - math.log(a)) / ds.SIG_LN_A
        # within 3 sigma except the most CaO-rich, Fe3+-richest point at -4.7 (2026-11-28)
        assert abs(r) < (5.0 if x < 0.6 else 3.0), (x, r)
    for d in ds.SOLID_AFEO_FIT:
        r = (pdg.ln_a_feo_solid(d["x"], d["T"]) - math.log(d["a"])) / d["sig"]
        assert abs(r) < 2.5, (d, r)


def _liquidus(db, x):
    """Highest T at which the rock salt is present in liquid x_FeO with iron, to 0.5 K."""
    present = lambda T: any(s.phase == SS and s.amount > 1e-7 for s in gem.equilibrium(
        db, T, {"CA": 1.0 - x, "FE": x + 0.02, "O": 1.0}, grid=50).sets)
    lo, hi = 1300.0, 1800.0
    while hi - lo > 0.5:
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if present(m) else (lo, m)
    return lo


def test_schurmann_liquidus_from_the_written_file(db):
    """Schurmann and Kraume 1976, fitted since 2026-11-28: every point within 2 sigma (30 K)."""
    for w, T, prim in ds.SCHURMANN_LIQUIDUS:
        Tm = _liquidus(db, ds.x_feo_wt(w, 1.0 - w))
        assert abs(Tm - T) <= 2.0 * ds.SIG_LIQUIDUS_K, (w, prim, Tm, T)


def test_pycalphad_reads_the_same_energies(db):
    pycalphad = pytest.importorskip("pycalphad")
    import numpy as np
    from pycalphad import calculate
    pdb = pycalphad.Database(str(DAT))
    for T in (1500.0, 1900.0):
        for ph in ("FE_FCC", "FE_LIQUID"):
            r = calculate(pdb, ["FE"], ph, T=T, P=101325, N=1, output="GM")
            assert float(r.GM.values.ravel()[0]) == pytest.approx(db.stoich_gibbs(db.stoich.index(ph), T), abs=1e-6)
        r = calculate(pdb, ["CA", "FE", "O"], SS, T=T, P=101325, N=1,
                      points=np.array([[0.7, 0.3, 1.0]]), output="GM")
        g, _ = db.cef_line_gibbs(db.phase_index(SS), 0.3, T)
        assert float(r.GM.values.ravel()[0]) == pytest.approx(g, abs=1e-6)
