"""Check the written Fe-O.dat against the measurements, every phase present.

    python data/fe-o/validate.py [--quick]

All numbers come from the engine's general equilibrium (src/gem.c) on the shipped file with
the O2 gas added (the shipped file has no gas phase; see build_dat.build), never from the
fitting code: closed-system equilibria for the two-phase boundaries and invariants,
and an O2 gas phase held at the furnace oxygen pressure (oxygen in excess) for the
fixed-atmosphere data. Held-out sets are marked; they were never fitted.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assessment"))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import dataset as ds  # noqa: E402
import endmembers as em  # noqa: E402
import mqmqa  # noqa: E402
import phase_diagram as pdg  # noqa: E402
from mqmqa import gem  # noqa: E402

DAT = HERE / "Fe-O.dat"
K = 273.15


class FeO:
    """The shipped file plus the O2 gas the shipped file leaves out (build_dat.build(gas=True)
    writes exactly the shipped phases and the gas; checked here before use)."""

    def __init__(self, path=None):
        import os
        import tempfile
        import build_dat as bd
        if path is None:
            path = Path(tempfile.gettempdir()) / f"_fe-o_validate_{os.getpid()}.dat"
            bd.build(out=path, gas=True)
            shipped = mqmqa.Database.read(str(DAT))
            self.db = mqmqa.Database.read(str(path))
            assert self.db.phase_names == ["GAS"] + shipped.phase_names
            assert self.db.stoich == shipped.stoich
        else:
            self.db = mqmqa.Database.read(str(path))

    def closed(self, T, o_fe, suspend=()):
        return gem.equilibrium(self.db, T, {"Fe": 1.0, "O": o_fe}, suspend=suspend)

    def open(self, T, mu_o):
        """Iron oxide under an O2 atmosphere at mu_O (O2 in excess fixes it)."""
        lp = pdg.log10_po2_of_mu_o(mu_o, T)
        return gem.equilibrium(self.db, T, {"Fe": 1.0, "O": 6.0}, P=10 ** lp * 101325.0)

    @staticmethod
    def condensed(r):
        return sorted(s.phase for s in r.sets if s.phase != "GAS")

    @staticmethod
    def o_fe(r, phase):
        s = [st for st in r.sets if st.phase == phase][0]
        return s.x["O"] / s.x["FE"]

    def switch_T(self, pred, lo, hi, tol=0.05):
        """Temperature in [lo, hi] where pred(T) turns from False to True."""
        if pred(lo) or not pred(hi):
            return None
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            if pred(mid):
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)


def log_p(mu, T):
    return pdg.log10_po2_of_mu_o(mu, T)


def boundaries(f, report):
    """Fe/wustite, wustite/magnetite and magnetite/hematite from closed equilibria."""
    rt10 = lambda T: pdg.R * T * math.log(10)
    rows = []
    for d in ds.iron_wustite_gas():
        r = f.closed(d["T"], 0.9)
        assert f.condensed(r) in (["FCC_A1", "WUSTITE"], ["BCC_A2", "WUSTITE"]), f.condensed(r)
        rows.append((r.mu["O"] - pdg.mu_o_of_gas_ratio(d["T"], d["co2_co"])) / rt10(d["T"]))
    report("Fe/wustite CO2/CO, D&G 1945 T.II (fit)", "log ratio", rows)
    rows = []
    for d in ds.wustite_magnetite_gas():
        r = f.closed(d["T"], 1.25)
        assert f.condensed(r) == ["MAGNETITE", "WUSTITE"], f.condensed(r)
        rows.append((r.mu["O"] - pdg.mu_o_of_atmosphere(d["T"], *d["atm"])) / rt10(d["T"]))
    report("wustite/magnetite gas, D&G 1945 T.III (fit)", "log ratio", rows)
    rows = []
    for d in ds.boundary_compositions():
        r = f.closed(d["T"], 0.9 if d["side"] == "Fe" else 1.25)
        rows.append(f.o_fe(r, "WUSTITE") - d["o_fe"])
    report("wustite boundary O/Fe, D&G 1945 T.VIII, XII (fit)", "O/Fe", rows)
    o2 = em.o2_intervals()[0]
    for name, data, p_std in (("Sjoden 1986 EMF", ds.sjoden_fe_wustite(), 101325.0),
                              ("Holmes 1986 EMF fit", ds.holmes_fe_wustite(), 1.0e5)):
        rows = []
        for d in data:
            r = f.closed(d["T"], 0.9)
            dg = r.mu["O"] - 0.5 * (em.gibbs(o2, d["T"]) + em.R_DB * d["T"] * math.log(p_std / 1e5))
            rows.append(dg - d["dG"])
        report(f"Fe/wustite dG, {name} (HELD OUT)", "J/mol O", rows)
    # magnetite/hematite against D&G 1946 T.IV C: the temperature where the closed Mt + Hm
    # potential equals the atmosphere's
    for d in ds.transitions():
        if d["kind"] != "mt_hem":
            continue
        def g(T):
            r = f.closed(T, 1.49, suspend=["GAS"])
            if f.condensed(r) != ["HEMATITE", "MAGNETITE"]:
                return None
            return r.mu["O"] - pdg.mu_o_of_atmosphere(T, *d["atm"])
        from scipy.optimize import brentq
        grid = [d["T"] + k for k in range(-120, 121, 5)]
        vals = [g(T) for T in grid]
        Tm = None
        for a, b, fa, fb in zip(grid[:-1], grid[1:], vals[:-1], vals[1:]):
            if fa is not None and fb is not None and fa * fb <= 0:
                Tm = brentq(g, a, b, xtol=0.05)
                break
        role = "outlier, not fitted" if d["atm"][0] == "CO2" else "fit, hematite term"
        print(f"magnetite/hematite in {d['atm'][0]} {d['atm'][1] or ''}: D&G {d['T'] - K:.0f} C, "
              f"model {Tm - K:.1f} C ({role})" if Tm else
              f"magnetite/hematite in {d['atm']}: not found (bracket values {vals})")
    # the boundary equations Dieckmann 1982 adopted (his Eqs. 23, 24; a_O2 in bar), 900-1400 C
    gg, bs = [], []
    for tc in range(900, 1401, 100):
        T = tc + K
        lp_bar = lambda r: log_p(r.mu["O"], T) - math.log10(1.0e5 / 101325.0)
        gg.append(lp_bar(f.closed(T, 1.25)) - (-29480 / T + 6.75 * math.log10(T) - 10.5))
        bs.append(lp_bar(f.closed(T, 1.49, suspend=["GAS"])) - (-26200 / T + 15.12))
    report("wustite/magnetite log a_O2, Giddings & Gordon 1973 via Dieckmann Eq. 23 (HELD OUT)", "log", gg)
    report("magnetite/hematite log a_O2, Bryant & Smeltzer 1969 via Dieckmann Eq. 24 (HELD OUT)", "log", bs)


def atmospheres(f, report, quick=False):
    """Compositions in fixed atmospheres, wustite (D&G 1945) and liquid (D&G 1946)."""
    fit, held = [], []
    for d in ds.wustite_compositions():
        r = f.open(d["T"], pdg.mu_o_of_atmosphere(d["T"], *d["atm"]))
        if "WUSTITE" not in f.condensed(r):
            continue
        (held if d["role"] == "held_out" else fit).append(f.o_fe(r, "WUSTITE") - d["o_fe"])
    report("wustite O/Fe in CO2/CO, D&G 1945 T.V-VII (fit)", "O/Fe", fit)
    report("wustite O/Fe in CO2-H2, D&G 1945 T.V C (HELD OUT)", "O/Fe", held)
    rows, other = [], 0
    for d in ds.liquid_compositions():
        r = f.open(d["T"], pdg.mu_o_of_atmosphere(d["T"], *d["atm"]))
        if f.condensed(r) != ["FE-O-LIQUID"]:
            other += 1
            continue
        rows.append(f.o_fe(r, "FE-O-LIQUID") - d["o_fe"])
    report(f"liquid O/Fe in 11 atmospheres, D&G 1946 T.I (fit; {other} points not liquid in the model)",
           "O/Fe", rows)
    rows = []
    for d in ds.magnetite_compositions():
        r = f.open(d["T"], pdg.mu_o_of_atmosphere(d["T"], *d["atm"]))
        if "MAGNETITE" in f.condensed(r):
            rows.append(f.o_fe(r, "MAGNETITE") - d["o_fe"])
    report("magnetite O/Fe, D&G 1946 T.II (fit)", "O/Fe", rows)


def melting(f, report):
    """Melting in fixed atmospheres (D&G 1946 T.IV A, B), and at each wustite melting point the
    solid and liquid compositions against D&G 1946 T.VII (held out)."""
    rows, comp_s, comp_l = [], [], []
    tvii = {round(d["T"], 2): d for d in ds.wustite_liquid_compositions()}
    for d in ds.transitions():
        if d["kind"] == "mt_hem" or d["atm"][0] == "iron":
            continue
        mu = lambda T: pdg.mu_o_of_atmosphere(T, *d["atm"])
        T = f.switch_T(lambda T: "FE-O-LIQUID" in f.condensed(f.open(T, mu(T))),
                       d["T"] - 150, d["T"] + 150)
        rows.append((T - d["T"]) if T else float("nan"))
        ref = tvii.get(round(d["T"], 2))
        if T and ref and d["kind"] == "wus_liq":
            below, above = f.open(T - 0.1, mu(T - 0.1)), f.open(T + 0.1, mu(T + 0.1))
            if "WUSTITE" in f.condensed(below):
                comp_s.append(f.o_fe(below, "WUSTITE") - ref["o_fe_solid"])
            if "FE-O-LIQUID" in f.condensed(above):
                comp_l.append(f.o_fe(above, "FE-O-LIQUID") - ref["o_fe_liquid"])
    report("melting in 11 atmospheres, D&G 1946 T.IV A, B (fit)", "K", rows)
    report("wustite O/Fe at its melting point, D&G 1946 T.VII (HELD OUT)", "O/Fe", comp_s)
    report("liquid O/Fe at wustite melting, D&G 1946 T.VII (HELD OUT)", "O/Fe", comp_l)


def invariants(f):
    """Invariant points from closed equilibria, printed for the provenance table."""
    out = {}
    out["eutectoid Fe + wustite + magnetite (560 C, D&G)"] = f.switch_T(
        lambda T: "WUSTITE" in f.condensed(f.closed(T, 1.1)), 700.0, 1000.0)
    out["Fe + wustite + liquid (1371 C, D&G)"] = f.switch_T(
        lambda T: "FE-O-LIQUID" in f.condensed(f.closed(T, 1.03)), 1550.0, 1750.0)
    out["wustite + magnetite + liquid (1424 C, D&G)"] = f.switch_T(
        lambda T: "FE-O-LIQUID" in f.condensed(f.closed(T, 1.25)), 1600.0, 1800.0)
    # magnetite's highest melting point over oxygen pressure (D&G: 1597 C at pO2 0.0575 atm)
    best = (0.0, None)
    for k in range(-12, 3):
        lp = 0.25 * k
        Tm = f.switch_T(lambda T: "FE-O-LIQUID" in f.condensed(f.open(T, pdg.mu_o_of_po2(lp, T))),
                        1700.0, 1950.0)
        if Tm and Tm > best[0]:
            best = (Tm, lp)
    out[f"magnetite melting maximum (1597 C at log pO2 -1.24, D&G); model at log pO2 {best[1]}"] = best[0]
    out["Fe(delta) + Fe(liq) + oxide liquid (1524 C, D&G)"] = f.switch_T(
        lambda T: "FE_LIQUID" in f.condensed(f.closed(T, 0.5)), 1700.0, 1850.0)
    # Phillips & Muan 1960 (held out): magnetite + hematite + liquid at ~16 atm O2, 1566 C
    mu16 = lambda T: pdg.mu_o_of_po2(math.log10(16.0), T)
    out["Mt + Hm + liquid at 16 atm O2 (1566 C, Phillips & Muan 1960, HELD OUT)"] = f.switch_T(
        lambda T: "FE-O-LIQUID" in f.condensed(f.open(T, mu16(T))), 1700.0, 1950.0)
    return out


def main(quick=False):
    f = FeO()
    summary = []

    def report(name, unit, vals):
        v = np.array([x for x in vals if x == x])
        if not len(v):
            print(f"{name}: no points")
            return
        line = (f"{name}: n={len(v)}, mean {v.mean():+.4g}, RMS {math.sqrt((v ** 2).mean()):.4g}, "
                f"max |{np.abs(v).max():.4g}| {unit}")
        print(line)
        summary.append(line)
    boundaries(f, report)
    atmospheres(f, report, quick)
    melting(f, report)
    for k, T in invariants(f).items():
        print(f"{k}: model {T - K:.1f} C" if T else f"{k}: not found")
    return summary


if __name__ == "__main__":
    main("--quick" in sys.argv)
