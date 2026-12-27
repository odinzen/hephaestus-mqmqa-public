"""Gibbs energy of the Na,Mg//Cl,I MQMQA liquid of Alders et al. (2025), from the papers only.

Sources: Pelton, Chartrand and Eriksson, Metall. Mater. Trans. A 32 (2001) 1409 (MQM Part IV,
"IV-n"), which Alders et al. cite for their liquid, and the Lambotte and Chartrand (2011)
modifications (the entropy of their Appendix A and the reciprocal chi of their Eq. A.9) as
already written in ../paper_energy.py, which is taken as the post-2011 model. The printed
parameters come from conditions.json. No other implementation was consulted.

What the paper does not print is filled as follows (each choice is listed in ASSUMPTIONS.md):
- Z of the reciprocal NaMg/ClI quadruplet: the Part IV default, IV-23 and IV-24.
- zeta: LC-A.4 from the unary quadruplets, as in ../paper_energy.py.
- Eqs. 15 and 16 (Delta g^0 of NaMg/ClI tagged (NaCl) and (NaI)): `recip` "constant" (the
  superscript 0 read as power 0 of X_A2/X2 in IV-49, so both are constants) or "first" (read as
  the first-order IV-49 coefficients of X_Na2/Cl2 and X_Na2/I2).
- Eq. 17 (Delta g^001 NaMg/ClCl(I)): the last term of IV-46 with exponents 0, 0, 1, g Y_I.
- The anion-binary chi (Eqs. 13, 14): `anion_chi` "first" puts the first-written anion's A2/Y2
  quadruplet in the numerator (chi_NaNa/ICl has Na2/I2), "second" the other.
- NaCl(l) prints two rows, both [1074-2500]; the first repeats the solid's, so it is taken for
  298-1074 K (the MgI2(l) pattern). NaI(l) prints one row, [934-3400]; it is carried down to
  298 K, as any first range is (the solid's row there would melt NaI near 1300 K). Cp is
  a + bT + cT^-2 + dT^2 + eT^(-1/2): Eq. 2 prints dT^2 (the Table 2 header's dT does not fit
  the magnitudes of d), and both print eT^(1/2), but with e = 399.177 that gives MgCl2(s) a Cp
  of 6900 J/(mol K) at 300 K and 71 J/(mol K) with T^(-1/2), so the exponent is read as -1/2. Beyond the last printed range the last row is carried on.

Ions: Na+ (1), Mg2+ (2) | Cl- (1), I- (1). R = 8.31451 J/(mol K).
"""
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

R = 8.31451
HERE = Path(__file__).resolve().parent
COND = json.loads((HERE / "conditions.json").read_text(encoding="utf-8"))

IONS = ("Na", "Mg", "Cl", "I")
NA, MG, CL, I_ = range(4)
CHARGE = np.array([1.0, 2.0, 1.0, 1.0])
QUADS = [("Na", "Na", "Cl", "Cl"), ("Mg", "Mg", "Cl", "Cl"), ("Na", "Na", "I", "I"),
         ("Mg", "Mg", "I", "I"), ("Na", "Mg", "Cl", "Cl"), ("Na", "Mg", "I", "I"),
         ("Na", "Na", "Cl", "I"), ("Mg", "Mg", "Cl", "I"), ("Na", "Mg", "Cl", "I")]
NA2CL2, MG2CL2, NA2I2, MG2I2, NAMGCL2, NAMGI2, NA2CLI, MG2CLI, NAMGCLI = range(9)
PAIRS = (("Na", "Cl"), ("Na", "I"), ("Mg", "Cl"), ("Mg", "I"))

COUNT = np.zeros((9, 4))
PAIRCOUNT = np.zeros((9, 4))
for _q, (_c1, _c2, _a1, _a2) in enumerate(QUADS):
    for _s in (_c1, _c2, _a1, _a2):
        COUNT[_q, IONS.index(_s)] += 1
    for _c in (_c1, _c2):
        for _a in (_a1, _a2):
            PAIRCOUNT[_q, PAIRS.index((_c, _a))] += 1
