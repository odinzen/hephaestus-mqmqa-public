"""Recompute every number PROVENANCE.md quotes from the written MgO-Al2O3.dat, with all its
phases, by the engine's general equilibrium solver (gem). Only stable equilibria count: gem
returns the global minimum, and each invariant is found as the temperature where the stable
phase assemblage changes.

Run:  python validate.py [path.dat]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assessment"))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import mqmqa                                       # noqa: E402
from mqmqa import gem                              # noqa: E402

import dataset as ds                               # noqa: E402
from phase_diagram import mol_al2o3, wt_mgo        # noqa: E402

LIQ = "MGO-ALO1.5-LIQUID"


def x_al(s):
    return s.x.get("AL", 0.0) / (s.x.get("AL", 0.0) + s.x.get("MG", 0.0))


def eq(db, T, x):
    r = gem.equilibrium(db, T, {"Mg": 1.0 - x, "Al": x, "O": 1.0 + 0.5 * x})
    return {s.phase: s for s in r.sets}, r


def first_liquid(db, x, lo, hi, tol=0.01):
    """Lowest T where the bulk x holds liquid."""
    if LIQ in eq(db, lo, x)[0] or LIQ not in eq(db, hi, x)[0]:
        raise ValueError(f"no solidus for x={x} in [{lo}, {hi}]")
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if LIQ in eq(db, mid, x)[0] else (mid, hi)
    return hi


def last_solid(db, x, lo, hi, tol=0.01):
    """Lowest T where the bulk x is all liquid."""
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if list(eq(db, mid, x)[0]) == [LIQ] else (mid, hi)
    return hi


def eutectic(db, x_bulk, lo, hi):
    T = first_liquid(db, x_bulk, lo, hi)
    below, _ = eq(db, T - 1.0, x_bulk)
    above, _ = eq(db, T + 0.5, x_bulk)
    return T, {p: x_al(s) for p, s in below.items()}, x_al(above[LIQ])


def spinel_melting(db):
    """Highest solidus near MgAl2O4: the congruent point of the nonstoichiometric spinel."""
    a, b = 0.62, 0.72
    f = lambda x: first_liquid(db, x, 2200.0, 2600.0, tol=0.002)
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(18):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = f(d)
    x = 0.5 * (a + b)
    return f(x), x


def two_phase(db, T, x_bulk):
    ph, _ = eq(db, T, x_bulk)
    return {p: x_al(s) for p, s in ph.items()}


def spinel_dg(db, T):
    """G of MgAl2O4 (the pure species, not the solution) minus MgO and Al2O3, J."""
    from build_dat import G_CORUNDUM, G_PERICLASE, G_SPINEL, gibbs
    return gibbs(G_SPINEL, T) - gibbs(G_PERICLASE, T) - gibbs(G_CORUNDUM, T)


def report(path):
    db = mqmqa.Database.read(str(path))
    out = {}
    T, x = spinel_melting(db)
    out["spinel_melting"] = (T, x)
    print(f"spinel melts congruently at {T:.1f} K ({T - 273.15:.0f} C), "
          f"x_Al {x:.4f} = {mol_al2o3(x):.1f} mol% Al2O3")
    T, sol, xl = eutectic(db, 0.40, 2000.0, 2400.0)
    out["eutectic_per_sp"] = (T, sol, xl)
    print(f"periclase + spinel eutectic {T:.1f} K ({T - 273.15:.0f} C), liquid {wt_mgo(xl):.1f} wt% MgO;"
          f" periclase {100 - wt_mgo(sol['PERICLASE']):.1f} wt% Al2O3, spinel "
          f"{wt_mgo(sol['SPINEL']):.1f} wt% MgO ({mol_al2o3(sol['SPINEL']):.1f} mol% Al2O3)")
    T, sol, xl = eutectic(db, 0.93, 2000.0, 2320.0)
    out["eutectic_sp_cor"] = (T, sol, xl)
    print(f"spinel + corundum eutectic {T:.1f} K ({T - 273.15:.0f} C), liquid "
          f"{100 - wt_mgo(xl):.1f} wt% Al2O3; spinel {mol_al2o3(sol['SPINEL']):.1f} mol% Al2O3 "
          f"({100 - wt_mgo(sol['SPINEL']):.1f} wt%)")
    print("spinel range (mol% Al2O3), against periclase and against corundum:")
    for T in (1500.0, 1700.0, 1773.15, 1800.0, 1873.0, 1900.0, 1953.15, 2100.0):
        lo = two_phase(db, T, 0.30)
        hi = two_phase(db, T, 0.85)
        print(f"  {T:7.2f} K  {mol_al2o3(lo['SPINEL']):5.1f} - {mol_al2o3(hi['SPINEL']):5.1f}   "
              f"periclase {mol_al2o3(lo['PERICLASE']):.2f} mol% Al2O3 "
              f"({100 - wt_mgo(lo['PERICLASE']):.1f} wt%)")
        out[f"range_{T}"] = (lo, hi)
    print("Gibbs energy of MgO + Al2O3 = MgAl2O4 (shipped spinel), against Fujii 2000 Table 2:")
    for T, dg in ds.DG_SPINEL:
        print(f"  {T} K  model {spinel_dg(db, T) / 1000:7.2f}  measured {dg:7.2f} kJ")
    return out


if __name__ == "__main__":
    report(sys.argv[1] if len(sys.argv) > 1 else HERE / "MgO-Al2O3.dat")
