"""Where does the five-oxide file give two stable liquids?

split.py finds the lattice points where the liquid alone lies above its own lower hull. Most of
those sit under a solid, so this script solves each of them with every phase of the file and keeps
the points whose equilibrium holds two oxide liquids. Each such point is filed under the oxides it
contains (a face, a four-oxide system or the interior), with the cation the two liquids differ in
most, so a split can be traced to the face that carries it.

Run:  python split_full.py [FILE.dat] [--T=1673] [--n=20] [--workers=N] [--json=OUT] [--at=JSON]

--at=JSON solves only the points that held two liquids in an earlier run, to see which of them a
changed file still splits.
"""
import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
sys.path.insert(0, str(HERE))

import split  # noqa: E402

DAT = HERE / "CaO-FeO-MgO-Al2O3-SiO2.dat"
OXIDE = {"CA": "CaO", "FE": "FeO", "MG": "MgO", "AL": "Al2O3", "SI": "SiO2"}
MIN_SET = 1e-6      # a liquid set smaller than this (mole of atoms per mole) is not counted

_db = None


def _init(path):
    global _db
    import mqmqa
    _db = mqmqa.Database.read(path)


def _solve(task):
    """(index, liquids [(amount, cation fractions)], solids, error) at one lattice point."""
    i, T, x = task
    from mqmqa import gem
    el = {c: v for c, v in zip(split.CATIONS, x) if v > 0}
    el["O"] = sum(v * o for v, o in zip(x, split.OXYGEN))
    try:
        r = gem.equilibrium(_db, T, el)
    except RuntimeError as e:
        return i, None, None, str(e)
    liqs, sol = [], []
    for s in r.sets:
        if s.amount < MIN_SET:
            continue
        if s.phase.endswith("-LIQUID") and s.phase != "FE_LIQUID":
            cat = {c: s.x.get(c, 0.0) for c in split.CATIONS}
            tot = sum(cat.values())
            liqs.append((s.amount, {c: v / tot for c, v in cat.items()}))
        else:
            sol.append(s.phase)
    return i, liqs, sorted(set(sol)), None


def system_of(x):
    return "-".join(OXIDE[c] for c, v in zip(split.CATIONS, x) if v > 1e-9)


def main():
    a = sys.argv[1:]
    T = next((float(s[4:]) for s in a if s.startswith("--T=")), 1673.0)
    n = next((int(s[4:]) for s in a if s.startswith("--n=")), 20)
    w = next((int(s.split("=")[1]) for s in a if s.startswith("--workers=")), 16)
    out = next((s[7:] for s in a if s.startswith("--json=")), None)
    path = next((s for s in a if not s.startswith("--")), str(DAT))
    at = next((s[5:] for s in a if s.startswith("--at=")), None)

    with Pool(w) as pool:
        x, h = split.measure([path], (T,), n, pool)
    hh = h[(path, T)]
    basic = x[:, split.CATIONS.index("SI")] <= 0.5
    above = np.flatnonzero(basic & (hh > 1.0))
    if at:
        keys = {tuple(round(p["x"][c], 4) for c in split.CATIONS)
                for p in json.loads(Path(at).read_text())["points"] if len(p.get("liquids", [])) >= 2}
        index = {tuple(round(float(v), 4) for v in xi): i for i, xi in enumerate(x)}
        assert keys <= index.keys(), "earlier run used another lattice"
        recheck = np.array(sorted(index[k] for k in keys))
    print(f"{Path(path).name} {T:.0f} K, 1/{n} lattice: {len(x)} points, {int(basic.sum())} with SiO2 at "
          f"or below half; {len(above)} of those above the liquid's hull by more than 1 J "
          f"(largest {hh[above].max() if len(above) else 0:.1f} J)", flush=True)

    if at:
        print(f"rechecking the {len(recheck)} split points of {Path(at).name}, "
              f"{int((hh[recheck] > 1.0).sum())} of them still above the hull", flush=True)
        above = recheck
    with Pool(w, initializer=_init, initargs=(path,)) as pool:
        res = pool.map(_solve, [(int(i), T, x[i]) for i in above], chunksize=1)

    two, failed, rows = [], [], []
    for i, liqs, sol, err in res:
        row = {"x": {c: round(float(v), 4) for c, v in zip(split.CATIONS, x[i])},
               "height_J": round(float(hh[i]), 1), "system": system_of(x[i])}
        if err is not None:
            failed.append(i)
            row["error"] = err
        else:
            row["liquids"] = [{"amount": am, "x": {c: round(v, 4) for c, v in cx.items()}} for am, cx in liqs]
            row["solids"] = sol
            if len(liqs) >= 2:
                two.append(i)
                d = {c: abs(liqs[0][1][c] - liqs[1][1][c]) for c in split.CATIONS}
                row["differs_most"] = max(d, key=d.get)
        rows.append(row)

    print(f"two liquids with every solid: {len(two)} of {len(above)}; no solution: {len(failed)}")
    by_sys = Counter(system_of(x[i]) for i in two)
    by_cat = Counter(r["differs_most"] for r in rows if "differs_most" in r)
    print("two-liquid points by the oxides they hold:")
    for s, k in sorted(by_sys.items(), key=lambda t: (-t[1], t[0])):
        print(f"    {k:4d}  {s}")
    print("cation the two liquids differ in most:", dict(by_cat.most_common()))
    worst = sorted((r for r in rows if "differs_most" in r), key=lambda r: -r["height_J"])[:10]
    for r in worst:
        print("   ", r["x"], f"{r['height_J']} J", r["solids"])
    for i in failed:
        print("    no solution at", {c: round(float(v), 2) for c, v in zip(split.CATIONS, x[i])})
    if out:
        Path(out).write_text(json.dumps({"file": Path(path).name, "T": T, "n": n, "points": rows}, indent=1))


if __name__ == "__main__":
    main()
