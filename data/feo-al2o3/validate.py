"""Every number PROVENANCE.md quotes, recomputed from the written FeO-Al2O3.dat with all its
phases by the general equilibrium solver (gem), so only stable equilibria count.

Run:  python validate.py [path/to/FeO-Al2O3.dat]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assessment"))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import mqmqa                                          # noqa: E402
from mqmqa import gem                                 # noqa: E402
import dataset as ds                                  # noqa: E402
from phase_diagram import wt_of_x                     # noqa: E402

LIQ = "FEO-ALO1.5-LIQUID"


def amounts(x):
    return {"Fe": 1.0 - x, "Al": x, "O": (1.0 - x) + 1.5 * x}


def x_al(comp):
    fe, al = comp.get("FE", 0.0), comp.get("AL", 0.0)
    return al / (fe + al)


class File:
    def __init__(self, path):
        self.db = mqmqa.Database.read(str(path))

    def eq(self, x, T):
        return gem.equilibrium(self.db, T, amounts(x))

    def liquid_fraction(self, x, T):
        return sum(s.amount for s in self.eq(x, T).sets if s.phase == LIQ)

    def liquidus(self, x, lo=1400.0, hi=2400.0, tol=0.05):
        """Lowest T at which the bulk x is all liquid."""
        if self.liquid_fraction(x, hi) < 1 - 1e-6:
            return None
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if self.liquid_fraction(x, mid) > 1 - 1e-6 else (mid, hi)
        return hi

    def solidus(self, x, lo=1400.0, hi=2400.0, tol=0.05):
        """Highest T at which the bulk x holds no liquid."""
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self.liquid_fraction(x, mid) < 1e-7 else (lo, mid)
        return lo

    def invariant(self, bulk, solids):
        """The three-phase invariant a bulk between two solids first melts at: (T, x of the liquid,
        {solid: x}, 'eutectic' if the liquid lies between the solids, else 'peritectic')."""
        T = self.solidus(bulk, tol=0.02)
        below = self.two_phase(bulk, T - 0.1, set(solids))
        above = self.eq(bulk, T + 0.1)
        xl = next(x_al(s.x) for s in above.sets if s.phase == LIQ)
        xs = sorted(below.values())
        kind = "eutectic" if len(xs) == 2 and xs[0] < xl < xs[1] else "peritectic"
        return T, xl, below, kind

    def two_phase(self, x, T, phases):
        """{phase: x_Al} of the sets at (x, T)."""
        r = self.eq(x, T)
        return {s.phase: x_al(s.x) for s in r.sets if s.phase in phases}

    def pure(self, phase, species, T):
        """G per formula of one species of a two-species phase, J."""
        p = self.db.phase_index(phase)
        cons = self.db.cef_sublattices(p)[0]["constituents"]
        return self.db.cef_line_gibbs(p, float(cons.index(species)), T, per_mole_atoms=False)[0]

    def dg_hercynite(self, T):
        return (self.pure("SPINEL", "FEAL2O4", T) - self.pure("WUSTITE", "FEO", T)
                - 2.0 * self.pure("CORUNDUM", "ALO1.5", T))


def main(path):
    f = File(path)
    print(f"file {path}")
    te, xe, _, kind = f.invariant(0.3, ("WUSTITE", "SPINEL"))
    print(f"wustite + spinel invariant ({kind}): {te:.1f} K, liquid {wt_of_x(xe):.1f} wt% Al2O3; "
          f"measured eutectic 1603 K, 5-6 wt% (Fischer & Hoffmann 1956), 1603 K (Atlas & Sumida 1958, not fitted)")
    tm = f.liquidus(2.0 / 3.0)
    print(f"hercynite melting: liquidus {tm:.1f} K, solidus {f.solidus(2.0 / 3.0):.1f} K; measured 2053 K")
    te2, xe2, sol2, kind2 = f.invariant(0.85, ("SPINEL", "CORUNDUM"))
    print(f"spinel + corundum invariant ({kind2}): {te2:.1f} K, liquid {wt_of_x(xe2):.1f} wt% Al2O3, spinel "
          f"{wt_of_x(sol2.get('SPINEL', float('nan'))):.1f} wt%; measured eutectic 2023 K, 65.0 wt%, spinel 64.2 wt%")
    print("\nliquidus from the file, K: id, wt%, measured, file, miss, held out")
    for pt in ds.LIQUIDUS:
        t = f.liquidus(pt["x"]) if pt["x"] > 0 else f.liquidus(1e-6)
        print(f"  {pt['id']:32s} {pt['wt']:5.1f} {pt['T']:7.1f} {t:7.1f} {t - pt['T']:+6.1f} "
              f"{'HELD OUT' if pt['held_out'] else ''}")
    print("\nsolubilities from the file (x_AlO1.5 of the phase)")
    for d in ds.WUSTITE_SOL:
        x = f.two_phase(0.3, d["T"], {"WUSTITE"}).get("WUSTITE")
        print(f"  {d['id']:40s} measured {d['x']:.4f} file {x:.4f} {'HELD OUT' if d['held_out'] else ''}")
    for d in ds.CORUNDUM_SOL:
        x = f.two_phase(0.85, d["T"], {"CORUNDUM"}).get("CORUNDUM")
        print(f"  {d['id']:40s} measured {d['x']:.4f} file {x:.4f} {'HELD OUT' if d['held_out'] else ''}")
    for d in ds.SPINEL_SOL:
        x = f.two_phase(0.85, d["T"], {"SPINEL"}).get("SPINEL")
        print(f"  {d['id']:40s} measured {d['x']:.4f} file {x:.4f}")
    print("\nhercynite dG(FeO + Al2O3 = FeAl2O4) from the file, kJ")
    for T in (1123.0, 1273.0, 1423.0):
        print(f"  {T:.0f} K file {f.dg_hercynite(T) / 1e3:.2f}, Elrefaie & Smeltzer {ds.dg_hercynite_e83(T) / 1e3:.2f}")
    b = ds.FH1955_BOUND
    print(f"  1773 K file {f.dg_hercynite(1773.0) / 1e3:.2f}, Fischer & Hoffmann 1955 bound "
          f"{b['lo'] / 1e3:.1f} to {b['hi'] / 1e3:.1f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE / "FeO-Al2O3.dat")
