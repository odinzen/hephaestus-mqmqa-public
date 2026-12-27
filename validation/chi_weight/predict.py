"""Predict every computable target of conditions.json at both chi weights, with the precision bar.

    python validation/chi_weight/predict.py [--samples 20] [--workers 12] [--only L19,L21]

The model is the paper's (paper_energy.py: MQM Part IV with Lambotte and Chartrand's
modifications and Eqs. 21 and 22) for the liquid, and Table 1 (the case file, checked by
check_case.py) for the solids. Every target is solved as saturation equations: the liquid,
minimized at its composition (liquid.py), sits on the plane of each named solid. Unknowns are T
and the free liquid composition; equations are one per solid:

  melting of a pure phase or congruent compound   1 solid, composition fixed
  binary eutectic or peritectic on an edge        2 solids, 1 composition coordinate
  section eutectic (the Alkemade saddle)          2 solids, liquid on the section
  ternary eutectic                                3 solids, 2 coordinates
  liquidus at a composition                       the solid with the highest saturation T

Which solids take part in an edge invariant, and whether a compound melts congruently, is read
from gem on the edges (where the engine's energy equals the paper's, check_energy.py, item 2)
before solving. Then each target is computed at weight 0.5 and 1.0 from the printed parameters,
and again with every printed number moved uniformly within half its last digit (the same draw
for both weights; `--samples` sets, fixed seed). r is the largest change from the printed
result over the samples at either weight. Also computed, for the record and without r: the
engine as shipped (its own liquid energy plus Eqs. 21 and 22) at both weights, and the paper's
model with the other reading of MQM Part IV Eq. 37 (Delta g deg_NaSi/FO at half, "paper_half").

Writes predictions.json. No published value is read.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, root

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO / "python"), str(HERE)]
import build_case as B  # noqa: E402
import liquid as Lq  # noqa: E402
import paper_energy as P  # noqa: E402

COND = json.loads((HERE / "conditions.json").read_text())
SEED = 20111678

# formulas, element amounts per formula unit
F = {"Na2O": {"Na": 2, "O": 1}, "SiO2": {"Si": 1, "O": 2}, "NaF": {"Na": 1, "F": 1},
     "SiF4": {"Si": 1, "F": 4}, "Na10SiO7": {"Na": 10, "Si": 1, "O": 7},
     "Na4SiO4": {"Na": 4, "Si": 1, "O": 4}, "Na6Si2O7": {"Na": 6, "Si": 2, "O": 7},
     "Na2SiO3": {"Na": 2, "Si": 1, "O": 3}, "Na2Si2O5": {"Na": 2, "Si": 2, "O": 5},
     "Na6Si8O19": {"Na": 6, "Si": 8, "O": 19}, "Na2SiF6": {"Na": 2, "Si": 1, "F": 6},
     "Na2Si1.5O4": {"Na": 2, "Si": 1.5, "O": 4}, "Na2Si2.33O5.66": {"Na": 2, "Si": 2.33, "O": 5.66}}
SOLIDS = ["Na2O", "SiO2", "NaF", "Na10SiO7", "Na4SiO4", "Na6Si2O7", "Na2SiO3", "Na2Si2O5",
          "Na6Si8O19", "Na2SiF6"]


BASE = {B.phase_name(name): base for name, base in B.compounds()}   # phase -> formula


def mix(*parts):
    """sum of coefficient x formula, as element amounts"""
    out = {}
    for c, f in parts:
        for e, v in F[f].items():
            out[e] = out.get(e, 0.0) + c * v
    return out


def atoms(b):
    return sum(b.values())


# ---- composition coordinates of each kind of target ----
def edge(a, b):
    return lambda u: mix((1 - u[0], a), (u[0], b))


def section(a):
    return lambda u: mix((1 - u[0], "NaF"), (u[0], a))


def ternary(u):
    """mole fractions (NaF, SiO2), Na2O the rest (footnote c)"""
    return mix((u[0], "NaF"), (1 - u[0] - u[1], "Na2O"), (u[1], "SiO2"))


# ---- targets: kind, the liquid's composition map, the solids, and how to report ----
# (id, kind, composition, solids or None, fixed coordinate or None, report)
EDGE_OX, EDGE_F = edge("Na2O", "SiO2"), edge("NaF", "SiF4")
TARGETS = {
    "L01": ("pure", EDGE_OX, ["Na2O"], [0.0]), "L02": ("pure", EDGE_OX, ["SiO2"], [1.0]),
    "L15": ("pure", EDGE_F, ["NaF"], [0.0]),
    "L03": ("edge_inv", EDGE_OX, ("Na2O", "Na10SiO7"), [1 / 12]),
    "L04": ("melt", EDGE_OX, "Na10SiO7", [1 / 6]),
    "L05": ("edge_inv", EDGE_OX, ("Na10SiO7", "Na4SiO4"), [0.25]),
    "L06": ("melt", EDGE_OX, "Na4SiO4", [1 / 3]),
    "L07": ("edge_inv", EDGE_OX, ("Na4SiO4", "Na6Si2O7"), [(1 / 3 + 0.4) / 2]),
    "L08": ("melt", EDGE_OX, "Na6Si2O7", [0.4]),
    "L09": ("edge_inv", EDGE_OX, ("Na6Si2O7", "Na2SiO3"), [0.45]),
    "L10": ("melt", EDGE_OX, "Na2SiO3", [0.5]),
    "L11": ("edge_inv", EDGE_OX, ("Na2SiO3", "Na2Si2O5"), [(0.5 + 2 / 3) / 2]),
    "L12": ("melt", EDGE_OX, "Na2Si2O5", [2 / 3]),
    "L13": ("melt", EDGE_OX, "Na6Si8O19", [8 / 11]),
    "L14": ("edge_inv", EDGE_OX, ("Na6Si8O19", "SiO2"), [(8 / 11 + 1) / 2]),
    "L17": ("edge_inv", EDGE_F, ("NaF", "Na2SiF6"), [1 / 6]),
    "L18": ("melt", EDGE_F, "Na2SiF6", [1 / 3]),
    "L19": ("saddle", section("Na2SiO3"), ("NaF", "Na2SiO3"), None),
    "L20": ("saddle", section("Na2Si2O5"), ("NaF", "Na2Si2O5"), None),
    "L21": ("ternary", ternary, ("NaF", "Na2SiO3", "Na2Si2O5"), None),
    "L22": ("ternary", ternary, ("NaF", "Na2Si2O5", "SiO2"), None),
    "L23": ("dH_fus", EDGE_OX, "Na2SiO3", [0.5]),
    "L24": ("dH_fus", EDGE_OX, "Na2Si2O5", [2 / 3]),
    "L25": ("dH_fus", EDGE_F, "Na2SiF6", [1 / 3]),
}
for tid, sec, x in [("L30", "Na6Si2O7", 0.70), ("L31", "Na6Si2O7", 0.90), ("L32", "Na2SiO3", 0.30),
                    ("L33", "Na2SiO3", 0.65), ("L34", "Na2SiO3", 0.85), ("L35", "Na2Si1.5O4", 0.30),
                    ("L36", "Na2Si1.5O4", 0.50), ("L37", "Na2Si1.5O4", 0.90), ("L38", "Na2Si2O5", 0.25),
                    ("L39", "Na2Si2O5", 0.36), ("L40", "Na2Si2O5", 0.95), ("L41", "Na2Si2.33O5.66", 0.30),
                    ("L42", "Na2Si2.33O5.66", 0.50), ("L43", "Na2Si2.33O5.66", 0.90), ("L44", "SiO2", 0.20),
                    ("L45", "SiO2", 0.60), ("L46", "SiO2", 0.80)]:
    TARGETS[tid] = ("liquidus", section(sec), None, [x])
NOT_COMPUTED = {t["id"]: t.get("note", "") for t in COND["targets"] if not t["computable_from_printed_data"]}


# ---- the model at one parameter draw ----
class Draw:
    """Every printed number moved within half its last digit by a seeded generator (sample 0:
    as printed). The same path gets the same move wherever it is used."""
    def __init__(self, sample):
        self.rng = np.random.default_rng([SEED, sample]) if sample else None
        self.moves = {}

    def __call__(self, path, value, half):
        if self.rng is None or not half:
            return value
        if path not in self.moves:
            self.moves[path] = self.rng.uniform(-half, half)
        return value + self.moves[path]


class Model:
    def __init__(self, sample=0, weight=0.5, backend="paper", rdg0="printed"):
        self.draw = Draw(sample)
        self.db = B.load(B.build(self.draw)) if backend != "file" else B.load_full()
        self.w, self.backend, self.rdg0 = weight, backend, rdg0
        self.params = paper_params(self.draw)
        self.solid_ix = {}
        for i, name in enumerate(self.db.stoich):
            if backend == "file" and name not in BASE:
                continue                         # the .dat's dummy element entries
            self.solid_ix.setdefault(BASE[name], []).append(i)
        self._n = {}

    def solid_G(self, f, T):
        """per formula unit, the stable polymorph"""
        return min(self.db.stoich_gibbs(i, T) for i in self.solid_ix[f])

    def solid_phase(self, f, T):
        return self.db.stoich[min(self.solid_ix[f], key=lambda i: self.db.stoich_gibbs(i, T))]

    def liquid(self, T, b, starts=40):
        L = Lq.Liquid(T, self.w, self.backend, self.db, self.params, self.rdg0)
        key = tuple(sorted((e, round(v, 6)) for e, v in b.items() if v > 0))
        n, G, mu, _ = L.solve(b, n0=self._n.get(key), starts=starts)
        self._n[key] = n
        return G, mu

    def drive(self, f, T, mu):
        """G of the solid minus the liquid's plane at its formula, per mole of atoms (>0: the
        liquid is stable against it)"""
        return (self.solid_G(f, T) - Lq.plane(mu, F[f])) / atoms(F[f])


def paper_params(draw):
    """paper_energy's parameters with the draw applied, keys shared with build_case."""
    Z = P._DEFAULT.Z.copy()
    for ion, txt in (("Si", "7.9204"), ("F", "12.4375")):
        k = P._IONS.index(ion)
        Z[8, k] = draw(("Z", "NaSi/FO", ion), Z[8, k], B.digits(txt))
    P.reciprocal_neutral(Z)
    exc = []
    for k, (an, p, q, a, at, b, bt) in enumerate(B.EXCESS):
        exc.append((an, p, q, draw(("L", k, "a"), a, B.digits(at) if at else 0.0),
                    draw(("L", k, "b"), b, B.digits(bt) if bt else 0.0)))
    side = {}
    for key, txt in (("eq21_a", "209.2"), ("eq21_b", "0.9623"), ("eq21_naf", "-3347.2"),
                     ("eq21_naf3_T", "1.4644"), ("eq21_sio", "-5020.8"), ("eq22_a", "-6276"),
                     ("eq22_b", "-7.3220")):
        side[key] = draw(("side", key), P.SIDE_COEF[key], B.digits(txt))
    liquids = {}
    for short, name in P._LIQUID_NAME.items():
        d = COND["parameters"]["pure_phases"]["data"][name]
        H = draw((name, "dH298"), d["dH298_J"], 0.05)
        S = draw((name, "S298"), d["S298_J_K"], 0.00005)
        segs = []
        for k, seg in enumerate(d["cp"]):
            terms = [(draw((name, "cp", k, p), c, B.digits(txt)), p)
                     for p, (c, txt) in B.parse_cp(seg["Cp_J_per_mol_K"]).items()]
            segs.append((seg["T_range_K"][0], seg["T_range_K"][1], terms))
        hi = segs[-1][1]
        segs.append((hi, math.inf, [(sum(c * hi ** p for c, p in segs[-1][2]), 0.0)]))
        liquids[short] = (H, S, segs)
    return P.params(Z=Z, side=side, exc=exc, liquids=liquids)


