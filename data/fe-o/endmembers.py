"""Gibbs functions of the Fe-O phases, for the builder and the fit alike.

Every function returns ChemSage intervals, a list of (t_max, c, extra) with c the six
coefficients on (1, T, T ln T, T^2, T^3, 1/T) and extra a list of (coefficient, power), power
99 meaning ln T. `gibbs(intervals, T)` evaluates them the way the engine does (the last range
carried on above its top). The assessed parameters live in build_dat.py; this module holds only
data read from a source.

Sources (pages in PROVENANCE.md):
- Wustite Fe0.947O, hematite, magnetite: Robie & Hemingway 1995 (USGS Bull. 2131), the Cp
  equations of p. 48 integrated from their 298.15 K enthalpy of formation and entropy (pp. 190,
  192, 193). Magnetite's two Cp equations leave 800-900 K (the Curie peak) open; there a linear
  Cp is solved so H and S reach the tabulated 900 K values exactly.
- Fe (bcc, fcc, liquid): SGTE unary data (Dinsdale 1991) read from espei.refdata, the magnetic
  Tc and moment from data/fe-c/FeC.tdb.
- O2 gas: data/gas/nasa_gas.dat (GRI-Mech 3.0), moved from its 1 atm standard state to the
  1 bar the ChemSage gas data refer to.
- FeO liquid: imported from data/feo-sio2/build_dat.py, never copied.
"""
import functools
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
T0 = 298.15
R_DB = 8.3145            # gas constant written in the .dat header convention (ChemSage default)
R_NASA = 8.314462618     # the NASA polynomials are G/RT with this R (Cantera's)
P_ATM, P_BAR = 101325.0, 1.0e5


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod          # dataclasses look their module up while it loads
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------- evaluation
def term(power, T):
    return math.log(T) if power == 99 else T ** power


def gibbs(intervals, T):
    """G(T) of a list of intervals, the last one carried on above its top."""
    for t_max, c, extra in intervals:
        if T < t_max:
            break
    g = (c[0] + c[1] * T + c[2] * T * math.log(T) + c[3] * T * T + c[4] * T ** 3 + c[5] / T)
    return g + sum(a * term(p, T) for a, p in extra)


def shift(intervals, a=0.0, b=0.0, scale=1.0):
    """scale * G + a + b T, interval by interval."""
    out = []
    for t_max, c, extra in intervals:
        cc = [scale * v for v in c]
        cc[0] += a
        cc[1] += b
        out.append((t_max, cc, [(scale * v, p) for v, p in extra]))
    return out


def combine(*parts):
    """Sum of weighted interval lists, [(weight, intervals), ...], on the union of breakpoints."""
    tops = sorted({t for _, ivs in parts for t, _, _ in ivs})
    out = []
    for top in tops:
        c = [0.0] * 6
        extra = {}
        for w, ivs in parts:
            for t_max, cc, ex in ivs:
                if top <= t_max:
                    break
            for i in range(6):
                c[i] += w * cc[i]
            for v, p in ex:
                extra[p] = extra.get(p, 0.0) + w * v
        out.append((top, c, sorted(((v, p) for p, v in extra.items() if v != 0.0),
                                   key=lambda e: e[1])))
    return out


# ------------------------------------------------- Robie & Hemingway Cp integration
def _h(A, T):
    a1, a2, a3, a4, a5 = A
    return a1 * T + a2 * T * T / 2 - a3 / T + 2 * a4 * math.sqrt(T) + a5 * T ** 3 / 3


def _s(A, T):
    a1, a2, a3, a4, a5 = A
    return a1 * math.log(T) + a2 * T - a3 / (2 * T * T) - 2 * a4 / math.sqrt(T) + a5 * T * T / 2