SYM = np.array([(2 if c1 != c2 else 1) * (2 if a1 != a2 else 1) for c1, c2, a1, a2 in QUADS], float)


# ---------------------------------------------------------------- printed numbers

def num(s):
    """A printed number: thousands commas, 'x 10^n', blanks as zero."""
    s = str(s).strip().replace(",", "").replace(" ", "")
    if not s:
        return 0.0
    m = re.fullmatch(r"([+-]?[\d.]+)x10\^([+-]?\d+)", s)
    return float(m.group(1)) * 10.0 ** int(m.group(2)) if m else float(s)


def _excess_terms():
    lx = COND["parameters"]["liquid_excess"]
    out = {}
    for key, quad in (("eq11_terms", "NaMg/Cl2"), ("eq12_terms", "NaMg/I2"),
                      ("eq13_terms", "Na2/ClI"), ("eq14_terms", "Mg2/ClI")):
        out[quad] = [(t["variable"], t.get("power", 0), num(t["a"]), num(t["b_per_K"])) for t in lx[key]]
    return out


def default_reciprocal_Z(Z):
    """IV-23 and IV-24 for NaMg/ClI from the four binary quadruplets around it."""
    q = CHARGE
    zx_ab_x2, za_ab_x2, zb_ab_x2 = Z[NAMGCL2, CL], Z[NAMGCL2, NA], Z[NAMGCL2, MG]
    zy_ab_y2, za_ab_y2, zb_ab_y2 = Z[NAMGI2, I_], Z[NAMGI2, NA], Z[NAMGI2, MG]
    za_a2_xy, zx_a2_xy, zy_a2_xy = Z[NA2CLI, NA], Z[NA2CLI, CL], Z[NA2CLI, I_]
    zb_b2_xy, zx_b2_xy, zy_b2_xy = Z[MG2CLI, MG], Z[MG2CLI, CL], Z[MG2CLI, I_]
    F = (q[CL] / zx_ab_x2 + q[I_] / zy_ab_y2 + q[NA] / za_a2_xy + q[MG] / zb_b2_xy) / 8.0
    z = np.zeros(4)
    z[NA] = 1.0 / ((zx_ab_x2 / (q[CL] * za_ab_x2) + zy_ab_y2 / (q[I_] * za_ab_y2)) * F)
    z[MG] = 1.0 / ((zx_ab_x2 / (q[CL] * zb_ab_x2) + zy_ab_y2 / (q[I_] * zb_ab_y2)) * F)
    z[CL] = 1.0 / ((za_a2_xy / (q[NA] * zx_a2_xy) + zb_b2_xy / (q[MG] * zx_b2_xy)) * F)
    z[I_] = 1.0 / ((za_a2_xy / (q[NA] * zy_a2_xy) + zb_b2_xy / (q[MG] * zy_b2_xy)) * F)
    return z


def _z_table():
    Z = np.zeros((9, 4))
    for row in COND["parameters"]["liquid_coordination_numbers"]["rows_as_printed"]:
        quad = (row["A"], row["B"], row["X"], row["Y"])
        k = QUADS.index(quad)
        for ion, key in ((row["A"], "ZA"), (row["B"], "ZB"), (row["X"], "ZX"), (row["Y"], "ZY")):
            Z[k, IONS.index(ion)] = float(row[key])
    Z[NAMGCLI] = default_reciprocal_Z(Z)
    return Z


def _cp_rows(name):
    return [(num(c["a"]), num(c["b"]), num(c["c"]), num(c["d"]), num(c["e"]), c["T_range_K"])
            for c in COND["parameters"]["pure_phases"]["data"][name]["cp"]]


def _range(s):
    lo, hi = s.strip("[] ").split("-")
    return float(lo), float(hi)