# ---- solvers ----
GAP_K = 0.01      # the paper prints invariant temperatures to 0.1 K


def solve_invariant(m, comp, solids, T0, u0):
    """T and free coordinates u with every solid on the liquid's plane. T is eliminated: each
    solid's saturation temperature T_s(u) comes from a bracketed root, and u is found where they
    are all equal (a bracketed root in one coordinate, Powell's hybrid method in two)."""
    cache = {}

    def Ts(f, u):
        key = (f,) + tuple(np.round(u, 12))
        if key not in cache:
            cache[key] = saturation_T_near(m, comp, u, f, T0)
        return cache[key]

    def gaps(u):
        t = [Ts(f, u) for f in solids]
        return [ti - t[0] for ti in t[1:]]
    if len(u0) == 1:
        g = lambda x: gaps([x])[0]
        a = b = u0[0]
        ga = gb = g(a)
        step = 0.005
        while ga * gb > 0:
            a, b = max(u0[0] - step, 1e-4), min(u0[0] + step, 1 - 1e-4)
            ga, gb = g(a), g(b)
            step *= 2
            if step > 1:
                raise RuntimeError(f"no crossing of {solids} near u={u0[0]}")
        x = brentq(g, a, b, xtol=1e-10)
        return Ts(solids[0], [x]), np.array([x])
    r = root(lambda u: gaps(u), np.array(u0, float), method="hybr", options={"xtol": 1e-10})
    # The saturation temperatures carry about 0.002 K of noise from the liquid solve, so the
    # solver's own verdict is not used: the best point is accepted when the solids agree to GAP_K.
    u = min((r.x, np.array(u0, float)), key=lambda v: max(map(abs, gaps(v))))
    if max(map(abs, gaps(u))) > GAP_K:
        raise RuntimeError(f"invariant {solids} did not converge: spread {max(map(abs, gaps(u))):.3g} K")
    return Ts(solids[0], u), u