def _piece(A, t_start, H, S, t_max):
    """Interval for Cp = A1 + A2 T + A3/T^2 + A4/sqrt(T) + A5 T^2 starting from H, S at t_start;
    returns the interval and H, S at t_max."""
    a1, a2, a3, a4, a5 = A
    c = [H - _h(A, t_start), -(S - _s(A, t_start)) + a1, -a1, -a2 / 2, -a5 / 6, -a3 / 2]
    extra = [(4 * a4, 0.5)] if a4 else []
    return ((t_max, c, extra),
            H + _h(A, t_max) - _h(A, t_start), S + _s(A, t_max) - _s(A, t_start))


def _bridge(t1, H1, S1, t2, H2, S2):
    """Cp = a + b T over t1..t2 taking H, S from (H1, S1) to (H2, S2) exactly."""
    import numpy as np
    m = np.array([[t2 - t1, (t2 * t2 - t1 * t1) / 2], [math.log(t2 / t1), t2 - t1]])
    a, b = np.linalg.solve(m, [H2 - H1, S2 - S1])
    return (a, b, 0.0, 0.0, 0.0)


# R&H 1995 p. 48: S298 and Cp A1..A5 (A3 on T^-2, A4 on T^-0.5, A5 on T^2); dHf from the
# phase tables (p. 190 wustite, p. 192 hematite, p. 193 magnetite), J/mol.
RH = {
    "wustite": dict(formula="Fe0.947O", dHf=-266300.0, S298=56.60,
                    pieces=[(1652.0, (-19.30, 3.017e-2, -2.533e6, 1.501e3, 0.0))]),
    "hematite": dict(formula="Fe2O3", dHf=-826200.0, S298=87.40,
                     pieces=[(950.0, (1.50147e3, -1.2146, 1.4123e7, -2.1493e4, 5.690e-4)),
                             (1800.0, (-1.0957e3, 2.7267e-1, -1.0239e8, 3.396e4, 0.0))],
                     # the p. 192 table steps S from 243.91 to 244.58 J/K at the Neel
                     # temperature (950 K); G stays continuous, so H steps by T dS
                     steps={950.0: 244.58 - 243.91}),
    "magnetite": dict(formula="Fe3O4", dHf=-1115700.0, S298=146.14,
                      pieces=[(800.0, (2.65911e3, -2.5215, 2.0734e7, -3.6455e4, 1.3677e-3)),
                              (900.0, "bridge"),
                              (1800.0, (9.6823e1, 5.2733e-2, 5.6413e7, 0.0, 0.0))],
                      # p. 193 table at 900 K: (H - H298)/T = 142.05, S = 369.13 J/K
                      bridge_to=(900.0, 142.05 * 900.0, 369.13)),
}


@functools.lru_cache(maxsize=None)
def rh_intervals(name):
    d = RH[name]
    H, S, t = d["dHf"], d["S298"], T0
    out = []
    for t_max, A in d["pieces"]:
        if A == "bridge":
            tb, dh, sb = d["bridge_to"]
            A = _bridge(t, H, S, tb, d["dHf"] + dh, sb)
        iv, H, S = _piece(A, t, H, S, t_max)
        out.append(iv)
        dS = d.get("steps", {}).get(t_max, 0.0)
        S += dS
        H += t_max * dS
        t = t_max
    out[-1] = (6000.0,) + out[-1][1:]
    return out


# ----------------------------------------------------------------- iron (SGTE)
def _sympy_intervals(expr, ref=None):
    """Exact coefficients of an espei Piecewise in T (no fitting), as intervals. ref is
    (symbol, intervals) for a function the expression names (GHSERFE), added piece by piece."""
    import symengine as se
    pieces = []
    args = expr.args
    for e, cond in zip(args[0::2], args[1::2]):
        if cond == se.true:
            continue
        T = {s.name: s for s in e.free_symbols}["T"]
        slot = {se.Integer(1): 0, T: 1, T * se.log(T): 2, T ** 2: 3, T ** 3: 4, T ** -1: 5}
        top = [float(a.args[1]) for a in cond.args if type(a).__name__ == "StrictLessThan"][0]
        c, extra = [0.0] * 6, {}
        for mono, coef in se.expand(e).as_coefficients_dict().items():
            if mono in slot:
                c[slot[mono]] += float(coef)
            elif ref and mono == ref[0]:
                t_r, c_r, ex_r = next(iv for iv in ref[1] if top <= iv[0])
                for i in range(6):
                    c[i] += float(coef) * c_r[i]
                for v, p in ex_r:
                    extra[p] = extra.get(p, 0.0) + float(coef) * v
            elif isinstance(mono, se.Pow) and mono.args[0] == T:
                p = float(mono.args[1])
                extra[p] = extra.get(p, 0.0) + float(coef)
            else:
                raise ValueError(f"unexpected SGTE term {mono}")
        pieces.append((top, c, sorted((v, p) for p, v in extra.items())))
    return pieces