def phase_data(name, perturb=None):
    """(H298, S298, [(lo, hi, (a, b, c, d, e))]) with the gaps filled as the module doc says."""
    d = COND["parameters"]["pure_phases"]["data"][name]
    rows = _cp_rows(name)
    segs = []
    if name == "NaCl(l)":       # both rows printed [1074-2500]; the first is the solid's
        segs = [(298.15, 1074.0, rows[0][:5]), (1074.0, math.inf, rows[1][:5])]
    else:
        for k, r in enumerate(rows):
            lo, hi = _range(r[5])
            segs.append((298.15 if k == 0 else lo, math.inf if k == len(rows) - 1 else hi, r[:5]))
    h, s = num(d["dH298_J"]), num(d["S298_J_K"])
    if perturb:
        h, s, segs = perturb(name, h, s, segs)
    return h, s, segs


def _int(coef, a, b):
    """Integrals of Cp dT and Cp/T dT from a to b for Cp = A + B T + C T^-2 + D T^2 + E T^-0.5."""
    A, B, C, D, E = coef
    h = (A * (b - a) + B * (b * b - a * a) / 2 - C * (1 / b - 1 / a) + D * (b ** 3 - a ** 3) / 3
         + E * 2 * (b ** 0.5 - a ** 0.5))
    s = (A * math.log(b / a) + B * (b - a) - C * (b ** -2 - a ** -2) / 2 + D * (b * b - a * a) / 2
         - E * 2 * (b ** -0.5 - a ** -0.5))
    return h, s


def gibbs_phase(data, T):
    h298, s298, segs = data
    dh = ds = 0.0
    for lo, hi, coef in segs:
        a, b = max(lo, 298.15), min(hi, T)
        if b > a:
            h, s = _int(coef, a, b)
            dh, ds = dh + h, ds + s
    return h298 + dh - T * (s298 + ds)


@dataclass
class Params:
    Z: np.ndarray = field(default_factory=_z_table)
    exc: dict = field(default_factory=_excess_terms)
    recip_ncl: float = -3000.0      # Eq. 15
    recip_nai: float = -3000.0      # Eq. 16
    tern_i: float = -3000.0         # Eq. 17
    liquids: dict = None            # name -> phase_data tuple

    def __post_init__(self):
        if self.liquids is None:
            self.liquids = {n: phase_data(n) for n in ("NaCl(l)", "MgCl2(l)", "NaI(l)", "MgI2(l)")}
        self.zeta = np.empty(4)
        for p, (c, a) in enumerate(PAIRS):
            q = QUADS.index((c, c, a, a))
            zc, za = self.Z[q, IONS.index(c)], self.Z[q, IONS.index(a)]
            self.zeta[p] = 2 * zc * za / (zc + za)


@dataclass(frozen=True)
class Reading:
    weight: float = 0.5
    reciprocal_dg0: str = "printed"     # IV-37 as printed, or "half"
    recip: str = "constant"             # Eqs. 15, 16
    anion_chi: str = "first"            # Eqs. 13, 14


# ---------------------------------------------------------------- composition

def ion_amounts(n, Z):
    per = np.where(COUNT > 0, COUNT / np.where(Z > 0, Z, 1.0), 0.0)
    return per.T @ n


def coordination_fractions(n):
    return (COUNT.T @ n) / (2.0 * n.sum())


def _safe_log(x):
    return np.log(np.where(x > 0, x, 1.0))


