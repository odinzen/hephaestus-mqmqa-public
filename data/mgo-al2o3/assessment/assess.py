"""Assess the MgO-Al2O3 system on the shipped pure phases (build_dat.py imports them).

Order of evidence: the defect-spinel calorimetry fixes the Al8/3O4 enthalpy and the spinel
mixing enthalpy; the solid-solution boundaries (Fujii 2000, Alper 1962) set the defect entropies
and the MgO-side species; the liquidus and invariants set the liquid terms, which are few.
Data marked held in dataset.py, and Fujii's activities, are predicted and reported, never fitted.
Solids must also stay above the stable planes where no data reach (the stability guard in rows).

Liquid residuals are driving forces at the measured point: at the measured liquid composition
and temperature each solid named should touch the liquid's tangent plane, and none fall below it.
A driving force per cation unit over 25 J/K (a typical fusion entropy per cation) is a
temperature error, scaled by the stated sigma. Solid boundaries are solved exactly and compared
in composition.

Run:  python assess.py [--fit] [--liq=00ab,01a] [--sro=X] [--spinel-entropy] [--p0=...]
      (from this folder; the engine must be built)
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "python"))

import build_dat as bd                         # noqa: E402
import dataset as ds                           # noqa: E402
import phase_diagram as pdg                    # noqa: E402

S_FUS = 25.0
# Liquid terms (p, q, with T part): (a + b T) chi_Mg^p chi_Al^q. --liq=00ab,01a picks others.
LIQ = [(0, 0, True)]
for _arg in sys.argv:
    if _arg.startswith("--liq="):
        LIQ = [(int(t[0]), int(t[1]), t.endswith("ab")) for t in _arg[6:].split(",")]
SOLID = ["h_def", "s_def", "l_sp_a", "l_sp_b", "h_exc", "s_exc", "h_alo", "s_alo", "l_per"]
# --sro=X holds the liquid's ordering composition instead of fitting it
SRO_FIXED = next((float(a[6:]) for a in sys.argv if a.startswith("--sro=")), None)
# --spinel-entropy: sensitivity study for the write-up to Michael, not the assessment. Frees an
# entropy added to the shipped MgAl2O4 and fits Fujii's Gibbs energies of formation with it.
SP_S = "--spinel-entropy" in sys.argv
if SP_S:
    SOLID = SOLID + ["ds_sp"]
NAMES = (([] if SRO_FIXED is not None else ["sro_x"])
         + [f"liq{p}{q}_{c}" for p, q, tb in LIQ for c in ("ab" if tb else "a")] + SOLID + ["dh0"])
# dh0 is the heat of solution of MgAl2O4 in the calorimeter's solvent, a nuisance of that dataset
_SC = {"ds_sp": 5.0, "sro_x": 0.05, "h_def": 5e3, "s_def": 5.0, "l_sp_a": 5e3, "l_sp_b": 5.0,
       "h_exc": 2e4, "s_exc": 5.0, "h_alo": 1e4, "s_alo": 5.0, "l_per": 2e4, "dh0": 5.0}
SCALE = np.array([_SC.get(k, 10.0 if k.endswith("_b") else 5e4) for k in NAMES])
# Entropy priors J/K. The Mg4O4 and Al2/3O entropies also carry configurational entropy of
# arrangements the species model does not resolve, hence the wider priors.
PRIORS = {"s_def": 10.0, "l_sp_b": 10.0, "s_exc": 20.0, "s_alo": 20.0,
          **{k: 15.0 for k in NAMES if k.startswith("liq") and k.endswith("_b")}}


def params_of(p):
    v = dict(zip(NAMES, p))
    liq = [(pp, q, v[f"liq{pp}{q}_a"], v.get(f"liq{pp}{q}_b", 0.0)) for pp, q, _ in LIQ]
    return dict(liq=liq, sro_x=v.get("sro_x", SRO_FIXED), **{k: v[k] for k in SOLID})


def stored():
    a = bd.ASSESSED
    liq = {(p, q): (x, y) for p, q, x, y in a["liq"]}
    v = dict(sro_x=a["sro_x"] or 0.4, dh0=61.6843, **{k: a.get(k, 0.0) for k in SOLID})
    for p, q, _ in LIQ:
        v[f"liq{p}{q}_a"], v[f"liq{p}{q}_b"] = liq.get((p, q), (0.0, 0.0))
    return [v[k] for k in NAMES]


BRACKET = {("SPINEL", "CORUNDUM"): (2 / 3 + 1e-7, 1 - 1e-7),
           ("SPINEL", "PERICLASE"): (0.2, 2 / 3 - 1e-7),
           ("PERICLASE", "SPINEL"): (1e-7, 0.6)}


def boundary(m, phase, other, T):
    try:
        return m.boundary(phase, other, T, *BRACKET[(phase, other)])
    except ValueError:
        return None


def potentials_3(m, T):
    """(m, a) of spinel + corundum at T, or None."""
    x = boundary(m, "SPINEL", "CORUNDUM", T)
    return None if x is None else m.spinel.at_x(x, T)[1:]


def periclase_solidus(m, T):
    """x of periclase in equilibrium with the liquid at T."""
    f = lambda x: m.phi_liquid(*m.periclase.at_x(x, T)[1:], T, lo=0.02, hi=0.5, n=9)[0]
    try:
        return brentq(f, 1e-4, 0.4, xtol=1e-6)
    except ValueError:
        return None


def rows(p, held):
    """Every residual as (tag, value, info); `held` selects the held-out set instead."""
    v = dict(zip(NAMES, p))
    m = pdg.Model(params_of(p))
    out = []

    def add(tag, r, info=""):
        out.append((tag, float(r), info))

    def df_rows(tag, x, T, sig, on, src):
        mu = m.liquid_potentials(x, T)
        for ph in ("PERICLASE", "SPINEL", "CORUNDUM"):
            d, xs = m.phi(ph, *mu, T)
            if ph in on:
                add(f"{tag} {ph}", d / (S_FUS * sig), f"{src}: dG {d:+.0f} J at {T:.0f} K, x_s {xs:.4f}")
            else:
                add(f"   {ph} above the liquid", min(d, 0.0) / (S_FUS * sig), f"dG {d:+.0f}")
        return mu

    if not held:
        for r in ds.LIQUIDUS:
            df_rows(f"liq x={r['x']:.3f}", r["x"], r["T"], r["sig"], (r["phase"],), r["src"])
    for r in ds.EUTECTICS:
        if r["held"] != held:
            continue
        if r["x"] is None:
            mu = potentials_3(m, r["T"])
            if mu is None:
                add(f"eutectic {r['solids']}", 10.0, "no spinel + corundum")
                continue
            d, xl = m.phi_liquid(*mu, r["T"], lo=0.5, hi=1 - 1e-4)
            add(f"eutectic {'+'.join(r['solids'])}", d / (S_FUS * r["sig"]),
                f"{r['src']}: liquid dG {d:+.0f} J at {r['T']:.0f} K, x_L {xl:.4f}")
            continue
        mu = df_rows(f"eutectic", r["x"], r["T"], r["sig"], r["solids"], r["src"])
        for ph, (xm, x1) in r["x_solid"].items():
            _, xs = m.phi(ph, *mu, r["T"])
            add(f"eutectic {ph} composition", (xs - xm) / abs(x1 - xm),
                f"x {xs:.4f} vs {xm:.4f}")
    for r in ds.SPINEL_MELTING:
        if r["held"] != held:
            continue
        mu = m.liquid_potentials(2 / 3, r["T"])
        d, xs = m.phi("SPINEL", *mu, r["T"])
        add("spinel melting", d / (S_FUS * r["sig"]), f"{r['src']}: dG {d:+.0f} J at {r['T']:.0f} K")
    for r in ds.BOUNDARIES:
        if r["held"] != held:
            continue
        x = boundary(m, r["phase"], r["other"], r["T"])
        if x is None:
            add(f"{r['phase']}|{r['other']} {r['T']:.0f}", 10.0, "no boundary")
            continue
        add(f"{r['phase']}|{r['other']} {r['T']:.0f} K", (x - r["x"]) / r["sig"],
            f"{r['src']}: {pdg.mol_al2o3(x):.1f} vs {pdg.mol_al2o3(r['x']):.1f} mol% Al2O3")
    if held:
        # Fujii's activities, pure periclase and corundum the reference states. Reported as the
        # error in ln a; 0.3 is a factor 1.35, about their own scatter at the saturation limits.
        for T, p, a_al, a_mg in ds.ACTIVITIES:
            x = pdg.x_from_mol_al2o3(p)
            if not 0.5 < x < 0.95:
                continue
            _, mm, aa = m.spinel.at_x(x, T)
            RT = pdg.R * T
            la_mg = (mm - bd.gibbs(bd.G_PERICLASE, T)) / RT
            la_al = (2 * aa - bd.gibbs(bd.G_CORUNDUM, T)) / RT
            add(f"a(MgO) {T} K {p} mol%", (la_mg - math.log(a_mg)) / 0.3,
                f"Fujii 2000 Table 5: {math.exp(la_mg):.3f} vs {a_mg:.3f}")
            add(f"a(Al2O3) {T} K {p} mol%", (la_al - math.log(a_al)) / 0.3,
                f"Fujii 2000 Table 5: {math.exp(la_al):.3f} vs {a_al:.3f}")
        return out
    for r in ds.PERICLASE_SOLIDUS:
        x = periclase_solidus(m, r["T"])
        add(f"periclase solidus {r['T']:.0f} K", 10.0 if x is None else (x - r["x"]) / r["sig"],
            f"{r['src']}: {100 - pdg.wt_mgo(x) if x else float('nan'):.1f} vs "
            f"{100 - pdg.wt_mgo(r['x']):.1f} wt% Al2O3")
    corr = 4.0 / 3.0 * ds.DH_SOLN_CORUNDUM - v["h_def"] / 1000.0
    for x, h in ds.DH_SOLN:
        model = (1 - x) * v["dh0"] + x * corr - x * (1 - x) * v["l_sp_a"] / 1000.0
        add(f"dH_soln x={x}", (model - h) / ds.DH_SOLN_SIG, f"{model:.2f} vs {h:.2f} kJ")
    g, sg = ds.GAMMA_AL2O3
    add("gamma-Al2O3 enthalpy", (v["h_def"] / 1000.0 * 0.75 - g) / sg,
        f"{v['h_def'] * 0.75 / 1000:.2f} vs {g} kJ per Al2O3")
    if SP_S:
        for T, dg in ds.DG_SPINEL:
            g = (bd.gibbs(bd.species_coeffs(params_of(p))["MgAl2O4"], T)
                 - bd.gibbs(bd.G_PERICLASE, T) - bd.gibbs(bd.G_CORUNDUM, T)) / 1000.0
            add(f"dG spinel {T} K", (g - dg) / 4.0, f"Fujii 2000 Table 2: {g:.2f} vs {dg} kJ")
    for k, s in PRIORS.items():
        add(f"prior {k}", v[k] / s, f"{v[k]:.2f}")
    # No solid where no data reach. Periclase rich in Al2/3O (a rock-salt alumina) must stay
    # above the spinel + corundum plane and above the Al-rich liquid, and spinel above the liquid
    # once it has melted; v0.1 trial fits that lacked these made the rock-salt phase stable near
    # 2300 K beside corundum. 50 J per cation unit is one sigma.
    for T in (1700.0, 2000.0, 2200.0, 2300.0):
        mu = potentials_3(m, T)
        if mu is not None:
            d, _ = m.phi("PERICLASE", *mu, T)
            add(f"   no periclase beside corundum {T:.0f} K", min(d, 0.0) / 50.0, f"{d:+.0f}")
    # points inside the liquid field, then periclase near MgO where spinel's Mg4O4 could intrude
    for T, xs in ((2450.0, (0.5, 2 / 3, 0.8, 0.95)), (2700.0, (0.3, 0.5, 2 / 3, 0.8, 0.95)),
                  (3000.0, (0.2, 0.5, 0.8))):
        for x in xs:
            mu = m.liquid_potentials(x, T)
            for ph in ("SPINEL", "PERICLASE"):
                d, _ = m.phi(ph, *mu, T)
                add(f"   no {ph} above the liquid {T:.0f} K x={x:.2f}", min(d, 0.0) / 50.0,
                    f"{d:+.0f}")
    for T in (2600.0, 2900.0, 3050.0):
        _, mm, aa = m.periclase.at_x(0.02, T)
        d, _ = m.phi("SPINEL", mm, aa, T)
        add(f"   no spinel beside periclase {T:.0f} K", min(d, 0.0) / 50.0, f"{d:+.0f}")
    # no liquid below the subsolidus at 1900 K, on either side of spinel
    for other in ("CORUNDUM", "PERICLASE"):
        x = boundary(m, "SPINEL", other, 1900.0)
        if x is not None:
            d, _ = m.phi_liquid(*m.spinel.at_x(x, 1900.0)[1:], 1900.0)
            add(f"   no liquid at 1900 K beside {other}", min(d, 0.0) / 500.0, f"{d:+.0f}")
    return out


def residuals(p):
    return np.array([r for _, r, _ in rows(p, held=False)])


def _column(args):
    p, j, dp = args
    q = np.array(p, float)
    q[j] += dp
    return residuals(q)


def report(p):
    for held in (False, True):
        print("\n  HELD OUT (predicted, not fitted)" if held else "  FITTED")
        res = []
        for tag, r, info in rows(p, held):
            if tag.startswith("   ") and r == 0.0:
                continue
            res.append(r)
            print(f"  {tag:40s} {info:58s} r={r:+6.2f}")
        res = np.array(res)
        print(f"  RMS residual = {np.sqrt(np.mean(res ** 2)):.2f} over {len(res)}")
    print("\n  params:", {k: round(float(x), 2) for k, x in zip(NAMES, p)})


if __name__ == "__main__":
    p0 = stored()
    for arg in sys.argv:
        if arg.startswith("--p0="):
            p0 = [float(x) for x in arg[5:].split(",")]
    if "--fit" in sys.argv:
        from concurrent.futures import ProcessPoolExecutor
        n = [0]

        def fun(u):
            n[0] += 1
            r = residuals((u - 1.0) * SCALE)
            print(f"  eval {n[0]:3d} cost={0.5 * float(r @ r):.3f} p0="
                  + ",".join(f"{x:.6g}" for x in (u - 1.0) * SCALE), flush=True)
            return r

        # forward differences, one column per worker
        with ProcessPoolExecutor(max_workers=min(len(NAMES), 8)) as pool:
            def jac(u):
                r0 = residuals((u - 1.0) * SCALE)
                h = 1e-3 * np.maximum(np.abs(u), 1.0)
                cols = list(pool.map(_column, [((u - 1.0) * SCALE, j, h[j] * SCALE[j])
                                               for j in range(len(u))]))
                return np.column_stack([(c - r0) / h[j] for j, c in enumerate(cols)])
            u = least_squares(fun, 1.0 + np.asarray(p0) / SCALE, jac=jac, max_nfev=200,
                              x_scale=1.0, ftol=1e-6, xtol=1e-6).x
        p0 = list((u - 1.0) * SCALE)
    report(p0)