@functools.lru_cache(maxsize=None)
def fe_intervals():
    """{'BCC': ..., 'FCC': ..., 'LIQUID': ...}: SGTE Fe without the magnetic part, which the
    BCC and FCC phases carry as their Tc and moment (fe_magnetic)."""
    from espei.refdata import SGTE91, SGTE91Stable
    bcc = _sympy_intervals(SGTE91Stable["FE"])
    sym = {s.name: s for s in SGTE91[("FE", "FCC_A1")].free_symbols}["GHSERFE"]
    return {"BCC": bcc,
            "FCC": _sympy_intervals(SGTE91[("FE", "FCC_A1")], (sym, bcc)),
            "LIQUID": _sympy_intervals(SGTE91[("FE", "LIQUID")], (sym, bcc))}


@functools.lru_cache(maxsize=None)
def fe_magnetic():
    """(Tc, moment, AFM factor, p) for BCC and FCC Fe, read from data/fe-c/FeC.tdb."""
    import re
    text = (DATA / "fe-c" / "FeC.tdb").read_text()
    out = {}
    for ph, key in (("BCC", "BCC_A2"), ("FCC", "FCC_A1")):
        tc = float(re.search(rf"TC\({key},FE:VA;0\)\s+\S+\s+([-+0-9.]+);", text).group(1))
        bm = float(re.search(rf"BMAGN\({key},FE:VA;0\)\s+\S+\s+([-+0-9.]+);", text).group(1))
        afm, p = re.search(rf"{key} MAGNETIC\s+([-0-9.]+)\s+([0-9.]+)", text).groups()
        out[ph] = (tc, bm, float(afm), float(p))
    return out


def magnetic_intervals(tc, beta, afm, p):
    """The Inden-Hillert-Jarl G_mag of a pure element as exact ChemSage intervals.

    Below Tc, R ln(beta+1) [T - 79 Tc/(140 p A) - k (T^4/(6 Tc^3) + T^10/(135 Tc^9) +
    T^16/(600 Tc^15))] with k = (474/497)(1/p - 1)/A; above, -R ln(beta+1)/A [Tc^5 T^-4/10 +
    Tc^15 T^-14/315 + Tc^25 T^-24/1500]. Expanding the published series, nothing fitted, so a
    phase of pure iron can be a plain compound and every format writer carries it."""
    if tc < 0:
        tc /= afm
    if beta < 0:
        beta /= afm
    A = 518 / 1125 + 11692 / 15975 * (1 / p - 1)
    k = 474 / 497 * (1 / p - 1) / A
    rl = R_DB * math.log(beta + 1)
    below = (tc, [-rl * 79 * tc / (140 * p * A), rl, 0.0, 0.0, 0.0, 0.0],
             [(-rl * k / (6 * tc ** 3), 4.0), (-rl * k / (135 * tc ** 9), 10.0),
              (-rl * k / (600 * tc ** 15), 16.0)])
    above = (6000.0, [0.0] * 6,
             [(-rl / A * tc ** 25 / 1500, -24.0), (-rl / A * tc ** 15 / 315, -14.0),
              (-rl / A * tc ** 5 / 10, -4.0)])
    return [below, above] if tc > T0 else [above]


