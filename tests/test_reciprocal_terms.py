"""R excess terms and an additional anion on a cation-mixing term (MQM Part IV eqs 37, 46, 49).

The two integers before a ChemSage excess term's coefficients name a cation and an anion, anions
numbered after the cations. On an R term they name the pure quadruplet whose fraction carries the
first exponent (both zero: a constant); on a Q or G term, the additional constituent. The R reading
follows a published FactSage-format file (the Na-K-Cl-I liquid of doi 10.1080/00295639.2026.2653362),
on which pycalphad, run as a black box, gives the same energies. The additional anion follows the
same numbering; neither pycalphad nor Thermochimica evaluates it (both drop it silently), so it is
checked against Lambotte and Chartrand's model, whose FactSage values it reproduces
(validation/chi_weight).
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "validation" / "chi_weight"
sys.path[:0] = [str(ROOT / "python"), str(ROOT / "tests"), str(CASE)]

import mqmqa  # noqa: E402
from mqmqa import equilibrium as eq  # noqa: E402

# a copy of validation/chi_weight/data/lambotte2011_full.dat, which the public repository does not carry
FULL = ROOT / "tests" / "fixtures" / "lambotte2011_full.dat"
HAS_MODEL = (CASE / "paper_energy.py").exists()


@pytest.mark.skipif(not HAS_MODEL, reason="needs the transcribed Lambotte model in validation/chi_weight")
@pytest.mark.parametrize("w", [0.5, 1.0])
def test_full_lambotte_file_equals_part_iv_model(w):
    import liquid as Lq
    import paper_energy as P
    db = mqmqa.Database.read(str(FULL))
    rng = np.random.default_rng(49)
    for T in (900.0, 1300.0, 1800.0):
        L = Lq.Liquid(T, w, "file", db)
        for _ in range(20):
            n = rng.dirichlet(np.full(9, 0.7)) * rng.uniform(0.5, 3.0)
            assert L.G(n) == pytest.approx(P.gibbs(n, T, weight=w), rel=1e-12)


def test_dixon_r_term_matches_pycalphad():
    """A translation check of the file reading: pycalphad evaluates R terms, at its own chi weight."""
    pytest.importorskip("pycalphad")
    import roundtrip_util as U
    from pycalphad import Database, Model, variables as v
    path = next(iter(U.pycalphad_fixtures(["2026-Dixon-Na-K-Cl-I.dat"])), None)
    if path is None or not Path(path).exists():
        pytest.skip("pycalphad's Na-K-Cl-I fixture is not installed")
    db = mqmqa.Database.read(str(path))
    p = next(i for i, n in enumerate(db.phase_names) if n.startswith("MSCL"))
    model = Model(Database(str(path)), ["NA", "K", "CL", "I", "VA"], "MSCL")
    key = lambda s: tuple(sorted(re.findall(r"(NA|K|CL|I)_(?:POS|NEG)", str(s))))
    prev = mqmqa.chi_convention()
    mqmqa.set_chi_convention("pycalphad")
    try:
        inp = eq.build_inputs(db, p, 1100.0)
        lab = [tuple(sorted([inp["cat_el"][a], inp["cat_el"][b], inp["an_el"][x], inp["an_el"][y]]))
               for a, b, x, y in inp["quads"]]
        order = [lab.index(key(s)) for s in model.site_fractions]
        rng = np.random.default_rng(3)
        for _ in range(6):
            Y = rng.dirichlet(np.ones(9))
            X = np.zeros(9)
            X[order] = Y
            sub = dict(zip(model.site_fractions, Y)) | {v.T: 1100.0, v.P: 101325.0}
            # every Z is 6, so one mole of quadruplets holds 2/3 mol of atoms
            assert 1.5 * eq.gibbs_per_quad(inp, list(X)) == pytest.approx(float(model.GM.subs(sub)), abs=1e-6)
    finally:
        mqmqa.set_chi_convention(prev)


@pytest.mark.skipif(not HAS_MODEL, reason="the originals are in validation/chi_weight")
def test_fixtures_are_the_validation_files():
    for name in ("lambotte2011.utdb", "lambotte2011_full.dat"):
        assert (ROOT / "tests" / "fixtures" / name).read_bytes() == (CASE / "data" / name).read_bytes()


def _variant(tmp_path, old, new):
    text = FULL.read_text()
    assert old in text, old
    path = tmp_path / "variant.dat"
    path.write_text(text.replace(old, new, 1))
    return path


@pytest.mark.parametrize("old,new,why", [
    (" R   1   2   3   4   1   0   0   0", " R   1   2   3   4   1   2   0   0", "reciprocal (R) term of a form"),
    (" R   1   2   3   4   3   0   0   0", " R   1   2   3   4   0   0   0   0", "reciprocal (R) term of a form"),
    (" G   1   2   4   4   0   3   1   0", " G   1   2   3   3   0   3   1   0", "names its own anion"),
    (" G   1   2   4   4   0   3   1   0", " G   1   2   4   4   0   3   2   0", "exponent r other than 1"),
])
def test_forms_outside_the_model_are_refused(tmp_path, old, new, why):
    db = mqmqa.Database.read(str(_variant(tmp_path, old, new)))
    msg = db.excess_unsupported(db.phase_index("LIQUID"))
    assert msg and why in msg


def test_unreadable_tails_fail_the_read(tmp_path):
    # an "anion" index that is a cation (the Al-Ca-O-S-Si slag fixture writes one) and an R term
    # naming a cation without an anion
    for old, new in (("   0   3   -6276.0", "   0   2   -6276.0"), ("   2   4   -5020.8", "   2   0   -5020.8")):
        with pytest.raises(Exception, match="anion"):
            mqmqa.Database.read(str(_variant(tmp_path, old, new)))


def test_additional_anion_read_only_from_files_hephaestus_wrote(tmp_path):
    """The Piao and Kang-Pelton papers behind the one public file with this field print no such
    term, and there the field is nonzero on a sulfur-free term, so another program's file is refused."""
    text = FULL.read_text()
    first, rest = text.split("\n", 1)
    assert "Converted to ChemSage .dat by Hephaestus" in first
    path = tmp_path / "foreign.dat"
    path.write_text(" System F-Na-O-Si\n" + rest)
    with pytest.raises(Exception, match="not documented"):
        mqmqa.Database.read(str(path))
    no_anion = tmp_path / "foreign_no_eq22.dat"           # R terms alone are read from any file
    no_anion.write_text(" System F-Na-O-Si\n" + rest.replace("   0   3   -6276.0", "   0   0   -6276.0"))
    mqmqa.Database.read(str(no_anion))


def test_dat_round_trip_keeps_the_terms_and_utdb_refuses_them(tmp_path):
    db = mqmqa.Database.read(str(FULL))
    out = tmp_path / "again.dat"
    db.write_dat(str(out))
    again = mqmqa.Database.read(str(out))
    p, q = db.phase_index("LIQUID"), again.phase_index("LIQUID")
    for T in (1000.0, 1500.0):
        a, b = eq.build_inputs(db, p, T), eq.build_inputs(again, q, T)
        X = list(np.random.default_rng(int(T)).dirichlet(np.ones(9)))
        assert eq.gibbs_per_quad(a, X) == eq.gibbs_per_quad(b, X)
    with pytest.raises(Exception, match="no uTDB slot"):
        db.write_utdb(str(tmp_path / "x.utdb"))
