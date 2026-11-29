"""Metallic iron for the iron-saturated oxide files: gamma (fcc) and liquid Fe as two
stoichiometric phases.

The Gibbs functions are SGTE unary data (Dinsdale 1991, Calphad 15, 317), read from
espei.refdata.SGTE91 and transcribed term by term; `tests/test_cao_feo.py` re-evaluates them
against espei. GHSERFE is the non-magnetic bcc function, the same Fe the iron-saturated
wustite of data/feo-sio2 carries. The magnetic term is left out, as it is there, because a
stoichiometric phase has no place for it. Without it alpha and delta iron are never the stable
form, so only gamma and liquid iron are written. Between 1185 and 1667 K gamma is the stable
iron anyway; between 1667 and 1811 K the real delta iron sits about 0.1 kJ below gamma, which
moves the oxygen potential of iron saturation by that much and leaves the oxide equilibria
untouched.
"""
import math

TLIQ = 1811.0

# GHSERFE: (1, T, TlnT, T^2, T^3, 1/T) plus extra (coefficient, exponent) terms
_GHSER = [
    (TLIQ, [1225.7, 124.134, -23.5143, -0.00439752, -5.8927e-08, 77359.0], []),
    (6000.0, [-25383.581, 299.31255, -46.0, 0.0, 0.0, 0.0], [(2.29603e31, -9.0)]),
]
# lattice stability of fcc and liquid against GHSERFE, on the same two ranges
_DELTA = {
    "FCC": [([-1462.4, 8.282, -1.15, 0.00064, 0.0, 0.0], []),
            ([-1713.815, 0.94001, 0.0, 0.0, 0.0, 0.0], [(4.9251e30, -9.0)])],
    "LIQUID": [([12040.17, -6.55843, 0.0, 0.0, 0.0, 0.0], [(-3.67516e-21, 7.0)]),
               None],
}
# above 1811 K SGTE gives liquid Fe directly, not as GHSERFE plus a difference
_LIQ_HIGH = ([-10838.83, 291.302, -46.0, 0.0, 0.0, 0.0], [])

PHASES = {"FE_FCC": "FCC", "FE_LIQUID": "LIQUID"}


def intervals(form):
    """[(t_max, six coefficients, extra terms)] of gamma ('FCC') or liquid ('LIQUID') iron."""
    out = []
    for k, (t_max, base, base_extra) in enumerate(_GHSER):
        d = _DELTA[form][k]
        if d is None:
            c, extra = _LIQ_HIGH
            out.append((t_max, list(c), list(extra)))
            continue
        extra = {}
        for a, e in base_extra + d[1]:          # one term per power, as a TDB writer keeps it
            extra[e] = extra.get(e, 0.0) + a
        out.append((t_max, [a + b for a, b in zip(base, d[0])], [(a, e) for e, a in extra.items()]))
    return out


def gibbs(form, T):
    for t_max, c, extra in intervals(form):
        if T < t_max:
            break
    g = (c[0] + c[1] * T + c[2] * T * math.log(T) + c[3] * T * T + c[4] * T ** 3 + c[5] / T)
    return g + sum(a * T ** e for a, e in extra)


def stoich_blocks(elements):
    """ChemSage lines of the two iron phases for a file whose element order is `elements`
    (upper case). Equation type 4 carries the T^-9 and T^7 terms as additional terms."""
    fmt = lambda v: f"{v:.12E}"
    lines = []
    for name, form in PHASES.items():
        ivs = intervals(form)
        st = [1.0 if e == "FE" else 0.0 for e in elements]
        lines += [f" {name}", f"   4   {len(ivs)}   " + "   ".join(f"{v:.6f}" for v in st)]
        for t_max, c, extra in ivs:
            lines.append(f"  {t_max:.4f}   " + "   ".join(fmt(v) for v in c))
            lines.append(f"   {len(extra)}" + "".join(f"   {fmt(a)}   {e:.2f}" for a, e in extra))
    return lines
