"""Self-checks of paper_energy.py (the Na-Si-F-O liquid from Part IV and Lambotte-Chartrand)."""

import json
import math
import sys
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import paper_energy as pe  # noqa: E402

TEMPS = (800.0, 1405.0, 1500.0, 2000.0, 3200.0)
# Pure liquid in each unary corner, and how many formula units one quadruplet amount holds.
UNARY = {
    0: ("NaF", lambda e: e["Na"]),
    1: ("SiF4", lambda e: e["Si"]),
    2: ("Na2O", lambda e: e["Na"] / 2),
    3: ("SiO2", lambda e: e["Si"]),
}


def _charge_residual(e):
    return e["Na"] + 4 * e["Si"] - e["F"] - 2 * e["O"]


@pytest.mark.parametrize("q", sorted(UNARY))
@pytest.mark.parametrize("T", TEMPS)
def test_unary_liquid_is_pure_liquid(q, T):
    name, units = UNARY[q]
    n = np.zeros(9)
    n[q] = 2.7
    expected = units(pe.element_amounts(n)) * pe.pure_liquid_G(name, T)
    assert pe.gibbs(n, T) == pytest.approx(expected, rel=1e-12, abs=0)


def test_pure_liquid_G_matches_quadrature():
    quad = pytest.importorskip("scipy.integrate").quad
    for name in ("Na2O", "SiO2", "NaF", "SiF4"):
        h298, s298, segs = pe._LIQUIDS[name]

        def cp(t):
            for lo, hi, terms in segs:
                if lo <= t < hi:
                    return sum(c * t ** p for c, p in terms)
            raise AssertionError(t)

        for T in TEMPS:
            breaks = sorted({b for lo, hi, _ in segs for b in (lo, hi) if 298.15 < b < T})
            pts = [298.15, *breaks, T]
            h = sum(quad(cp, a, b, epsabs=0, epsrel=1e-12)[0] for a, b in zip(pts, pts[1:]))
            s = sum(quad(lambda t: cp(t) / t, a, b, epsabs=0, epsrel=1e-12)[0] for a, b in zip(pts, pts[1:]))
            assert pe.pure_liquid_G(name, T) == pytest.approx(h298 + h - T * (s298 + s), rel=1e-10)


def test_cp_parser_against_hand_value():
    # Na2O(l) at 1000 K, Table 1 first range, evaluated by hand.
    terms = pe._LIQUIDS["Na2O"][2][0][2]
    hand = 66.216 + 4.38651e-2 * 1000 - 8.13370e5 / 1000 ** 2 - 1.40875e-5 * 1000 ** 2
    assert sum(c * 1000.0 ** p for c, p in terms) == pytest.approx(hand, rel=1e-14)


def test_mass_balance_is_charge_neutral():
    rng = np.random.default_rng(7)
    for _ in range(200):
        n = rng.random(9) * rng.choice([1e-3, 1.0, 50.0])
        n[8] = 0.0
        e = pe.element_amounts(n)
        assert abs(_charge_residual(e)) <= 1e-12 * (e["Na"] + 4 * e["Si"])


def test_reciprocal_quadruplet_is_neutral_with_z_o_from_eq6():
    # LC prints Z for NaSi/FO to 4-5 digits, so its IV-22 balance is off by 1.9e-5 per mole; Z_O is
    # taken from LC-6 instead, which must land within the printed 2.1630.
    printed = 1 / 2 + 4 / 7.9204 - 1 / 12.4375 - 2 / 2.163
    assert 1.8e-5 < abs(printed) < 2.0e-5
    n = np.zeros(9)
    n[8] = 1.0
    assert abs(_charge_residual(pe.element_amounts(n))) < 1e-15
    assert abs(pe._DEFAULT.Z[8, 3] - 2.1630) < 0.00005


def _random_quads(y, N):
    """IV-40 to IV-42: quadruplet amounts of a random distribution with coordination fractions y."""
    n = np.empty(9)
    for q, quad in enumerate(pe.QUADS):
        c1, c2, a1, a2 = quad
        sym = (2 if c1 != c2 else 1) * (2 if a1 != a2 else 1)
        n[q] = N * sym * y[c1] * y[c2] * y[a1] * y[a2]
    return n


