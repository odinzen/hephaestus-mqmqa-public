"""Gibbs energy of the Na-Si-F-O MQMQA liquid, written from two papers only.

Sources: Pelton, Chartrand and Eriksson, Metall. Mater. Trans. A 32 (2001) 1409
(MQM Part IV, equation numbers "IV-n" below), and Lambotte and Chartrand,
J. Chem. Thermodyn. 43 (2011) 1678 ("LC-n"), the latter through its transcription
in conditions.json. No other implementation was consulted, so this file can serve
as an independent check on another code's energy.

Ions: A = Na+ (q 1), B = Si4+ (q 4) on the cation sublattice; X = F- (q 1),
Y = O2- (q 2) on the anion sublattice. R = 8.31451 J/(mol K).
"""

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_R = 8.31451

_CONDITIONS = Path(__file__).with_name("conditions.json")

QUADS = [
    ("Na", "Na", "F", "F"),
    ("Si", "Si", "F", "F"),
    ("Na", "Na", "O", "O"),
    ("Si", "Si", "O", "O"),
    ("Na", "Si", "F", "F"),
    ("Na", "Si", "O", "O"),
    ("Na", "Na", "F", "O"),
    ("Si", "Si", "F", "O"),
    ("Na", "Si", "F", "O"),
]
_NA2F2, _SI2F2, _NA2O2, _SI2O2, _NASIF2, _NASIO2, _NA2FO, _SI2FO, _NASIFO = range(9)

_IONS = ("Na", "Si", "F", "O")
_NA, _SI, _F, _O = range(4)
_CHARGE = np.array([1.0, 4.0, 1.0, 2.0])
_PAIRS = (("Na", "F"), ("Na", "O"), ("Si", "F"), ("Si", "O"))


def _label(q):
    c1, c2, a1, a2 = q
    cat = c1 + "2" if c1 == c2 else c1 + c2
    an = a1 + "2" if a1 == a2 else a1 + a2
    return cat + "/" + an


# Ions per quadruplet (IV-4, IV-5) and FNN pairs per quadruplet (the four edges
# of the square in IV Fig. 1, which is what IV-20 and LC-A.3 count).
_COUNT = np.zeros((9, 4))
_PAIRCOUNT = np.zeros((9, 4))
for _q, (_c1, _c2, _a1, _a2) in enumerate(QUADS):
    for _s in (_c1, _c2, _a1, _a2):
        _COUNT[_q, _IONS.index(_s)] += 1
    for _c in (_c1, _c2):
        for _a in (_a1, _a2):
            _PAIRCOUNT[_q, _PAIRS.index((_c, _a))] += 1
# Number of distinguishable arrangements, the 1, 2, 4 prefactors of IV-39 and LC-A.8.
_SYM = np.array([(2 if c1 != c2 else 1) * (2 if a1 != a2 else 1) for c1, c2, a1, a2 in QUADS], float)


# Printed coefficients, kept as data so that the rounding estimate in predict.py can move each
# within its last printed digit. LC-18 and LC-20 as (anion, p, q, a, b): (a + b T) chi_NaSi^p
# chi_SiNa^q, with chi_NaSi the Na-side variable (X_Na2 in its numerator); p = q = 0 is the
# Delta g deg. The order is build_case.EXCESS's, so one perturbation key moves both files.
EXCESS = (("O", 0, 0, -71128.0, 2.0920), ("O", 0, 1, -68231.8, 11.5897), ("O", 0, 2, 64852.0, 0.4184),
          ("O", 0, 3, -10041.6, 0.0), ("O", 1, 0, 0.0, -7.1128), ("O", 2, 0, -4184.0, 0.0),
          ("F", 0, 0, -40815.8, 1.8075), ("F", 1, 0, 1344.5, 0.0))
SIDE_COEF = {"eq21_a": 209.2, "eq21_b": 0.9623, "eq21_naf": -3347.2, "eq21_naf3_T": 1.4644,
             "eq21_sio": -5020.8, "eq22_a": -6276.0, "eq22_b": -7.3220}


