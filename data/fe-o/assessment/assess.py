"""Fe-O assessment, in stages that each fit a few parameters to the data they control.

    python data/fe-o/assessment/assess.py magnetite|hematite|wustite|liquid [--write]

magnetite: cation vacancies, interstitials and their interaction, to Dieckmann 1982 and Darken
& Gurry 1946 Table II. wustite: the two endmembers and their interaction, to Darken & Gurry
1945. liquid: the FeO1.5 endmember and the Fe2+/Fe3+ term, to Darken & Gurry 1946 (with the
solids held). --write puts the result into build_dat.PARAMS and rewrites Fe-O.dat. Held-out
data are only predicted (validate.py).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "python"))

import build_dat as bd  # noqa: E402
import dataset as ds  # noqa: E402
import phase_diagram as pdg  # noqa: E402

LOG_BAR_TO_ATM = math.log10(1.0e5 / 101325.0)


# ------------------------------------------------------------------ magnetite
MT_NAMES = [("mt_vac", 0), ("mt_vac", 1), ("mt_int", 0), ("mt_int", 1), ("mt_LV", 0)]
MT_SCALE = np.array([1e4, 10.0, 1e4, 10.0, 1e4])


def with_values(names, vec, base=None):
    """PARAMS with the named entries replaced: (key, k) for a pair, (key, n, k) for entry n of
    a list such as ws_L (grown with zeros when n is past its end)."""
    p = json.loads(json.dumps(base or bd.PARAMS))
    for name, v in zip(names, vec):
        if len(name) == 2:
            key, k = name
            t = list(p[key])
            t[k] = float(v)
            p[key] = t
        else:
            key, n, k = name
            width = 2 if key == "ws_L" else 4
            while len(p[key]) <= n:
                p[key].append([0.0] * width)
            p[key][n][k] = float(v)
    for key in p:
        if key in ("ws_L", "liq_Q"):
            p[key] = [tuple(e) for e in p[key]]
        else:
            p[key] = tuple(p[key])
    return p


def current(names):
    out = []
    for name in names:
        if len(name) == 2:
            out.append(bd.PARAMS[name[0]][name[1]])
        else:
            key, n, k = name
            out.append(bd.PARAMS[key][n][k] if n < len(bd.PARAMS[key]) else 0.0)
    return np.array(out, dtype=float)


def magnetite_data():
    out = []
    for d in ds.dieckmann_delta():
        mu = pdg.mu_o_of_po2(d["log_ao2_bar"] + LOG_BAR_TO_ATM, d["T"])
        out.append(dict(d, mu=mu, sigma=max(0.1 * abs(d["delta"]), 5e-4)))
    for d in ds.magnetite_compositions():
        mu = pdg.mu_o_of_atmosphere(d["T"], *d["atm"])
        out.append(dict(d, mu=mu, sigma=0.004))
    fp = ds.fixed_points()
    for name in ("Y", "R'", "S", "V"):
        d = fp[name]
        o_fe = ds.o_fe_of_wt_o(d["wt_o"])
        mu = (pdg.mu_o_of_gas_ratio(d["T"], d["co2_co"]) if d["co2_co"]
              else pdg.mu_o_of_po2(math.log10(d["po2"]), d["T"]))
        out.append(dict(src=f"DG1946 point {name}", T=d["T"], delta=3.0 - 4.0 / o_fe, mu=mu,
                        sigma=0.004, role="fit"))
    return out


# Where hematite must win: up to 1800 K the magnetite/hematite boundary lies below 16 atm
# (Phillips & Muan 1960), so at 50 atm O2 magnetite, however oxidized, must stay above it.
# Without this the fit can make vacancy-rich magnetite (O/Fe up to 2, past maghemite's 1.5)
# stable at low temperature, where no measurement looks.
STABILITY_T = (400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1100.0, 1300.0, 1500.0, 1700.0, 1800.0)


def magnetite_stability(s):
    out = []
    for T in STABILITY_T:
        for lp in (math.log10(50.0), 0.0):
            mu = pdg.mu_o_of_po2(lp, T)
            try:
                mfe_mt = s.mt_at_mu_o(mu, T)[4]
            except ValueError:
                mfe_mt = -1e9
            mfe_hem = (s.g("HEMATITE", T) - 3 * mu) / 2
            if lp == 0.0 and T > 1650:
                continue        # magnetite is stable in 1 atm O2 above the 1457 C boundary
            out.append((T, lp, mfe_mt - mfe_hem))
    return out


def magnetite_residuals(vec, data, detail=False):
    s = pdg.Solids(with_values(MT_NAMES, vec * MT_SCALE))
    res, rows = [], []
    for T, lp, gap in magnetite_stability(s):
        res.append(min(gap - 2000.0, 0.0) / 200.0)    # a 2 kJ margin per Fe, else penalized
    for d in data:
        try:
            dm = s.mt_at_mu_o(d["mu"], d["T"])[2]
        except ValueError:          # a trial step where the vacancy endmember runs away
            dm = 1.0
        res.append((dm - d["delta"]) / d["sigma"])
        rows.append((d["src"], d["T"], d["delta"], dm))
    return (np.array(res), rows) if detail else np.array(res)


def fit_magnetite(write=False):
    data = magnetite_data()
    p0 = current(MT_NAMES) / MT_SCALE
    r = least_squares(magnetite_residuals, p0, args=(data,), x_scale=1.0, diff_step=1e-4)
    vec = r.x * MT_SCALE
    res, rows = magnetite_residuals(r.x, data, detail=True)
    print("magnetite:", dict(zip([f"{k}[{i}]" for k, i in MT_NAMES], np.round(vec, 3))))
    print(f"  weighted RMS {math.sqrt(np.mean(res ** 2)):.2f} over {len(res)}")
    for src in sorted({x[0].split()[0] + " " + x[0].split()[1] if "DG" in x[0] else x[0] for x in rows}):
        sel = [x for x in rows if x[0].startswith(src)]
        print(f"  {src:22s} n={len(sel):3d}  RMS d(delta) {math.sqrt(np.mean([(m - o) ** 2 for _, _, o, m in sel])):.4f}")
    if write:
        save(with_values(MT_NAMES, vec))
    return vec


def save(p):
    text = (HERE.parent / "build_dat.py").read_text(encoding="utf-8")
    start = text.index("PARAMS = {")
    end = text.index("\n}\n", start) + 3
    body = ["PARAMS = {"]
    old = text[start:end]
    for key, val in p.items():
        # keep the comment lines that precede each key in the original block
        i = old.index(f'    "{key}"')
        j = old.rfind("\n", 0, i)
        k = j
        while True:
            prev = old.rfind("\n", 0, k)
            line = old[prev + 1:k]
            if line.strip().startswith("#"):
                k = prev
            else:
                break
        body.append(old[k + 1:j] if k < j else "")
        body.append(f'    "{key}": {val!r},')
    new = "\n".join(b for b in body if b) + "\n}\n"
    (HERE.parent / "build_dat.py").write_text(text[:start] + new + text[end:], encoding="utf-8")
    import importlib
    importlib.reload(bd)
    print("wrote", bd.build())


# ------------------------------------------------------------------ hematite
HM_NAMES = [("hem_shift", 0), ("hem_shift", 1)]
HM_SCALE = np.array([1e3, 1.0])


def hematite_residuals(vec, data, detail=False):
    from scipy.optimize import brentq
    s = pdg.Solids(with_values(HM_NAMES, vec * HM_SCALE))
    res, rows = [], []
    for d in data:
        g = lambda T: s.mu_o_mt_hem(T) - pdg.mu_o_of_atmosphere(T, *d["atm"])
        Tm = brentq(g, d["T"] - 250, d["T"] + 150, xtol=0.01)
        sig = max(d["sigma_T"], 3.0)
        res.append((Tm - d["T"]) / sig)
        rows.append(("T_mt_hem", d["src"] + " " + d["atm"][0], d["T"], d["T"], Tm, sig))
    return (np.array(res), rows) if detail else np.array(res)


def bryant_smeltzer(s):
    """Model minus Bryant & Smeltzer 1969 (Dieckmann's Eq. 24), log a_O2 in bar, 900-1400 C."""
    out = []
    for tc in range(900, 1401, 100):
        T = tc + ds.K
        lp = pdg.log10_po2_of_mu_o(s.mu_o_mt_hem(T), T) - math.log10(1.0e5 / 101325.0)
        out.append((tc, lp - (-26200.0 / T + 15.12)))
    return out


def fit_hematite(write=False):
    """The hematite phase against the magnetite/hematite temperatures of D&G 1946 Table IV C,
    with magnetite's measured nonstoichiometry in place."""
    # D&G's pure-CO2 point (1130 +- 10 C) is left out: there the oxygen pressure is only CO2's
    # own dissociation, and Bryant & Smeltzer's boundary puts that pressure at 1084 C
    data = [d for d in ds.transitions() if d["kind"] == "mt_hem" and d["atm"][0] != "CO2"]
    r = least_squares(hematite_residuals, current(HM_NAMES) / HM_SCALE, args=(data,), diff_step=1e-3)
    res, rows = hematite_residuals(r.x, data, detail=True)
    print("hematite:", dict(zip([str(n) for n in HM_NAMES], np.round(r.x * HM_SCALE, 2))))
    for key, src, T, obs, mod, sig in rows:
        print(f"  {src:28s} {obs - 273.15:7.1f} C  model {mod - 273.15:7.1f}  (sigma {sig})")
    s = pdg.Solids(with_values(HM_NAMES, r.x * HM_SCALE))
    print("  held out, Bryant & Smeltzer log a_O2 model - eq.:",
          ", ".join(f"{tc} C {v:+.2f}" for tc, v in bryant_smeltzer(s)))
    if write:
        save(with_values(HM_NAMES, r.x * HM_SCALE))


# ------------------------------------------------------------------ wustite
WS_NAMES = [("ws_feo", 0), ("ws_feo", 1), ("ws_fe23o", 0), ("ws_fe23o", 1),
            ("ws_L", 0, 0), ("ws_L", 0, 1), ("ws_L", 1, 0), ("ws_L", 1, 1)]
WS_SCALE = np.array([1e4, 10.0, 1e4, 10.0, 1e4, 10.0, 1e4, 10.0])
X_RH = 3.0 * (1.0 - 0.947)          # FE2/3O fraction of R&H's Fe0.947O
SIG = dict(comp=0.002, comp_xii=0.004, gas_fe=0.005, gas_mt=0.01, gas_xii=0.01,
           eutectoid=10.0, rh=1500.0)


def wustite_data():
    comp = [dict(d, mu=pdg.mu_o_of_atmosphere(d["T"], *d["atm"])) for d in ds.wustite_compositions()]
    fe = [dict(d, mu=pdg.mu_o_of_gas_ratio(d["T"], d["co2_co"])) for d in ds.iron_wustite_gas()]
    mt = [dict(d, mu=pdg.mu_o_of_atmosphere(d["T"], *d["atm"])) for d in ds.wustite_magnetite_gas()]
    bnd = ds.boundary_compositions()
    for d in bnd:
        if "co2_co" in d:
            d["mu"] = pdg.mu_o_of_gas_ratio(d["T"], d["co2_co"])
    return dict(comp=comp, fe=fe, mt=mt, bnd=bnd)


def eutectoid_T(s, lo=700.0, hi=1000.0):
    from scipy.optimize import brentq
    f = lambda T: s.mu_o_fe_wus(T)[0] - s.mu_o_wus_mt(T)[0]
    return brentq(f, lo, hi, xtol=0.01)


def wustite_residuals(vec, data, detail=False, roles=("fit",)):
    p = with_values(WS_NAMES, vec * WS_SCALE)
    s = pdg.Solids(p)
    res, rows = [], []
    add = lambda key, src, T, obs, mod, sig: (res.append((mod - obs) / sig),
                                             rows.append((key, src, T, obs, mod, sig)))
    rt10 = lambda T: pdg.R * T * math.log(10.0)
    for d in data["comp"]:
        if d["role"] not in roles:
            continue
        x = s.wus_x_at_mu_o(d["mu"], d["T"])
        add("comp", d["src"], d["T"], d["o_fe"], s.wus_o_fe(x) if x else 2.0, SIG["comp"])
    fe_cache, mt_cache = {}, {}
    fe_b = lambda T: fe_cache.setdefault(T, s.mu_o_fe_wus(T))
    mt_b = lambda T: mt_cache.setdefault(T, s.mu_o_wus_mt(T))
    if "fit" in roles:
        for d in data["fe"]:
            add("gas_fe", d["src"], d["T"], 0.0, (fe_b(d["T"])[0] - d["mu"]) / rt10(d["T"]), SIG["gas_fe"])
        for d in data["mt"]:
            add("gas_mt", d["src"], d["T"], 0.0, (mt_b(d["T"])[0] - d["mu"]) / rt10(d["T"]), SIG["gas_mt"])
        for d in data["bnd"]:
            b = fe_b(d["T"]) if d["side"] == "Fe" else mt_b(d["T"])
            sig = SIG["comp_xii"] if "XII" in d["src"] else SIG["comp"]
            add("bnd_" + d["side"], d["src"], d["T"], d["o_fe"], s.wus_o_fe(b[1]), sig)
            if "mu" in d:
                add("gas_xii_" + d["side"], d["src"], d["T"], 0.0, (b[0] - d["mu"]) / rt10(d["T"]),
                    SIG["gas_xii"])
        try:
            te = eutectoid_T(s)
        except ValueError:
            te = 1000.0
        add("eutectoid", "DG1946 point Q (560 C)", 833.15, 833.15, te, SIG["eutectoid"])
        rh = s.iv
        for T in (900.0, 1100.0, 1300.0, 1500.0):
            g_rh = pdg.em.gibbs(pdg.em.rh_intervals("wustite"), T)
            add("rh_G", "R&H 1995 Fe0.947O", T, g_rh, s.wus_g(X_RH, T), SIG["rh"])
    res = np.array(res)
    return (res, rows) if detail else res


def report_rows(rows):
    groups = {}
    for key, src, T, obs, mod, sig in rows:
        groups.setdefault((key, src.split(" expt")[0]), []).append((mod - obs, sig))
    for (key, src), v in sorted(groups.items()):
        d = np.array([a for a, _ in v])
        print(f"  {key:12s} {src:28s} n={len(v):3d}  RMS {math.sqrt(np.mean(d ** 2)):.4f}  "
              f"mean {np.mean(d):+.4f}  (sigma {v[0][1]})")


def fit_wustite(write=False):
    data = wustite_data()
    p0 = current(WS_NAMES) / WS_SCALE
    r = least_squares(wustite_residuals, p0, args=(data,), diff_step=1e-5)
    vec = r.x * WS_SCALE
    res, rows = wustite_residuals(r.x, data, detail=True)
    print("wustite:", dict(zip([str(n) for n in WS_NAMES], np.round(vec, 3))))
    print(f"  weighted RMS {math.sqrt(np.mean(res ** 2)):.2f} over {len(res)}")
    report_rows(rows)
    _, held = wustite_residuals(r.x, data, detail=True, roles=("held_out",))
    print("  held out:")
    report_rows(held)
    if write:
        save(with_values(WS_NAMES, vec))
    return vec


# ------------------------------------------------------------------ liquid
LQ_NAMES = [("liq_feo15", 0), ("liq_feo15", 1), ("liq_Q", 0, 2), ("liq_Q", 0, 3), ("liq_Q", 1, 2),
            ("liq_feo_shift", 0), ("liq_feo_shift", 1)]
LQ_SCALE = np.array([1e4, 10.0, 1e4, 10.0, 1e4, 1e3, 1.0])
LQ_POWERS = [(0, 0), (1, 0)]          # (p, q) of each liq_Q entry, chi_Fe2^p chi_Fe3^q
SOLIDS = ["WUSTITE", "MAGNETITE", "BCC_A2", "FCC_A1", "HEMATITE", "FE_LIQUID"]


class Engine:
    """The written .dat at one parameter set, read by the engine."""

    def __init__(self, p):
        import os
        import tempfile
        import mqmqa
        from mqmqa import gem
        self.gem = gem
        path = Path(tempfile.gettempdir()) / f"_fe-o_assess_{os.getpid()}.dat"
        bd.build(p, out=path, gas=True)
        self.db = mqmqa.Database.read(str(path))
        self.s = pdg.Solids(p)

    def liquid_mu(self, T, o_fe):
        r = self.gem.equilibrium(self.db, T, {"Fe": 1.0, "O": o_fe}, suspend=SOLIDS + ["GAS"])
        return r.mu["O"], r.mu["FE"]

    def liquid_mu_fe_at(self, T, mu_o):
        """mu_Fe of the liquid open to oxygen at mu_O (an O2 reservoir at that pressure)."""
        lp = pdg.log10_po2_of_mu_o(mu_o, T)
        r = self.gem.equilibrium(self.db, T, {"Fe": 1.0, "O": 4.0}, suspend=SOLIDS,
                                 P=10 ** lp * 101325.0)
        return r.mu["FE"], r

    def iron_saturated_liquid(self, T):
        """(O/Fe, mu_O) of the liquid in equilibrium with iron: one equilibrium with iron in
        excess and only the liquid and the iron phases present."""
        r = self.gem.equilibrium(self.db, T, {"Fe": 1.0, "O": 0.9},
                                 suspend=["GAS", "WUSTITE", "MAGNETITE", "HEMATITE"])
        liq = [st for st in r.sets if st.phase == "FE-O-LIQUID"]
        if not liq:
            raise ValueError(f"no oxide liquid with iron at {T} K")
        x = liq[0].x
        return x["O"] / x["FE"], r.mu["O"]

    def solid_mu_fe(self, kind, T, mu_o):
        if kind == "wus":
            x = self.s.wus_x_at_mu_o(mu_o, T)
            return self.s.wus_mu(x, T)[0]
        if kind == "mt":
            return self.s.mt_at_mu_o(mu_o, T)[4]
        if kind == "fe":
            return self.s.g_fe(T)[0]
        raise ValueError(kind)

    def melting_T(self, kind, atm, T0, span=150.0):
        """T where the liquid and the solid, both open to the atmosphere, have one mu_Fe."""
        from scipy.optimize import brentq

        def mu_o(T):
            if atm[0] == "iron":
                return self.iron_saturated_liquid(T)[1]
            return pdg.mu_o_of_atmosphere(T, *atm)

        def f(T):
            m = mu_o(T)
            solid = "fe" if atm[0] == "iron" else kind
            if atm[0] == "iron":
                # liquid + iron + wustite: wustite's mu_Fe at the iron-saturated liquid's mu_O
                return self.solid_mu_fe("wus", T, m) - self.s.g_fe(T)[0]
            return self.liquid_mu_fe_at(T, m)[0] - self.solid_mu_fe(solid, T, m)
        a, b = T0 - span, T0 + span
        fa, fb = f(a), f(b)
        if fa * fb > 0:
            return a if abs(fa) < abs(fb) else b
        return brentq(f, a, b, xtol=0.05)


def liquid_data():
    comp = [dict(d, mu=pdg.mu_o_of_atmosphere(d["T"], *d["atm"])) for d in ds.liquid_compositions()]
    fesat_comp, fesat_gas = ds.liquid_iron_saturated()
    for d in fesat_gas:
        d["mu"] = pdg.mu_o_of_gas_ratio(d["T"], d["atm"][1])
    trans = [d for d in ds.transitions() if d["kind"] != "mt_hem"]
    # the peritectic I-H-S: liquid + wustite + magnetite at pCO2/pCO 16.22 (D&G 1946 p. 805)
    for kind in ("wus_liq", "mt_liq"):
        trans.append(dict(src="DG1946 IHS", kind=kind, T=1424.0 + ds.K, sigma_T=1.0,
                          atm=("CO2/CO", 16.22), role="fit"))
    return dict(comp=comp, fesat_comp=fesat_comp, fesat_gas=fesat_gas, trans=trans)


SIG_LQ = dict(logp=0.05, logp_oxidizing=0.10, fesat_comp=0.003, fesat_gas=0.005, T_min=3.0)


def liquid_residuals(vec, data, detail=False):
    p = with_values(LQ_NAMES, vec * LQ_SCALE)
    p["liq_Q"] = [(pq[0], pq[1], q[2], q[3]) for pq, q in zip(LQ_POWERS, p["liq_Q"])]
    e = Engine(p)
    res, rows = [], []

    def add(key, src, T, obs, mod, sig):
        res.append((mod - obs) / sig)
        rows.append((key, src, T, obs, mod, sig))
    for d in data["comp"]:
        mu, _ = e.liquid_mu(d["T"], d["o_fe"])
        sig = SIG_LQ["logp_oxidizing"] if d["series"] in "JKL" else SIG_LQ["logp"]
        add("liq_logpO2", d["src"] + d["series"], d["T"], pdg.log10_po2_of_mu_o(d["mu"], d["T"]),
            pdg.log10_po2_of_mu_o(mu, d["T"]), sig)
    for d in data["fesat_comp"]:
        x, _ = e.iron_saturated_liquid(d["T"])
        add("fesat_O/Fe", d["src"], d["T"], d["o_fe"], x, SIG_LQ["fesat_comp"])
    for d in data["fesat_gas"]:
        _, mu = e.iron_saturated_liquid(d["T"])
        add("fesat_gas", d["src"], d["T"], 0.0, (mu - d["mu"]) / (pdg.R * d["T"] * math.log(10)),
            SIG_LQ["fesat_gas"])
    for d in data["trans"]:
        kind = "wus" if d["kind"] == "wus_liq" else "mt"
        Tm = e.melting_T(kind, d["atm"], d["T"])
        add("T_" + d["kind"], d["src"], d["T"], d["T"], Tm, max(d["sigma_T"], SIG_LQ["T_min"]))
    res = np.array(res)
    return (res, rows) if detail else res


def fit_liquid(write=False):
    data = liquid_data()
    p0 = current(LQ_NAMES) / LQ_SCALE
    r = least_squares(liquid_residuals, p0, args=(data,), diff_step=1e-4, max_nfev=25, verbose=2)
    vec = r.x * LQ_SCALE
    res, rows = liquid_residuals(r.x, data, detail=True)
    print("liquid:", dict(zip([str(n) for n in LQ_NAMES], np.round(vec, 3))))
    print(f"  weighted RMS {math.sqrt(np.mean(res ** 2)):.2f} over {len(res)}")
    report_rows(rows)
    for key, src, T, obs, mod, sig in rows:
        if key.startswith("T_"):
            print(f"    {src:14s} {key:10s} {obs - 273.15:7.1f} C  model {mod - 273.15:7.1f}")
    if write:
        p = with_values(LQ_NAMES, vec)
        p["liq_Q"] = [(pq[0], pq[1], q[2], q[3]) for pq, q in zip(LQ_POWERS, p["liq_Q"])]
        save(p)
    return vec


if __name__ == "__main__":
    stage = sys.argv[1]
    write = "--write" in sys.argv
    {"magnetite": fit_magnetite, "hematite": fit_hematite, "wustite": fit_wustite,
     "liquid": fit_liquid}[stage](write=write)