def saturation_T_near(m, comp, u, f, T0, width=40.0):
    b = comp(u)
    if min(b.values()) < 1e-9:
        raise RuntimeError("composition outside the square")
    d = lambda T: m.drive(f, T, m.liquid(T, b)[1])
    lo, hi = T0 - width, T0 + width
    while d(lo) > 0:
        lo -= width
        if lo < 500:
            raise RuntimeError(f"{f} does not saturate above 500 K")
    while d(hi) < 0:
        hi += width
        if hi > 3000:
            raise RuntimeError(f"{f} saturates above 3000 K")
    return brentq(d, lo, hi, xtol=1e-7)


def saturation_T(m, comp, u, f, lo, hi):
    return brentq(lambda T: m.drive(f, T, m.liquid(T, comp(u))[1]), lo, hi, xtol=1e-7)


def liquidus(m, comp, u, T_hint=None, primary=None):
    """Highest T at which some solid saturates the liquid of composition comp(u)."""
    if primary is not None and T_hint is not None:
        T = saturation_T(m, comp, u, primary, T_hint - 25, T_hint + 25)
        _, mu = m.liquid(T + 1e-3, comp(u))
        others = [f for f in SOLIDS if f != primary and m.drive(f, T + 1e-3, mu) < 0
                  and set(F[f]) <= set(comp(u))]
        if not others:
            return T, primary
    # Cooling from 2400 K, the liquidus is the first saturation met after a temperature where
    # the liquid is stable against every solid. Above their printed ranges the solids' Cp is held
    # constant (Table 1, footnote a), which can make a solid more stable than the liquid again
    # far above any melting point; those saturations are passed over and reported.
    b = comp(u)
    cand = [f for f in SOLIDS if set(F[f]) <= {e for e, v in b.items() if v > 0}]
    prev, window, high = None, False, []
    for T in np.arange(2400.0, 600.0, -20.0):
        _, mu = m.liquid(T, b)
        neg = [f for f in cand if m.drive(f, T, mu) < 0]
        if not neg:
            window, prev = True, T
            continue
        if not window:
            high.append((T, neg))
            continue
        best = None
        for f in neg:
            Tf = saturation_T(m, comp, u, f, T, prev)
            if best is None or Tf > best[0]:
                best = (Tf, f)
        if high:
            LIQUIDUS_NOTES.setdefault(tuple(np.round(u, 6)), high[:1])
        return best
    raise RuntimeError("no solid saturates between 600 K and a temperature where the liquid is stable")