def entropy(n, p):
    """IV-39 with its second and third terms replaced by LC-A.2-A.8 (as ../paper_energy.py)."""
    N = n.sum()
    Xq = n / N
    nion = ion_amounts(n, p.Z)
    site = np.empty(4, dtype=n.dtype)
    site[:2] = nion[:2] / nion[:2].sum()
    site[2:] = nion[2:] / nion[2:].sum()
    first = np.sum(np.where(nion > 0, nion * _safe_log(site), 0.0))
    Y = coordination_fractions(n)
    pair_frac = (PAIRCOUNT.T @ Xq) / 4.0
    nstar = (PAIRCOUNT.T @ n) / p.zeta
    xstar = nstar / nstar.sum()
    Fs = {s: 0.0 for s in IONS}
    for k, (c, a) in enumerate(PAIRS):
        Fs[c] = Fs[c] + xstar[k]
        Fs[a] = Fs[a] + xstar[k]
    ff = np.array([Fs[c] * Fs[a] for c, a in PAIRS])
    second = np.sum(np.where(nstar > 0, nstar * (_safe_log(xstar) - _safe_log(ff)), 0.0))
    ln_ref = np.log(SYM) + 0.75 * (PAIRCOUNT @ _safe_log(pair_frac)) - 0.5 * (COUNT @ _safe_log(Y))
    third = np.sum(np.where(n > 0, n * (_safe_log(Xq) - ln_ref), 0.0))
    return -R * (first + second + third)


# ---------------------------------------------------------------- energies

_UNARY = {NA2CL2: ("NaCl(l)", 1.0), MG2CL2: ("MgCl2(l)", 2.0), NA2I2: ("NaI(l)", 1.0), MG2I2: ("MgI2(l)", 2.0)}


def _dg0(T, p):
    return {quad: sum(a + b * T for var, pw, a, b in terms if var == "none")
            for quad, terms in p.exc.items()}


def standard_g(T, p, rd, dg0):
    Z = p.Z
    g = np.zeros(9)
    for q, (name, equiv) in _UNARY.items():
        cat = IONS.index(QUADS[q][0])
        g[q] = 2 * CHARGE[cat] / Z[q, cat] * gibbs_phase(p.liquids[name], T) / equiv
    g[NAMGCL2] = 0.5 * (Z[NA2CL2, NA] / Z[NAMGCL2, NA] * g[NA2CL2]
                        + Z[MG2CL2, MG] / Z[NAMGCL2, MG] * g[MG2CL2] + dg0["NaMg/Cl2"])
    g[NAMGI2] = 0.5 * (Z[NA2I2, NA] / Z[NAMGI2, NA] * g[NA2I2]
                       + Z[MG2I2, MG] / Z[NAMGI2, MG] * g[MG2I2] + dg0["NaMg/I2"])
    g[NA2CLI] = 0.5 * (Z[NA2CL2, CL] / Z[NA2CLI, CL] * g[NA2CL2]
                       + Z[NA2I2, I_] / Z[NA2CLI, I_] * g[NA2I2] + dg0["Na2/ClI"])
    g[MG2CLI] = 0.5 * (Z[MG2CL2, CL] / Z[MG2CLI, CL] * g[MG2CL2]
                       + Z[MG2I2, I_] / Z[MG2CLI, I_] * g[MG2I2] + dg0["Mg2/ClI"])
    r = NAMGCLI
    zA, zB, zX, zY = Z[r]
    qA, qB, qX, qY = CHARGE
    ideal = (qX * Z[NA2CL2, NA] / (2 * zA * zX) * g[NA2CL2] + qX * Z[MG2CL2, MG] / (2 * zB * zX) * g[MG2CL2]
             + qY * Z[NA2I2, NA] / (2 * zA * zY) * g[NA2I2] + qY * Z[MG2I2, MG] / (2 * zB * zY) * g[MG2I2]
             ) / (qX / zX + qY / zY)
    edges = 0.25 * (Z[NAMGCL2, CL] / zX * dg0["NaMg/Cl2"] + Z[NAMGI2, I_] / zY * dg0["NaMg/I2"]
                    + Z[NA2CLI, NA] / zA * dg0["Na2/ClI"] + Z[MG2CLI, MG] / zB * dg0["Mg2/ClI"])
    recip0 = (p.recip_ncl + p.recip_nai) if rd.recip == "constant" else 0.0
    g[r] = ideal + edges + (recip0 if rd.reciprocal_dg0 == "printed" else 0.5 * recip0)
    return g


