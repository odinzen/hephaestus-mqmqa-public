"""Does the five-oxide liquid split into two liquids?

The liquid's Gibbs energy per mole of cations is evaluated on a lattice of cation fractions over the
CaO-FeO-MgO-AlO1.5-SiO2 simplex (solids held out). Where the liquid is one phase its energy is
convex and every lattice point lies on the lower convex hull; a point inside a two-liquid region
lies above it. The height above the hull, J per mole of cations, measures the split and moves
smoothly with the parameters, so the fit can carry it as a residual.

The fixed-composition solve now and then stops in a state a few J above the true one at a single
composition (about 8 J at CaO 0.034, FeO 0.4997, SiO2 0.4662, 1873 K), which would read as a point
above the hull. Those states only raise G, so each point keeps the lowest of three solves 1e-7
apart in composition.

Run:  python split.py FILE.dat [--T=1773,1873] [--n=10] [--face=CA,FE,SI] [--workers=N]
"""
import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "python"))

CATIONS = ("CA", "FE", "MG", "AL", "SI")
OXYGEN = (1.0, 1.0, 1.0, 1.5, 2.0)        # per cation, as in each oxide's liquid end member


def lattice(n):
    """Cation fractions with denominator n, the five components in CATIONS order."""
    return np.array([list(c) + [n - sum(c)] for c in itertools.product(range(n + 1), repeat=4)
                     if sum(c) <= n], float) / n


_db = {}
_inp = {}


def _energy(task):
    """(G per mole of cations, composition error) of the one-phase liquid at x."""
    path, T, x = task
    import mqmqa
    from mqmqa.equilibrium import build_inputs
    from mqmqa._abi import c_equilibrate
    if path not in _db:
        if len(_db) >= 4:
            _db.clear()
            _inp.clear()
        _db[path] = mqmqa.Database.read(path.split("#")[0])
    tgt = {c: v for c, v in zip(CATIONS, x) if v > 0}
    # On a face the solve is set up with the oxides present only, as the equilibrium solver does;
    # with the absent cations' quadruplets left in, it stalls short of the composition there.
    key = (path, T, tuple(tgt))
    if key not in _inp:
        db = _db[path]
        # the oxide liquid (SLAG-LIQUID, CAO-FEO-MGO-SIO2-LIQUID), not FE_LIQUID
        liq = next(i for i, n in enumerate(db.phase_names) if n.endswith("-LIQUID"))
        _inp[key] = build_inputs(db, liq, T, components=list(tgt) + ["O"])
    best, err = None, 0.0
    first = next(iter(tgt))
    for j in (0.0, 1e-7, -1e-7):
        t = dict(tgt)
        t[first] += j
        t["O"] = sum(v * OXYGEN[CATIONS.index(c)] for c, v in t.items())
        r = c_equilibrate(_inp[key], t)
        g = r["GM"] * (1.0 + t["O"]) / (1.0 + j)      # per mole of atoms -> per mole of cations
        if best is None or g < best:
            best, err = g, r["comp_error"]
    return best, err


def heights(x, g):
    """Height of each point above the lower convex hull of (x, g); x on the simplex."""
    pts = np.column_stack([x[:, :-1], g])
    hull = ConvexHull(pts, qhull_options="Qt Qx")
    eq = hull.equations[hull.equations[:, -2] < -1e-12]    # facets facing down in g
    # each lower facet's plane, solved for g: g = -(a.x + d) / c
    a, c, d = eq[:, :-2], eq[:, -2], eq[:, -1]
    plane = -(x[:, :-1] @ a.T + d) / c
    return np.maximum(g - plane.max(axis=1), 0.0)


def measure(paths, temps, n, pool, face=None):
    """{(path, T): heights over lattice(n)} for every file and temperature, in one pool pass; `face`
    keeps the lattice points with only those cations."""
    x = lattice(n)
    if face:
        x = x[(x[:, [CATIONS.index(c) for c in CATIONS if c not in face]] == 0).all(axis=1)]
    keys = [(p, T) for p in paths for T in temps]
    flat = np.array(pool.map(_energy, [(p, T, xi) for p, T in keys for xi in x], chunksize=8))
    worst = flat[:, 1].max()
    if worst > 1e-7:
        raise RuntimeError(f"liquid solve missed its composition by {worst:.0e}")
    m = len(x)
    # on a face the hull is taken in the face's own coordinates, where the points span it
    xh = x[:, [CATIONS.index(c) for c in CATIONS if c in face]] if face else x
    return x, {k: heights(xh, flat[i * m:(i + 1) * m, 0]) for i, k in enumerate(keys)}


if __name__ == "__main__":
    temps = next((tuple(float(t) for t in a[4:].split(",")) for a in sys.argv if a.startswith("--T=")),
                 (1773.0, 1873.0))
    n = next((int(a[4:]) for a in sys.argv if a.startswith("--n=")), 10)
    w = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--workers=")), 16)
    face = next((a[7:].split(",") for a in sys.argv if a.startswith("--face=")), None)
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not files:
        sys.exit(__doc__)
    with Pool(w) as pool:
        x, h = measure(files, temps, n, pool, face)
    basic = x[:, CATIONS.index("SI")] <= 0.5       # outside the measured silica-rich gaps
    for (p, T), hh in h.items():
        hb = np.where(basic, hh, 0.0)
        print(f"{Path(p).name} {T:.0f} K: {int((hh > 1.0).sum())} of {len(x)} points above the hull "
              f"by more than 1 J; {int((hb > 1.0).sum())} of {int(basic.sum())} with SiO2 at or below half, "
              f"largest there {hb.max():.1f} J")
        for i in np.argsort(hb)[::-1][:8]:
            if hb[i] > 1.0:
                print("   ", {c: round(float(v), 2) for c, v in zip(CATIONS, x[i])}, f"{hb[i]:.1f} J")
