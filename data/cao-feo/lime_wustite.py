"""Lime-wustite (Ca,Fe)O: the rock-salt solid solution between lime and iron-saturated wustite,
with a wide miscibility gap below the solidus (lime and calciowustite).

Per mole of (Ca,Fe)O, one metal site mixing Ca and Fe, in the form of
data/magnesiowustite/magnesiowustite.py so the two can later be one (Ca,Fe,Mg)O phase:

    G = y_Ca G(CaO) + y_Fe G(FeO) + RT (y_Ca ln y_Ca + y_Fe ln y_Fe)
        + y_Ca y_Fe [L0 + L1 (y_Ca - y_Fe)],      L_k = a_k + b_k T

G(CaO) is the lime of data/cao-sio2 and G(FeO) the iron-saturated wustite of data/feo-sio2,
the solids those binaries are assessed on. L0 and L1 are assessed in data/cao-feo/assessment.
"""
import importlib.util
import math
from pathlib import Path

_D = Path(__file__).resolve().parents[1]


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, _D / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


_cao = _load("lw_cao_bd", "cao-sio2/build_dat.py")
_feo = _load("lw_feo_bd", "feo-sio2/build_dat.py")

R = 8.3145
NAME = "LIME_WUSTITE"
# (a, b) of L0 and L1, J per mole of (Ca,Fe)O; assessed 2026-11-18 in assessment/assess.py
# together with the liquid. A temperature term on L0 was tried and stayed at zero.
L = [(24904.8493, 0.4094), (6710.8306, 0.0)]   # refitted 2026-11-28 (was 24660.6847, 4688.5946)


def coeffs(name):
    """Six Gibbs coefficients (1, T, TlnT, T^2, T^3, 1/T) of CAO (lime) or FEO (wustite)."""
    ox = _cao.OXIDES["CaO"] if name == "CAO" else _feo.OXIDES["FeO"]
    return list(_feo.solid_gibbs_coeffs(ox["dHf"], ox["S298"], ox["a"], ox["b"], ox["c"]))


def g_end(name, T):
    c = coeffs(name)
    return c[0] + c[1] * T + c[2] * T * math.log(T) + c[3] * T * T + c[4] * T ** 3 + c[5] / T


def _lk(T, params=None):
    return [a + b * T for a, b in (params or L)]


def g_excess(y, T, params=None):
    l0, l1 = _lk(T, params)
    return y * (1 - y) * (l0 + l1 * (2 * y - 1))


def gibbs(y, T, params=None):
    """G per mole of (Ca,Fe)O at y_Ca = y."""
    ideal = sum(v * math.log(v) for v in (y, 1 - y) if v > 0.0)
    return (y * g_end("CAO", T) + (1 - y) * g_end("FEO", T) + R * T * ideal
            + g_excess(y, T, params))


def ln_gamma(y, T, params=None):
    """(ln gamma_CaO, ln gamma_FeO) at y_Ca = y."""
    l0, l1 = _lk(T, params)
    ex = y * (1 - y) * (l0 + l1 * (2 * y - 1))
    d = (1 - 2 * y) * (l0 + l1 * (2 * y - 1)) + 2 * l1 * y * (1 - y)   # d ex / d y
    return (ex + (1 - y) * d) / (R * T), (ex - y * d) / (R * T)


def subl_block(elements, name=NAME, params=None):
    """ChemSage SUBL lines for a file whose element order is `elements` (upper case)."""
    fmt = lambda v: f"{v:.10E}"
    lines = [f" {name}", " SUBL"]
    for em, cat in (("CAO", "CA"), ("FEO", "FE")):
        st = [1.0 if e in (cat, "O") else 0.0 for e in elements]
        lines += [f" {em}", "   1   1   " + "   ".join(f"{v:.1f}" for v in st),
                  "   6000.0000   " + "   ".join(fmt(v) for v in coeffs(em))]
    lines += ["   2", "   1.000000   1.000000", "   2   1", "   CA   FE", "   O", "   1   2",
              "   1   1", "   3   1   2   3", "   2"]
    lines += ["   " + "   ".join(fmt(v) for v in (a, b, 0, 0, 0, 0)) for a, b in (params or L)]
    lines.append("   0")
    return lines