def _ratio(num_, den):
    return num_ / den if den != 0 else 0.0 * num_


def chis(X, w):
    """LC-A.9 for the cation binaries and its mirror image for the anion binaries."""
    xy = w * (X[NA2CLI] + X[NAMGCLI] + X[MG2CLI])
    den_cl = X[NA2CL2] + X[NAMGCL2] + X[MG2CL2] + xy
    den_i = X[NA2I2] + X[NAMGI2] + X[MG2I2] + xy
    ab = w * (X[NAMGCL2] + X[NAMGCLI] + X[NAMGI2])
    den_na = X[NA2CL2] + X[NA2CLI] + X[NA2I2] + ab
    den_mg = X[MG2CL2] + X[MG2CLI] + X[MG2I2] + ab
    return {
        "chi_NaMg/ClCl": _ratio(X[NA2CL2] + w * X[NA2CLI], den_cl),
        "chi_MgNa/ClCl": _ratio(X[MG2CL2] + w * X[MG2CLI], den_cl),
        "chi_NaMg/II": _ratio(X[NA2I2] + w * X[NA2CLI], den_i),
        "chi_MgNa/II": _ratio(X[MG2I2] + w * X[MG2CLI], den_i),
        # anion side: numerator the A2/Y2 quadruplet of the first-written anion
        ("NaNa", "Cl"): _ratio(X[NA2CL2] + w * X[NAMGCL2], den_na),
        ("NaNa", "I"): _ratio(X[NA2I2] + w * X[NAMGI2], den_na),
        ("MgMg", "Cl"): _ratio(X[MG2CL2] + w * X[NAMGCL2], den_mg),
        ("MgMg", "I"): _ratio(X[MG2I2] + w * X[NAMGI2], den_mg),
    }


def _chi_of(var, c, rd):
    if var in c:
        return c[var]
    cat, an = var.split("_")[1].split("/")                    # e.g. chi_NaNa/ICl
    first = an[:2] if an[:2] in ("Cl",) else an[:1]
    if rd.anion_chi == "second":
        first = "I" if first == "Cl" else "Cl"
    return c[(cat, first)]


def excess(n, T, p, rd):
    Z = p.Z
    X = n / n.sum()
    c = chis(X, rd.weight)
    d = {}
    for quad, terms in p.exc.items():
        d[quad] = sum((a + b * T) * _chi_of(var, c, rd) ** pw for var, pw, a, b in terms if var != "none")
    d["NaMg/Cl2"] = d["NaMg/Cl2"] + p.tern_i * coordination_fractions(n)[I_]      # Eq. 17
    d_r = (p.recip_ncl * X[NA2CL2] + p.recip_nai * X[NA2I2]) if rd.recip == "first" else 0.0
    sh = {"NaMg/Cl2": n[NAMGCL2] + Z[NAMGCL2, CL] / 2 * n[NAMGCLI] / Z[NAMGCLI, CL],
          "NaMg/I2": n[NAMGI2] + Z[NAMGI2, I_] / 2 * n[NAMGCLI] / Z[NAMGCLI, I_],
          "Na2/ClI": n[NA2CLI] + Z[NA2CLI, NA] / 2 * n[NAMGCLI] / Z[NAMGCLI, NA],
          "Mg2/ClI": n[MG2CLI] + Z[MG2CLI, MG] / 2 * n[NAMGCLI] / Z[NAMGCLI, MG]}
    return sum(0.5 * sh[k] * d[k] for k in sh) + 0.5 * n[NAMGCLI] * d_r


def gibbs(n, T, p, rd):
    """G in J for quadruplet amounts n (QUADS order); complex-safe."""
    g0 = standard_g(T, p, rd, _dg0(T, p))
    return n @ g0 + excess(n, T, p, rd) - T * entropy(n, p)