@dataclass(frozen=True)
class _Params:
    Z: np.ndarray       # (9, 4) SNN coordination of each ion in each quadruplet, 0 if absent
    zeta: np.ndarray    # (4,) per FNN pair, order of _PAIRS
    side: dict = None   # SIDE_COEF, or a perturbed copy
    exc: tuple = EXCESS
    liquids: dict = None  # pure-liquid (H298, S298, Cp segments); None means Table 1 as printed


def _load_params():
    cond = json.loads(_CONDITIONS.read_text(encoding="utf-8"))
    table = cond["parameters"]["liquid_coordination_numbers"]["quadruplets"]
    Z = np.zeros((9, 4))
    for q, quad in enumerate(QUADS):
        row = table[_label(quad)]
        for s in set(quad):
            Z[q, _IONS.index(s)] = row["Z_" + s]
    reciprocal_neutral(Z)
    # LC-A.4 (= LC-12): zeta from the unary quadruplet of each pair.
    zeta = np.empty(4)
    for p, (c, a) in enumerate(_PAIRS):
        q = QUADS.index((c, c, a, a))
        zc, za = Z[q, _IONS.index(c)], Z[q, _IONS.index(a)]
        zeta[p] = 2 * zc * za / (zc + za)
    return _Params(Z=Z, zeta=zeta, side=dict(SIDE_COEF)), cond["parameters"]["pure_phases"]["data"]


def reciprocal_neutral(Z):
    """Z_O of NaSi/FO from LC-6 (IV-22). The printed set (2, 7.9204, 12.4375, 2.1630) misses the
    neutrality condition by 1.9e-5; Z_O alone can meet it within its last printed digit
    (2.163044), so it is derived and the other three are kept as printed."""
    r = _NASIFO
    Z[r, _O] = 2.0 / (1.0 / Z[r, _NA] + 4.0 / Z[r, _SI] - 1.0 / Z[r, _F])


def params(Z=None, side=None, exc=None, liquids=None):
    """A parameter set for gibbs(): the printed one with any of Z, the side coefficients, the
    LC-18/20 coefficients or the pure-liquid data replaced."""
    Zp = _DEFAULT.Z.copy() if Z is None else np.array(Z, float)
    zeta = np.empty(4)
    for p, (c, a) in enumerate(_PAIRS):
        q = QUADS.index((c, c, a, a))
        zc, za = Zp[q, _IONS.index(c)], Zp[q, _IONS.index(a)]
        zeta[p] = 2 * zc * za / (zc + za)
    return _Params(Z=Zp, zeta=zeta, side=dict(SIDE_COEF if side is None else side),
                   exc=EXCESS if exc is None else tuple(exc), liquids=liquids)


_DEFAULT, _TABLE1 = _load_params()


# ---------------------------------------------------------------- pure liquids

_TERM = re.compile(r"([+-]?)(\d+(?:\.\d*)?(?:e[+-]?\d+)?)(\*T(?:\^(-?\d+(?:\.\d+)?))?)?")


def _parse_cp(expr):
    """Table 1 Cp string -> [(coefficient, power of T)]; refuses anything it cannot read."""
    s = expr.replace(" ", "")
    terms, pos = [], 0
    while pos < len(s):
        m = _TERM.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError(f"unreadable Cp expression {expr!r} at {s[pos:]!r}")
        sign = -1.0 if m.group(1) == "-" else 1.0
        power = 0.0 if not m.group(3) else float(m.group(4) or 1)
        terms.append((sign * float(m.group(2)), power))
        pos = m.end()
    return terms


def _cp_integrals(terms, a, b):
    """Analytic integrals of Cp dT and Cp/T dT from a to b."""
    h = s = 0.0
    for c, p in terms:
        h += c * (math.log(b / a) if p == -1 else (b ** (p + 1) - a ** (p + 1)) / (p + 1))
        s += c * (math.log(b / a) if p == 0 else (b ** p - a ** p) / p)
    return h, s


def _segments(name):
    entry = _TABLE1[name]
    segs = [(seg["T_range_K"][0], seg["T_range_K"][1], _parse_cp(seg["Cp_J_per_mol_K"]))
            for seg in entry["cp"]]
    # Table 1 footnote a: Cp is held at its value at the last printed limit.
    hi = segs[-1][1]
    cp_hi = sum(c * hi ** p for c, p in segs[-1][2])
    segs.append((hi, math.inf, [(cp_hi, 0.0)]))
    return entry["dH298_J"], entry["S298_J_K"], segs