LIQUIDUS_NOTES = {}


def enthalpy_of_fusion(m, comp, u, f, T):
    """H(liquid of the compound's composition) - H(solid), per formula unit, kJ."""
    b = comp(u)
    scale = 1.0 / sum(F[f].values()) * atoms(b)    # formula units in b
    h = 0.01

    def H_liq(t):
        g = lambda tt: m.liquid(tt, b)[0]
        return g(t) - t * (g(t + h) - g(t - h)) / (2 * h)

    def H_sol(t):
        g = lambda tt: m.solid_G(f, tt)
        return g(t) - t * (g(t + h) - g(t - h)) / (2 * h)
    return (H_liq(T) / scale - H_sol(T)) / 1000.0


# ---- the structure of each edge invariant, read once from gem ----
EDGE_KINDS = ("pure", "melt", "dH_fus", "edge_inv")


def gem_scan(m, comp, u, phase_test, lo=700.0, hi=2300.0, step=10.0):
    from mqmqa import gem
    b = {e.upper(): v for e, v in comp(u).items() if v > 0}

    def phases(T):
        return [s.phase for s in gem.equilibrium(m.db, T, b).sets if s.amount > 1e-9]
    T = lo
    while T < hi and not phase_test(phases(T)):
        T += step
    a, c = T - step, T
    while c - a > 1e-3:
        mid = 0.5 * (a + c)
        a, c = (a, mid) if phase_test(phases(mid)) else (mid, c)
    return c, phases(c + 0.05), gem.equilibrium(m.db, c + 0.05, b)


