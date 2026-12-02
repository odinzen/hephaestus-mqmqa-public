"""Quadruplet standard energies follow MQM Part IV (Pelton et al. 2001, eqs 33, 35, 37).

The reference energy builds each quadruplet's standard energy from the pure quadruplets. With two
anions, weighting by the cation's coordination alone (the engine before 2026-12-01, and pycalphad)
puts that energy at another composition whenever the cation has a different coordination with
each anion. The case is Lambotte and Chartrand's Na-Si-F-O liquid (Na 6 in NaF, 3 in Na2O),
whose FactSage values the Part IV form reproduces (validation/chi_weight/RESULTS.md). Liquids
with one anion must not move at all.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import mqmqa  # noqa: E402
from mqmqa import equilibrium as eq  # noqa: E402

# a copy of validation/chi_weight/data/lambotte2011.utdb (test_reciprocal_terms.py checks it)
CASE = ROOT / "tests" / "fixtures" / "lambotte2011.utdb"
SINGLE_ANION = [ROOT / "data" / "licl-kcl" / "LiCl-KCl.dat",
                ROOT / "data" / "feo-mgo-sio2" / "FeO-MgO-SiO2-combined.dat"]


def _quad_energies(inp):
    quads = [tuple(q) for q in inp["quads"]]
    n = len(quads)
    g = np.array([mqmqa.reference_energy(inp["qca"], inp["qcb"], inp["qax"], inp["qay"], list(e),
                                         inp["pcat"], inp["pan"], inp["pG"], inp["pstoich"], inp["Ztab"])
                  for e in np.eye(n)])
    return quads, g


def _z(inp, quads, quad, sp, cation):
    k = quads.index(quad)
    A, B, X, Y = quad
    if cation:
        return inp["Za"][k] if sp == A else inp["Zb"][k]
    return inp["Zx"][k] if sp == X else inp["Zy"][k]


def _part_iv(inp, quads, g, quad):
    A, B, X, Y = quad
    gq = lambda a, x: g[quads.index((a, a, x, x))]
    z = lambda q, sp, cat: _z(inp, quads, q, sp, cat)
    if X == Y:      # eq 33
        return 0.5 * (z((A, A, X, X), A, 1) / z(quad, A, 1) * gq(A, X)
                      + z((B, B, X, X), B, 1) / z(quad, B, 1) * gq(B, X))
    if A == B:      # eq 35
        return 0.5 * (z((A, A, X, X), X, 0) / z(quad, X, 0) * gq(A, X)
                      + z((A, A, Y, Y), Y, 0) / z(quad, Y, 0) * gq(A, Y))
    qX, qY = inp["q_an"][X], inp["q_an"][Y]   # eq 37, its composition-free part
    zA, zB, zX, zY = z(quad, A, 1), z(quad, B, 1), z(quad, X, 0), z(quad, Y, 0)
    return (qX * z((A, A, X, X), A, 1) / (2 * zA * zX) * gq(A, X)
            + qX * z((B, B, X, X), B, 1) / (2 * zB * zX) * gq(B, X)
            + qY * z((A, A, Y, Y), A, 1) / (2 * zA * zY) * gq(A, Y)
            + qY * z((B, B, Y, Y), B, 1) / (2 * zB * zY) * gq(B, Y)) / (qX / zX + qY / zY)


@pytest.mark.parametrize("T", [900.0, 1300.0, 1800.0])
def test_two_anion_quadruplets_follow_part_iv(T):
    db = mqmqa.Database.read(str(CASE))
    inp = eq.build_inputs(db, db.phase_index("LIQUID"), T)
    quads, g = _quad_energies(inp)
    mixed = [q for q in quads if not (q[0] == q[1] and q[2] == q[3])]
    assert any(q[0] == q[1] and q[2] != q[3] for q in mixed)
    for q in mixed:
        want = _part_iv(inp, quads, g, q)
        assert g[quads.index(q)] == pytest.approx(want, rel=1e-12, abs=1e-6), q


def test_the_cation_weighting_would_fail_this_case():
    """Na2/FO under the old weighting is 33 kJ off, so the test above can tell them apart."""
    db = mqmqa.Database.read(str(CASE))
    inp = eq.build_inputs(db, db.phase_index("LIQUID"), 1300.0)
    quads, g = _quad_energies(inp)
    na = [c["name"] for c in db.cations(db.phase_index("LIQUID"))].index("NA+1")
    fo = [q for q in quads if q[0] == q[1] == na and q[2] != q[3]][0]
    A, _, X, Y = fo
    old = 0.5 * (_z(inp, quads, (A, A, X, X), A, 1) / _z(inp, quads, fo, A, 1) * g[quads.index((A, A, X, X))]
                 + _z(inp, quads, (A, A, Y, Y), A, 1) / _z(inp, quads, fo, A, 1) * g[quads.index((A, A, Y, Y))])
    assert abs(old - g[quads.index(fo)]) > 3.0e4


@pytest.mark.parametrize("path", SINGLE_ANION, ids=lambda p: p.name)
def test_single_anion_weights_are_the_cation_coordination_exactly(path):
    db = mqmqa.Database.read(str(path))
    for p, _ in enumerate(db.phase_names):
        if not db.is_subq(p) or len(db.anions(p)) != 1:
            continue
        inp = eq.build_inputs(db, p, 1500.0)
        quads = [tuple(q) for q in inp["quads"]]
        for i, c in enumerate(inp["pcat"]):
            for k, (A, B, X, Y) in enumerate(quads):
                if c in (A, B):
                    assert inp["Ztab"][i * len(quads) + k] == _z(inp, quads, (A, B, X, Y), c, 1)
