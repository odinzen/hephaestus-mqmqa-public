"""Measured CaO-MgO phase equilibria (Doman, Barr, McNally & Alper 1963, J. Am. Ceram. Soc. 46, 313).

Transcribed 2026-11-26 by two independent readings of the scan; every value below was read the
same way by both. Compositions are weight percent as printed, temperatures degC as printed.
The solid solubilities come from unit-cell dimensions of quenched specimens (text p. 316); the
paper gives +-1.0 wt% for the largest one (CaO in MgO at the eutectic) and +-15 degC for the
pyrometer, which is used for every temperature here.

Fitted: the subsolidus gap (both solid solutions at 1620, 1820 and 2015 degC), which fixes the
solid interaction alone. Held out (predicted from the shipped liquid and the fitted solid, never
fitted): the liquidus (Table II, p. 314), the eutectic (p. 315) and the solidus solubilities.
"""
M_CAO, M_MGO = 56.077, 40.304
SIG_T = 15.0          # K, pyrometer
SIG_W = 1.0           # wt%, lattice-parameter solubilities


def x_mgo(w_mgo):
    """Cation fraction of Mg from wt% MgO (the rest CaO)."""
    n_mg, n_ca = w_mgo / M_MGO, (100.0 - w_mgo) / M_CAO
    return n_mg / (n_mg + n_ca)


def sig_x(w_mgo, dw=SIG_W):
    return abs(x_mgo(min(w_mgo + dw, 100.0)) - x_mgo(max(w_mgo - dw, 0.0))) / 2.0


K = 273.15
# subsolidus gap: (T degC, wt% MgO in the lime solid solution, wt% MgO in the periclase solid
# solution = 100 - wt% CaO in MgO); text p. 316
GAP = [(1620.0, 2.5, 100.0 - 0.9), (1820.0, 4.7, 100.0 - 1.1), (2015.0, 10.0, 100.0 - 3.5)]

# held out
LIQUIDUS = [(80.0, 2470.0), (40.0, 2620.0), (20.0, 2730.0)]      # (wt% CaO, liquidus degC), Table II
# Table II also lists 67 CaO / 33 MgO at 2370 degC, the eutectic itself, given below.
EUTECTIC = dict(T=2370.0, w_mgo=33.0)                             # p. 315
EUTECTIC_SOLIDS = dict(w_mgo_in_lime=17.0, w_cao_in_periclase=7.8)  # maxima at the eutectic, p. 316
SOLIDUS = [("lime", 2430.0, 11.4), ("periclase", 2530.0, 100.0 - 7.0),
           ("periclase", 2630.0, 100.0 - 4.8)]                   # (solid, degC, wt% MgO in it)
PURE = dict(CaO=2625.0, MgO=2825.0)                              # melting points, Table II