_LIQUID_NAME = {"Na2O": "Na2O(l)", "SiO2": "SiO2(l)", "NaF": "NaF(l)", "SiF4": "SiF4(l)"}
_LIQUIDS = {k: _segments(v) for k, v in _LIQUID_NAME.items()}


def pure_liquid_G(name, T, liquids=None):
    """G = H298 + int Cp dT - T (S298 + int Cp/T dT), J per mole of formula; Cp integrated analytically."""
    h298, s298, segs = (liquids or _LIQUIDS)[name]
    t0 = 298.15
    dh = ds = 0.0
    if T >= t0:
        for lo, hi, terms in segs:
            a, b = max(lo, t0), min(hi, T)
            if b > a:
                h, s = _cp_integrals(terms, a, b)
                dh, ds = dh + h, ds + s
    else:
        # Below 298.15 K the first printed range is carried down.
        h, s = _cp_integrals(segs[0][2], t0, T)
        dh, ds = h, s
    return h298 + dh - T * (s298 + ds)


# Formula of the pure liquid at each unary corner and its charge equivalents per formula.
_UNARY = {_NA2F2: ("NaF", 1.0), _SI2F2: ("SiF4", 4.0), _NA2O2: ("Na2O", 2.0), _SI2O2: ("SiO2", 4.0)}


# ---------------------------------------------------------------- composition

def _ion_amounts(n, Z):
    # IV-15, IV-16: each ion counts 1/Z of itself per quadruplet it sits in.
    with np.errstate(divide="ignore", invalid="ignore"):
        per = np.where(_COUNT > 0, _COUNT / np.where(Z > 0, Z, 1.0), 0.0)
    return per.T @ n


def element_amounts(n):
    n = np.asarray(n, float)
    amt = _ion_amounts(n, _DEFAULT.Z)
    return dict(zip(_IONS, amt))


def _coordination_fractions(n):
    # IV-4, IV-5, IV-9, IV-10: Z_i n_i is the number of quadruplets i sits in,
    # counted per ion, and their sum on either sublattice is twice the quadruplet total.
    return (_COUNT.T @ n) / (2.0 * n.sum())


def _safe_log(x):
    return np.log(np.where(x > 0, x, 1.0))


def _entropy(n, p):
    """Configurational entropy in J/K: IV-39 with its second and third terms replaced by LC-A.2-A.8."""
    # no cast to float: liquid.py differentiates this by complex step
    n = np.asarray(n)
    N = n.sum()
    Xq = n / N
    nion = _ion_amounts(n, p.Z)
    site = np.empty(4, dtype=n.dtype)
    site[:2] = nion[:2] / nion[:2].sum()
    site[2:] = nion[2:] / nion[2:].sum()
    first = np.sum(np.where(nion > 0, nion * _safe_log(site), 0.0))

    Y = _coordination_fractions(n)
    pair_frac = (_PAIRCOUNT.T @ Xq) / 4.0          # IV-21, unadjusted pair fractions

    # LC-A.3, A.5, A.6: the zeta-weighted pairs, used only in the second term.
    nstar = (_PAIRCOUNT.T @ n) / p.zeta
    xstar = nstar / nstar.sum()
    F = {s: 0.0 for s in _IONS}
    for k, (c, a) in enumerate(_PAIRS):
        F[c] += xstar[k]
        F[a] += xstar[k]
    ff = np.array([F[c] * F[a] for c, a in _PAIRS])
    second = np.sum(np.where(nstar > 0, nstar * (_safe_log(xstar) - _safe_log(ff)), 0.0))

    # LC-A.8: exponent 3/4 per FNN pair and 1/2 per ion in the quadruplet, where IV-39 had 1 and 1.
    ln_ref = (np.log(_SYM) + 0.75 * (_PAIRCOUNT @ _safe_log(pair_frac))
              - 0.5 * (_COUNT @ _safe_log(Y)))
    third = np.sum(np.where(n > 0, n * (_safe_log(Xq) - ln_ref), 0.0))

    return -_R * (first + second + third)