def edge_structure(m):
    """On the edges the engine's energy is the paper's (check_energy.py, item 2), so gem on the
    printed file says which solids meet the liquid at each edge invariant and whether a
    compound melts congruently. Weight-independent: no F-O quadruplet exists on an edge."""
    out = {}
    for tid, (kind, comp, solids, u) in TARGETS.items():
        if kind not in EDGE_KINDS:
            continue
        T, above, r = gem_scan(m, comp, u, lambda ph: "LIQUID" in ph)
        liq = next(s for s in r.sets if s.phase == "LIQUID")
        xu = _edge_coordinate(comp, liq.x)
        if kind == "edge_inv":
            out[tid] = dict(T0=T, u0=[xu], solids=list(solids), gem_above=above)
        elif kind == "pure":
            out[tid] = dict(T0=T, solids=list(solids), gem_above=above)
        elif above == ["LIQUID"] or abs(xu - u[0]) < 1e-4:
            out[tid] = dict(T0=T, solids=[solids], congruent=True, gem_above=above)
        else:
            o = next(BASE[p] for p in above if p != "LIQUID")
            out[tid] = dict(T0=T, u0=[xu], solids=[solids, o], congruent=False, gem_above=above)
    return out


def _edge_coordinate(comp, x):
    if comp is EDGE_OX:    # x Na2O-SiO2: Si / (Si + Na/2)
        return x.get("SI", 0.0) / (x.get("SI", 0.0) + x.get("NA", 0.0) / 2)
    return x.get("SI", 0.0) / (x.get("SI", 0.0) + x.get("NA", 0.0))


# ---- starting points in the interior, found at each weight by its own model ----
def saddle_start(m, tid):
    kind, comp, solids, _ = TARGETS[tid]
    scan = [(x,) + liquidus(m, comp, [x]) for x in np.linspace(0.05, 0.95, 19)]
    for (x1, T1, f1), (x2, T2, f2) in zip(scan, scan[1:]):
        if {f1, f2} == set(solids):
            return dict(T0=min(T1, T2), u0=[x1 if T1 < T2 else x2], solids=list(solids))
    raise RuntimeError(f"the liquidus along the section never passes from {solids[0]} to {solids[1]}; "
                       f"primary phases {[f for _, _, f in scan]}")


def to_ternary(b):
    """(x_NaF, x_SiO2) of a liquid on the NaF-Na2O-SiO2 triangle"""
    naf, sio2, na2o = b.get("F", 0.0), b.get("Si", 0.0), (b.get("Na", 0.0) - b.get("F", 0.0)) / 2
    tot = naf + sio2 + na2o
    return [naf / tot, sio2 / tot]


