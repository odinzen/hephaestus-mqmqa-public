"""Write the Na2O-SiO2-NaF-SiF4 case of Lambotte and Chartrand (2011) as a uTDB file the engine reads.

    python validation/chi_weight/build_case.py

Everything comes from conditions.json (the transcription; the paper itself is not opened here).
Pure phases: Table 1, Cp integrated exactly into G = H - TS piece by piece, Cp held at its last
value above the last printed range (Table 1, footnote a). The liquid: the four pure liquids as
pair energies, the nine quadruplets' coordination numbers, the zeta of each pair (Eq. 12), and
the G-code terms of Eqs. 18 and 20. Eqs. 21 and 22 are not written: the engine has no slot for
a reciprocal term or for an anion's effect on a cation-mixing term, so predict.py adds them from
paper_energy.py.

`build(perturb=None)` returns the file text; `perturb(path, value, digits)` lets predict.py move
each printed number within its last digit.
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
COND = json.loads((HERE / "conditions.json").read_text())
OUT = HERE / "data" / "lambotte2011.utdb"
T_TOP = 6000.0

LIQUID = "LIQUID"
IONS = {"Na": "NA+1", "Si": "SI+4", "F": "F-1", "O": "O-2"}
# pure liquid of each pair, the formula it is per, and its MQSTOI row (cations, anions)
PAIRS = {("Na", "O"): ("Na2O(l)", (2, 1)), ("Si", "O"): ("SiO2(l)", (1, 2)),
         ("Na", "F"): ("NaF(l)", (1, 1)), ("Si", "F"): ("SiF4(l)", (1, 4))}
LIQUID_END_MEMBERS = {v[0] for v in PAIRS.values()}

FORMULA = {"Na2O": {"NA": 2, "O": 1}, "SiO2": {"SI": 1, "O": 2}, "NaF": {"NA": 1, "F": 1}, "SiF4": {"SI": 1, "F": 4},
           "Na10SiO7": {"NA": 10, "SI": 1, "O": 7}, "Na4SiO4": {"NA": 4, "SI": 1, "O": 4},
           "Na6Si2O7": {"NA": 6, "SI": 2, "O": 7}, "Na2SiO3": {"NA": 2, "SI": 1, "O": 3},
           "Na2Si2O5": {"NA": 2, "SI": 2, "O": 5}, "Na6Si8O19": {"NA": 6, "SI": 8, "O": 19},
           "Na2SiF6": {"NA": 2, "SI": 1, "F": 6}}
MASS = {"NA": 22.98977, "SI": 28.0855, "O": 15.9994, "F": 18.9984032}


def digits(s):
    """Half a unit of the last printed digit of a number written as text (0 for an integer
    given without a decimal point, which the paper prints as an exact model choice)."""
    m = re.fullmatch(r"[-+]?(\d*)\.?(\d*)(?:e([-+]?\d+))?", s.strip(), re.I)
    if not m or "." not in s:
        return 0.0
    exp = int(m.group(3) or 0)
    return 0.5 * 10.0 ** (exp - len(m.group(2)))


# ---- Cp strings of Table 1 -> {power: coefficient} ----
_TERM = re.compile(r"([-+]?)\s*([\d.]+(?:e[-+]?\d+)?)\s*(?:\*\s*T(?:\^\s*([-+]?[\d.]+))?)?", re.I)


def parse_cp(text):
    """{power: (coefficient, its printed text)} of a printed Cp expression."""
    out = {}
    s = text.replace(" ", "")
    pos = 0
    while pos < len(s):
        m = _TERM.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError(f"cannot read Cp term at {s[pos:]!r} of {text!r}")
        sign, num, pw = m.groups()
        has_t = "*T" in m.group(0).upper()
        p = float(pw) if pw is not None else (1.0 if has_t else 0.0)
        if p in out:
            raise ValueError(f"two T^{p} terms in {text!r}")
        out[p] = (float(sign + num), num)
        pos = m.end()
    return out


def g_segments(name, perturb=None):
    """Piecewise G(T) of one Table 1 phase as [(T_low, {basis: coefficient})], basis keys
    'c' (constant), 'T', 'TlnT' and ('pow', k) for T^k. Exact integration of each Cp piece."""
    d = COND["parameters"]["pure_phases"]["data"][name]
    pv = perturb or (lambda path, v, h: v)
    H = pv((name, "dH298"), d["dH298_J"], 0.05)
    S = pv((name, "S298"), d["S298_J_K"], 0.00005)
    pieces = []
    for k, seg in enumerate(d["cp"]):
        lo, hi = seg["T_range_K"]
        cp = {p: pv((name, "cp", k, p), c, digits(txt)) for p, (c, txt) in
              parse_cp(seg["Cp_J_per_mol_K"]).items()}
        pieces.append((float(lo), float(hi), cp))
    last_lo, last_hi, last_cp = pieces[-1]
    cp_top = sum(c * last_hi ** p for p, c in last_cp.items())
    pieces.append((last_hi, T_TOP, {0.0: cp_top}))

    out = []
    for lo, hi, cp in pieces:
        # G(T) = H(lo) + int_lo^T Cp - T (S(lo) + int_lo^T Cp/T)
        coef = {"c": H, "T": -S}
        for p, c in cp.items():
            if p == 0.0:
                coef["c"] -= c * lo
                coef["T"] += c * (1.0 + math.log(lo))
                coef["TlnT"] = coef.get("TlnT", 0.0) - c
            elif p == -1.0:
                raise ValueError("a T^-1 Cp term would need T ln T bookkeeping not written here")
            else:
                coef[("pow", p + 1)] = coef.get(("pow", p + 1), 0.0) + c * (1.0 / (p + 1) - 1.0 / p)
                coef["c"] -= c * lo ** (p + 1) / (p + 1)
                coef["T"] += c * lo ** p / p
        out.append((lo, coef))
        H, S = _h(cp, lo, hi, H), _s(cp, lo, hi, S)
    return out


def _h(cp, a, b, H):
    for p, c in cp.items():
        H += c * (b - a) if p == 0.0 else c * (b ** (p + 1) - a ** (p + 1)) / (p + 1)
    return H


def _s(cp, a, b, S):
    for p, c in cp.items():
        S += c * math.log(b / a) if p == 0.0 else c * (b ** p - a ** p) / p
    return S


def g_eval(segs, T):
    coef = [c for lo, c in segs if lo <= T][-1]
    v = 0.0
    for k, c in coef.items():
        v += {"c": lambda: c, "T": lambda: c * T, "TlnT": lambda: c * T * math.log(T)}[k]() \
            if isinstance(k, str) else c * T ** k[1]
    return v


def tdb_expr(coef):
    parts = []
    for k, c in coef.items():
        if k == "c":
            parts.append(f"{c:+.17g}")
        elif k == "T":
            parts.append(f"{c:+.17g}*T")
        elif k == "TlnT":
            parts.append(f"{c:+.17g}*T*LN(T)")
        else:
            parts.append(f"{c:+.17g}*T**({k[1]:.17g})")
    return "".join(parts)


def tdb_piecewise(segs):
    lines = [f"{segs[0][0]:.2f}"]
    for i, (lo, coef) in enumerate(segs):
        hi = segs[i + 1][0] if i + 1 < len(segs) else T_TOP
        lines.append(f"    {tdb_expr(coef)}; {hi:.4f} {'Y' if i + 1 < len(segs) else 'N'}")
    return "\n".join(lines) + " !"


def compounds():
    """Table 1 solids (the four liquids are the liquid's end members, not separate phases)."""
    out = []
    for name in COND["parameters"]["pure_phases"]["data"]:
        if name in LIQUID_END_MEMBERS:
            continue
        base = name.split("(")[0]
        out.append((name, base))
    return out


def phase_name(name):
    base, poly = name.split("(")
    return (base + "_" + poly.rstrip(")")).upper().replace("-", "_")


def species_name(base):
    return "".join(f"{e}{n}" for e, n in FORMULA[base].items())


# ---- liquid ----
def _liq():
    return COND["parameters"]["liquid_coordination_numbers"]


QUAD_KEYS = [("Na2/O2", "Na", "Na", "O", "O"), ("Si2/O2", "Si", "Si", "O", "O"),
             ("NaSi/O2", "Na", "Si", "O", "O"), ("Na2/F2", "Na", "Na", "F", "F"),
             ("Si2/F2", "Si", "Si", "F", "F"), ("NaSi/F2", "Na", "Si", "F", "F"),
             ("Na2/FO", "Na", "Na", "F", "O"), ("Si2/FO", "Si", "Si", "F", "O"),
             ("NaSi/FO", "Na", "Si", "F", "O")]
# printed text of the reciprocal coordination numbers, for their last digit
Z_TEXT = {("NaSi/FO", "Si"): "7.9204", ("NaSi/FO", "F"): "12.4375", ("NaSi/FO", "O"): "2.1630"}


def quad_z(key, A, B, X, Y, perturb):
    z = _liq()["quadruplets"][key]
    pv = perturb or (lambda path, v, h: v)

    def get(ion):
        v = float(z[f"Z_{ion}"])
        return pv(("Z", key, ion), v, digits(Z_TEXT[(key, ion)]) if (key, ion) in Z_TEXT else 0.0)
    if key != "NaSi/FO":
        return get(A), get(B), get(X), get(Y)
    # The printed reciprocal set misses the paper's own neutrality condition (Eq. 6) by 1.9e-5,
    # which leaves no liquid holding all four ions. Z_O alone can meet it within its printed
    # last digit (2.163044 against 2.1630), so it is taken from Eq. 6 and the other three as printed.
    za, zb, zx = get(A), get(B), get(X)
    zy = 2.0 / (1.0 / za + 4.0 / zb - 1.0 / zx)
    return za, zb, zx, zy


# Eq. 18 and Eq. 20 as G-code terms (cation A = NA, B = SI): exponent p goes with chi_NaSi (the
# Na-Na quadruplet in its numerator), q with chi_SiNa (conditions.json, chi_subscript_convention).
# Each entry: (anion, p, q, a, a printed, b per K, b printed).
EXCESS = [
    ("O", 0, 0, -71128.0, "-71128.0", 2.0920, "2.0920"),
    ("O", 0, 1, -68231.8, "-68231.8", 11.5897, "11.5897"),
    ("O", 0, 2, 64852.0, "64852.0", 0.4184, "0.4184"),
    ("O", 0, 3, -10041.6, "-10041.6", 0.0, None),
    ("O", 1, 0, 0.0, None, -7.1128, "-7.1128"),
    ("O", 2, 0, -4184.0, "-4184.0", 0.0, None),
    ("F", 0, 0, -40815.8, "-40815.8", 1.8075, "1.8075"),
    ("F", 1, 0, 1344.5, "1344.5", 0.0, None),
]


def _check_excess_matches_transcription():
    ex = COND["parameters"]["liquid_excess"]
    want = [(t.get("variable"), t.get("power"), t["a"], t["b_per_K"]) for t in ex["eq18_terms"]]
    got = [(None if p == q == 0 else ("chi_NaSi/O2" if p else "chi_SiNa/O2"),
            None if p == q == 0 else max(p, q), a, b) for an, p, q, a, _, b, _ in EXCESS if an == "O"]
    assert [(v, pw, float(a), float(b)) for v, pw, a, b in want] == got, (want, got)
    want = [(t.get("variable"), t.get("power"), t["a"], t["b_per_K"]) for t in ex["eq20_terms"]]
    got = [(None if p == q == 0 else "chi_NaSi/F2", None if p == q == 0 else p, a, b)
           for an, p, q, a, _, b, _ in EXCESS if an == "F"]
    assert [(v, pw, float(a), float(b)) for v, pw, a, b in want] == got, (want, got)


def build(perturb=None):
    _check_excess_matches_transcription()
    pv = perturb or (lambda path, v, h: v)
    L = []
    ap = L.append
    ap("$ Na2O-SiO2-NaF-SiF4, Lambotte and Chartrand, J. Chem. Thermodyn. 43 (2011) 1678.")
    ap("$ Written by validation/chi_weight/build_case.py from conditions.json; do not edit.")
    ap("$ Eqs. 21 and 22 of the liquid are not in this file (see build_case.py).")
    ap(" ELEMENT /-   ELECTRON_GAS 0.0 0.0 0.0 !")
    ap(" ELEMENT VA   VACUUM 0.0 0.0 0.0 !")
    for e in ("F", "NA", "O", "SI"):
        ap(f" ELEMENT {e}   X  {MASS[e]}  0.0  0.0 !")
    for ion in IONS.values():
        el, ch = re.fullmatch(r"([A-Z]+)([-+]\d)", ion).groups()
        ap(f" SPECIES {ion}  {el}1/{ch} !")
    for base in sorted({b for _, b in compounds()}):
        ap(f" SPECIES {species_name(base)}  {species_name(base)} !")
    ap(f" PHASE {LIQUID}:Q %  2  1.0  1.0 !")
    ap(f" CONSTITUENT {LIQUID}:Q : NA+1,SI+4 : F-1,O-2 : !")
    zeta = _liq()["zeta"]["printed_values"]
    for (c, a), (name, (nc, na)) in PAIRS.items():
        ion_c, ion_a = IONS[c], IONS[a]
        ap(f" PARAMETER MQG({LIQUID},{ion_c}:{ion_a};0) {tdb_piecewise(g_segments(name, perturb))}")
        zkey = f"{c}2/{a}2"
        ap(f" PARAMETER MQZETA({LIQUID},{ion_c}:{ion_a}) 298.15 {float(zeta[zkey]):.17g}; {T_TOP} N !")
        ap(f" PARAMETER MQSTOI({LIQUID},{ion_c}:{ion_a}) 298.15 {nc} {na} 0 0 0; {T_TOP} N !")
    for key, A, B, X, Y in QUAD_KEYS:
        za, zb, zx, zy = quad_z(key, A, B, X, Y, perturb)
        ap(f" PARAMETER MQZ({LIQUID},{IONS[A]},{IONS[B]}:{IONS[X]},{IONS[Y]}) 298.15 "
           f"{za:.17g} {zb:.17g} {zx:.17g} {zy:.17g}; {T_TOP} N !")
    for k, (an, p, q, a, at, b, bt) in enumerate(EXCESS):
        a = pv(("L", k, "a"), a, digits(at) if at else 0.0)
        b = pv(("L", k, "b"), b, digits(bt) if bt else 0.0)
        ion = IONS[an]
        ap(f" PARAMETER MQXG({LIQUID},NA+1,SI+4:{ion},{ion};{p},{q}) 298.15 "
           f"{a:+.17g}{b:+.17g}*T; {T_TOP} N !")
    for name, base in compounds():
        ph = phase_name(name)
        sp = species_name(base)
        ap(f" PHASE {ph} %  1  1.0 !")
        ap(f" CONSTITUENT {ph} : {sp} : !")
        ap(f" PARAMETER G({ph},{sp};0) {tdb_piecewise(g_segments(name, perturb))}")
    return "\n".join(L) + "\n"


def load(text=None):
    """The case file as a Database, with the SGTE gas constant (8.31451) the transcription's
    reading uses declared, since the file states none."""
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "python"))
    import mqmqa
    db = mqmqa.Database.read(str(OUT)) if text is None else mqmqa.Database.read_string(text)
    db.declare_gas_constant("sgte")
    return db


def load_full():
    """The case with Eqs. 21 and 22 in the file (build_full_dat.py, written after unsealing)."""
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "python"))
    import mqmqa
    db = mqmqa.Database.read(str(HERE / "data" / "lambotte2011_full.dat"))
    assert db.R == 8.31451                       # the .dat states it
    return db


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build())
    print(f"wrote {OUT.relative_to(HERE.parents[1])}")