# ---------------------------------------------------------------- energies

def _dg0(T, eq21, p=None):
    """Composition-independent parts (the Delta g deg of IV-32, IV-36)."""
    p = p or _DEFAULT
    c = p.side
    const = {an: a + b * T for an, pe, qe, a, b in p.exc if pe == qe == 0}
    return {
        "NaSi/F2": const["F"],                # LC-20 constant
        "NaSi/O2": const["O"],                # LC-18 constant
        "Na2/FO": 0.0,                        # ideal (LC conclusions)
        "Si2/FO": 0.0,
        "NaSi/FO": (c["eq21_a"] + c["eq21_b"] * T) if eq21 else 0.0,   # LC-21 constant
    }


def _standard_g(T, p, dg0, reciprocal_dg0):
    Z = p.Z
    g = np.zeros(9)
    for q, (formula, equiv) in _UNARY.items():
        # IV-25: g deg = (2 q_A / Z^A) times the pure component per charge equivalent.
        cat = _IONS.index(QUADS[q][0])
        g[q] = 2 * _CHARGE[cat] / Z[q, cat] * pure_liquid_G(formula, T, p.liquids) / equiv

    # IV-33 (common anion) and IV-35 (common cation).
    g[_NASIF2] = 0.5 * (Z[_NA2F2, _NA] / Z[_NASIF2, _NA] * g[_NA2F2]
                        + Z[_SI2F2, _SI] / Z[_NASIF2, _SI] * g[_SI2F2] + dg0["NaSi/F2"])
    g[_NASIO2] = 0.5 * (Z[_NA2O2, _NA] / Z[_NASIO2, _NA] * g[_NA2O2]
                        + Z[_SI2O2, _SI] / Z[_NASIO2, _SI] * g[_SI2O2] + dg0["NaSi/O2"])
    g[_NA2FO] = 0.5 * (Z[_NA2F2, _F] / Z[_NA2FO, _F] * g[_NA2F2]
                       + Z[_NA2O2, _O] / Z[_NA2FO, _O] * g[_NA2O2] + dg0["Na2/FO"])
    g[_SI2FO] = 0.5 * (Z[_SI2F2, _F] / Z[_SI2FO, _F] * g[_SI2F2]
                       + Z[_SI2O2, _O] / Z[_SI2FO, _O] * g[_SI2O2] + dg0["Si2/FO"])

    # IV-37 for the reciprocal quadruplet.
    r = _NASIFO
    zA, zB, zX, zY = Z[r, _NA], Z[r, _SI], Z[r, _F], Z[r, _O]
    qA, qB, qX, qY = _CHARGE
    ideal = (qX * Z[_NA2F2, _NA] / (2 * zA * zX) * g[_NA2F2]
             + qX * Z[_SI2F2, _SI] / (2 * zB * zX) * g[_SI2F2]
             + qY * Z[_NA2O2, _NA] / (2 * zA * zY) * g[_NA2O2]
             + qY * Z[_SI2O2, _SI] / (2 * zB * zY) * g[_SI2O2]) / (qX / zX + qY / zY)
    edges = 0.25 * (Z[_NASIF2, _F] / zX * dg0["NaSi/F2"] + Z[_NASIO2, _O] / zY * dg0["NaSi/O2"]
                    + Z[_NA2FO, _NA] / zA * dg0["Na2/FO"] + Z[_SI2FO, _SI] / zB * dg0["Si2/FO"])
    # Two readings exist because Part IV is not self-consistent here. IV-37 as printed adds
    # Delta g deg_AB/XY in full, but reaction IV-36 (1/2 of four quadruplets -> 2 ABXY) puts
    # only half of its Delta g on each ABXY, and IV-38 applies the composition-dependent part
    # as 1/2 n_ABXY (Delta g - Delta g deg). The binary analogue IV-33 also carries the half.
    if reciprocal_dg0 == "printed":
        recip = dg0["NaSi/FO"]
    elif reciprocal_dg0 == "half":
        recip = 0.5 * dg0["NaSi/FO"]
    else:
        raise ValueError(f"reciprocal_dg0 must be 'printed' or 'half', not {reciprocal_dg0!r}")
    g[r] = ideal + edges + recip
    return g