def _temkin(n, p):
    nion = pe._ion_amounts(n, p.Z)
    cat, an = nion[:2], nion[2:]
    return -pe._R * (np.sum(cat * np.log(cat / cat.sum())) + np.sum(an * np.log(an / an.sum())))


def test_entropy_reduces_to_temkin_when_ideal_and_uniform():
    Z = np.where(pe._COUNT > 0, 6.0, 0.0)
    uniform = replace(pe._DEFAULT, Z=Z, zeta=np.full(4, 6.0))
    for y in ({"Na": 0.3, "Si": 0.7, "F": 0.6, "O": 0.4}, {"Na": 0.9, "Si": 0.1, "F": 0.05, "O": 0.95}):
        n = _random_quads(y, 2.5)
        assert n.sum() == pytest.approx(2.5, rel=1e-14)
        assert pe._entropy(n, uniform) == pytest.approx(_temkin(n, uniform), rel=1e-12)


def test_temkin_check_can_fail():
    # The same random quadruplets with the real Z and zeta are not Temkin, so the check above has teeth.
    y = {"Na": 0.3, "Si": 0.7, "F": 0.6, "O": 0.4}
    n = _random_quads(y, 2.5)
    s, t = pe._entropy(n, pe._DEFAULT), _temkin(n, pe._DEFAULT)
    assert abs(s - t) > 1e-3 * abs(t)


def test_common_anion_edge_ignores_weight_and_reciprocal_reading():
    rng = np.random.default_rng(11)
    for _ in range(50):
        n = np.zeros(9)
        n[[0, 1, 4]] = rng.random(3)
        for T in TEMPS:
            g = pe.gibbs(n, T, weight=0.5)
            assert pe.gibbs(n, T, weight=1.0) == g
            assert pe.gibbs(n, T, reciprocal_dg0="half") == g


def test_weight_and_reading_matter_inside_the_square():
    rng = np.random.default_rng(3)
    n = rng.random(9)
    T = 1500.0
    assert abs(pe.gibbs(n, T, weight=0.5) - pe.gibbs(n, T, weight=1.0)) > 1.0
    diff = pe.gibbs(n, T) - pe.gibbs(n, T, reciprocal_dg0="half")
    assert diff == pytest.approx(0.5 * n[8] * (209.2 + 0.9623 * T), rel=1e-9)


def test_excess_terms_match_transcription():
    cond = json.loads(pe._CONDITIONS.read_text(encoding="utf-8"))["parameters"]["liquid_excess"]
    T = 1700.0
    # On the Na2O-SiO2 edge only LC-18 acts; rebuild it from the transcribed term list.
    n = np.zeros(9)
    n[[2, 3, 5]] = [0.4, 0.25, 0.35]
    x = n / n.sum()
    var = {"chi_SiNa/O2": x[3] / x[[2, 3, 5]].sum(), "chi_NaSi/O2": x[2] / x[[2, 3, 5]].sum()}
    d = sum((t["a"] + t["b_per_K"] * T) * var[t["variable"]] ** t["power"]
            for t in cond["eq18_terms"] if "variable" in t)
    assert pe._excess(n, T, pe._DEFAULT, 0.5, True, True) == pytest.approx(0.5 * n[5] * d, rel=1e-12)


def test_finite_and_continuous_with_zero_amounts():
    base = np.array([1.0, 0.0, 0.5, 0.0, 0.3, 0.0, 0.0, 0.0, 0.0])
    cases = [base] + [np.eye(9)[q] for q in range(9)] + [np.array([0, 0, 0, 0, 0, 1.0, 0, 0, 2.0])]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for n in cases:
            for T in TEMPS:
                for w in (0.5, 1.0):
                    g0 = pe.gibbs(n, T, weight=w)
                    assert math.isfinite(g0)
                    eps = np.where(n == 0, 1e-14, 0.0)
                    assert pe.gibbs(n + eps, T, weight=w) == pytest.approx(g0, abs=1e-5)