def magnetic_gibbs(T, tc, beta, afm, p):
    """Inden-Hillert-Jarl G_mag, as the engine and pycalphad take it."""
    if tc < 0:
        tc /= afm
    if beta < 0:
        beta /= afm
    if tc <= 0:
        return 0.0
    A = 518 / 1125 + 11692 / 15975 * (1 / p - 1)
    t = T / tc
    if t < 1:
        f = 1 - (79 / (140 * p * t) + 474 / 497 * (1 / p - 1) * (t ** 3 / 6 + t ** 9 / 135
                                                                  + t ** 15 / 600)) / A
    else:
        f = -(t ** -5 / 10 + t ** -15 / 315 + t ** -25 / 1500) / A
    return R_DB * T * math.log(beta + 1) * f


# ----------------------------------------------------------------- O2 gas
@functools.lru_cache(maxsize=None)
def o2_intervals():
    """O2 from data/gas/nasa_gas.dat at 1 bar: G = R[a6 + (a1 - a7) T - a1 T lnT - a2 T^2/2
    - a3 T^3/6 - a4 T^4/12 - a5 T^5/20], then + R T ln(1 bar / 1 atm)."""
    gas = _load("_fe_o_nasa", DATA.parent / "python" / "mqmqa" / "gas.py")
    sp = gas.read_nasa_thermo(str(DATA / "gas" / "nasa_gas.dat"))["O2"]
    out = []
    for top, a in ((sp.t_mid, sp.low), (6000.0, sp.high)):
        R = R_NASA
        c = [R * a[5], R * (a[0] - a[6]) + R_DB * math.log(P_BAR / P_ATM), -R * a[0],
             -R * a[1] / 2, -R * a[2] / 6, 0.0]
        out.append((top, c, [(-R * a[3] / 12, 4.0), (-R * a[4] / 20, 5.0)]))
    return out, sp


# ----------------------------------------------------------------- FeO liquid
@functools.lru_cache(maxsize=None)
def feo_liquid_intervals():
    """The FeO liquid of data/feo-sio2, with its below-1650 K slope (FEO_LIQ_BETA)."""
    fs = _load("_feo_sio2_build", DATA / "feo-sio2" / "build_dat.py")
    return [(t, list(c), []) for t, c in fs._feo_liquid_intervals(fs.OXIDES["FeO"], fs.FEO_LIQ_BETA)]


if __name__ == "__main__":
    # self-test against the R&H tables (-(G - H298)/T and H) and the evaluators
    table = {  # T: (S, (H-H298)/T) read from R&H pp. 190-193
        "wustite": {1000: (120.36, 37.33), 1400: (140.02, 43.40), 1600: (148.50, 45.93)},
        "hematite": {800: (215.32, 83.79), 1000: (252.27, 100.16), 1400: (300.18, 112.16),
                     1800: (337.91, 120.71)},
        "magnetite": {700: (305.38, 110.00), 845.5: (354.00, 135.66), 1000: (391.22, 148.81),
                      1400: (458.71, 163.55), 1800: (509.82, 172.45)},
    }
    for name, rows in table.items():
        iv = rh_intervals(name)
        for T, (S, hT) in rows.items():
            g_tab = RH[name]["dHf"] + T * hT - T * S
            print(f"{name:10s} {T:7.1f} K  G - table = {gibbs(iv, T) - g_tab:8.1f} J")
    fe = fe_intervals()
    print("Fe:", {k: round(gibbs(v, 1200.0), 3) for k, v in fe.items()}, fe_magnetic())
    o2, sp = o2_intervals()
    for T in (500.0, 1500.0):
        print(f"O2 {T}: {gibbs(o2, T):.4f} vs NASA {R_NASA * T * sp.g_rt(T) + R_DB * T * math.log(P_BAR / P_ATM):.4f}")
    print("FeO(l) 1700 K:", gibbs(feo_liquid_intervals(), 1700.0))