def _ratio(num, den):
    # A zero denominator means every quadruplet the chi multiplies is absent (for weight > 0).
    return num / den if den > 0 else 0.0


def _excess(n, T, p, weight, eq21, eq22):
    """The (Delta g - Delta g deg) terms of IV-38."""
    Z = p.Z
    X = n / n.sum()
    w = weight
    fo = w * (X[_NA2FO] + X[_NASIFO] + X[_SI2FO])
    # LC-9 / LC-A.9: the Kohler chi of IV-46 with the XY quadruplets added at weight w.
    den_o = X[_NA2O2] + X[_NASIO2] + X[_SI2O2] + fo
    den_f = X[_NA2F2] + X[_NASIF2] + X[_SI2F2] + fo
    chi_sina_o2 = _ratio(X[_SI2O2] + w * X[_SI2FO], den_o)
    chi_nasi_o2 = _ratio(X[_NA2O2] + w * X[_NA2FO], den_o)
    chi_nasi_f2 = _ratio(X[_NA2F2] + w * X[_NA2FO], den_f)
    chi_sina_f2 = _ratio(X[_SI2F2] + w * X[_SI2FO], den_f)
    chi = {"O": (chi_nasi_o2, chi_sina_o2), "F": (chi_nasi_f2, chi_sina_f2)}
    d = {"O": 0.0, "F": 0.0}
    for an, pe, qe, a, b in p.exc:
        if pe or qe:           # LC-18 and LC-20 without their constants
            d[an] = d[an] + (a + b * T) * chi[an][0] ** pe * chi[an][1] ** qe
    d_o2, d_f2 = d["O"], d["F"]

    if eq22:
        # LC-22, the last term of IV-46 with k = 1: g Y_F chi^3, Y_F from IV-12.
        y_f = _coordination_fractions(n)[_F]
        d_o2 += (p.side["eq22_a"] + p.side["eq22_b"] * T) * y_f * chi_sina_o2 ** 3
    # LC-21 without its constant, in the IV-49 form (powers of quadruplet fractions).
    c = p.side
    d_fo = (c["eq21_naf"] * X[_NA2F2] + c["eq21_naf3_T"] * T * X[_NA2F2] ** 3
            + c["eq21_sio"] * X[_SI2O2]) if eq21 else 0.0

    # IV-38: each binary term also acts on the ABXY quadruplets, weighted by the Z ratio.
    share_f2 = n[_NASIF2] + Z[_NASIF2, _F] / 2 * n[_NASIFO] / Z[_NASIFO, _F]
    share_o2 = n[_NASIO2] + Z[_NASIO2, _O] / 2 * n[_NASIFO] / Z[_NASIFO, _O]
    return 0.5 * share_f2 * d_f2 + 0.5 * share_o2 * d_o2 + 0.5 * n[_NASIFO] * d_fo


def _gibbs(n, T, p, weight, eq21, eq22, reciprocal_dg0):
    n = np.asarray(n, float)
    if n.shape != (9,) or np.any(n < 0) or n.sum() <= 0:
        raise ValueError("n must be nine non-negative amounts with a positive total")
    g0 = _standard_g(T, p, _dg0(T, eq21, p), reciprocal_dg0)
    return float(n @ g0 + _excess(n, T, p, weight, eq21, eq22) - T * _entropy(n, p))


def gibbs_any(n, T, weight=0.5, eq21=True, eq22=True, reciprocal_dg0="printed", params=None):
    """gibbs() without the float cast or argument checks, for complex-step derivatives."""
    p = params or _DEFAULT
    g0 = _standard_g(T, p, _dg0(T, eq21, p), reciprocal_dg0)
    return n @ g0 + _excess(n, T, p, weight, eq21, eq22) - T * _entropy(n, p)


def gibbs(n, T, weight=0.5, eq21=True, eq22=True, reciprocal_dg0="printed", params=None):
    """G in J for quadruplet amounts n (order of QUADS) at T in K."""
    return _gibbs(n, T, params or _DEFAULT, weight, eq21, eq22, reciprocal_dg0)