def ternary_start(m, tid):
    """The point where the three saturation temperatures meet: Nelder-Mead on their spread from
    a point beside the section eutectic(s) on the univariant line it lies on."""
    from scipy.optimize import minimize
    solids = TARGETS[tid][2]
    s19 = solve_invariant(m, TARGETS["L19"][1], ["NaF", "Na2SiO3"], **_s(saddle_start(m, "L19")))
    s20 = solve_invariant(m, TARGETS["L20"][1], ["NaF", "Na2Si2O5"], **_s(saddle_start(m, "L20")))
    p19 = to_ternary(TARGETS["L19"][1](s19[1]))
    p20 = to_ternary(TARGETS["L20"][1](s20[1]))
    if tid == "L21":
        u0 = [(a + b) / 2 for a, b in zip(p19, p20)]
        T0 = min(s19[0], s20[0])
    else:
        u0 = [p20[0] - 0.03, p20[1] + 0.05]
        T0 = s20[0]

    def spread(u):
        try:
            t = [saturation_T_near(m, ternary, u, f, T0) for f in solids]
        except RuntimeError:
            return 1e4
        return max(t) - min(t)
    r = minimize(spread, u0, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-3, "maxfev": 120})
    T0 = saturation_T_near(m, ternary, r.x, solids[0], T0)
    return dict(T0=T0, u0=list(r.x), solids=list(solids), spread_K=r.fun)


def _s(start):
    return dict(T0=start["T0"], u0=start["u0"])


def find_start(m, tid):
    kind = TARGETS[tid][0]
    if kind == "liquidus":
        T, f = liquidus(m, TARGETS[tid][1], TARGETS[tid][3])
        return dict(T0=T, primary=f)
    if kind == "saddle":
        return saddle_start(m, tid)
    return ternary_start(m, tid)


# ---- one target ----
def compute(m, tid, start):
    kind, comp, solids, u = TARGETS[tid]
    if kind == "pure":
        f = start["solids"][0]
        T = brentq(lambda T: m.solid_G(f, T) - (m.liquid(T, comp(u))[0] / (atoms(comp(u)) / atoms(F[f]))),
                   start["T0"] - 30, start["T0"] + 30, xtol=1e-7)
        return {"T_K": T, "phase": m.solid_phase(f, T - 0.01)}
    if kind in ("melt", "dH_fus"):
        if start["congruent"]:
            T = saturation_T(m, comp, u, start["solids"][0], start["T0"] - 30, start["T0"] + 30)
            rec = {"T_K": T, "congruent": True}
        else:
            T, uu = solve_invariant(m, comp, start["solids"], start["T0"], start["u0"])
            rec = {"T_K": T, "congruent": False, "with": start["solids"][1], "x_liquid": uu[0],
                   "u": list(uu)}
        if kind == "dH_fus":
            rec = {"dH_kJ": enthalpy_of_fusion(m, comp, u, solids, T), "T_K": T,
                   "phase": m.solid_phase(solids, T - 0.01)}
        return rec
    if kind in ("edge_inv", "saddle", "ternary"):
        T, uu = solve_invariant(m, comp, start["solids"], start["T0"], start["u0"])
        rec = {"T_K": T, "u": list(uu), "solids": [m.solid_phase(f, T) for f in start["solids"]]}
        if kind == "ternary":
            rec.update(x_NaF=uu[0], x_Na2O=1 - uu[0] - uu[1], x_SiO2=uu[1])
        else:
            rec["x"] = uu[0]
        rec["more_stable"] = more_stable(m, comp(uu), T, start["solids"])
        return rec
    if kind == "liquidus":
        T, f = liquidus(m, comp, u, start["T0"], start["primary"])
        return {"T_K": T, "primary": m.solid_phase(f, T - 0.01), "primary_formula": f}
    raise ValueError(kind)


def more_stable(m, b, T, solids):
    """Solids not named that would precipitate from this liquid at T (a metastable invariant)."""
    _, mu = m.liquid(T, b)
    present = {e for e, v in b.items() if v > 0}
    return [f for f in SOLIDS if f not in solids and set(F[f]) <= present and m.drive(f, T, mu) < -1e-6]


def liquid_stable(m, T, b, k=12):
    """The liquid at b against every other composition of the square: the lowest G - mu.b' over
    a k x k grid of charge-equivalent fractions, J per charge equivalent (< 0: it would split)."""
    _, mu = m.liquid(T, b)
    worst, skipped = np.inf, 0
    for ys in np.linspace(0.02, 0.98, k):
        for yo in np.linspace(0.02, 0.98, k):
            bb = {"Na": 1 - ys, "Si": ys / 4, "F": 1 - yo, "O": yo / 2}
            try:
                G, _ = m.liquid(T, bb, starts=2)
            except RuntimeError:        # a grid point far from the target that will not converge
                skipped += 1
                continue
            worst = min(worst, G - Lq.plane(mu, bb))
    return {"lowest_J": worst, "grid_points": k * k, "not_converged": skipped}


def job(args):
    tid, start, sample, weight, backend, check = args
    t0 = time.time()
    try:
        m = Model(sample, weight, "paper", "half") if backend == "paper_half" else Model(sample, weight, backend)
        if start is None:
            start = find_start(m, tid)
        rec = compute(m, tid, start)
        rec["start"] = start
        if check and TARGETS[tid][0] in ("saddle", "ternary", "liquidus"):
            comp, u = TARGETS[tid][1], rec.get("u", TARGETS[tid][3])
            rec["liquid_split_test"] = liquid_stable(m, rec["T_K"], comp(u))
            L = Lq.Liquid(rec["T_K"], m.w, m.backend, m.db, m.params, m.rdg0)
            found = L.minima(comp(u))
            m_G = m.liquid(rec["T_K"], comp(u))[0]
            rec["minima_check"] = {"converged": len(found), "lowest_minus_used_J": min(found) - m_G,
                                   "spread_J": max(found) - min(found)} if found else {"converged": 0}
    except Exception as e:      # reported, never dropped
        rec = {"error": f"{type(e).__name__}: {e}"}
    rec["seconds"] = round(time.time() - t0, 1)
    return tid, sample, weight, backend, rec


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout.strip()


def start_from(rec, tid):
    """A sampled run starts where the printed run of the same weight ended."""
    st = dict(rec["start"])
    st["T0"] = rec["T_K"]
    if "u" in rec:
        st["u0"] = rec["u"]
    if TARGETS[tid][0] == "liquidus":
        st["primary"] = rec["primary_formula"]
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    only = [t for t in args.only.split(",") if t] or list(TARGETS)
    t0 = time.time()
    m = Model(0, 0.5)
    edges = edge_structure(m)
    print(f"edge structure from gem ({time.time() - t0:.0f} s):", flush=True)
    for tid, st in edges.items():
        print("  ", tid, {k: v for k, v in st.items() if k != "u0"}, flush=True)
    res = {}
    first = []
    for tid in only:
        for w in (0.5, 1.0):
            first.append((tid, edges.get(tid), 0, w, "paper", True))
            first.append((tid, edges.get(tid), 0, w, "engine", False))
            if TARGETS[tid][0] not in EDGE_KINDS:
                first.append((tid, edges.get(tid), 0, w, "paper_half", False))
    with ProcessPoolExecutor(args.workers) as ex:
        for tid, k, w, be, rec in ex.map(job, first, chunksize=1):
            res.setdefault(tid, {}).setdefault(be, {}).setdefault(str(w), {})[k] = rec
            print(f"{time.time() - t0:7.0f} s", tid, be, w,
                  {a: b for a, b in rec.items() if a != "start"}, flush=True)
        second = []
        for tid in only:
            for w in (0.5, 1.0):
                rec = res[tid]["paper"][str(w)][0]
                if "error" in rec:
                    continue
                for k in range(1, args.samples + 1):
                    second.append((tid, start_from(rec, tid), k, w, "paper", False))
        for tid, k, w, be, rec in ex.map(job, second, chunksize=1):
            rec.pop("start", None)
            res[tid][be][str(w)][k] = rec
            if "error" in rec:
                print(f"{time.time() - t0:7.0f} s", tid, w, k, rec, flush=True)
    out = {"engine_commit": git("rev-parse", "--short", "HEAD"),
           "files_dirty": bool(git("status", "--porcelain", "--", "src", "python", "validation/chi_weight")),
           "samples": args.samples, "seed": SEED, "edge_structure": edges, "results": res,
           "not_computed": NOT_COMPUTED}
    path = HERE / "predictions.json"
    if path.exists() and args.only:
        old = json.loads(path.read_text())
        old["results"].update(res)
        out = old
    path.write_text(json.dumps(out, indent=1, default=float))
    print(f"wrote {path.relative_to(REPO)} after {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
