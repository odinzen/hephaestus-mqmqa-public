"""Gehlenite-akermanite melilite: mixing enthalpy fitted to Charlu, Newton & Kleppa (1981).

MELILITE_RULE.md fixes the model before the fit: ideal one-site mixing of Ca2Al2SiO7 and
Ca2MgSi2O7, and two Redlich-Kister enthalpy terms with no excess entropy. The solution enthalpies
of Table 2 (charlu_1981_melilite.csv) are fitted directly, the two end members' solution enthalpies
free beside L0 and L1, each average weighted by its printed standard deviation. The model is linear
in all four, so the fit is one weighted least-squares solve.

Run:  python melilite.py
"""
import csv
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KCAL = 4184.0


def table():
    rows = csv.DictReader(l for l in open(HERE / "charlu_1981_melilite.csv", encoding="ascii")
                          if not l.startswith("#"))
    return [(float(r["x_gehlenite"]), r["synthesis"], float(r["avg_kcal"]), float(r["sd_kcal"])) for r in rows]


def design(x):
    """Columns for H_soln(x) = x_ak A + x_ge B - x_ge x_ak [L0 + L1 (x_ge - x_ak)], x = x_ge.
    Species order is alphabetical (CA2AL2SIO7 first), as the file writes the RK terms."""
    xa = 1.0 - x
    return np.column_stack([xa, x, -x * xa, -x * xa * (x - xa)])


def fit():
    rows = table()
    x = np.array([r[0] for r in rows])
    h = np.array([r[2] for r in rows])
    s = np.array([r[3] for r in rows])
    A = design(x) / s[:, None]
    p, *_ = np.linalg.lstsq(A, h / s, rcond=None)
    z = (design(x) @ p - h) / s
    cov = np.linalg.inv(A.T @ A)
    return p, z, cov, rows


P, Z, COV, _ = fit()
L = [[P[2] * KCAL, 0.0], [P[3] * KCAL, 0.0]]        # J per mole of formula unit, [a, b] per RK order


if __name__ == "__main__":
    p, z, cov, rows = fit()
    se = np.sqrt(np.diag(cov))
    for name, v, e in zip(("H_soln akermanite", "H_soln gehlenite", "L0", "L1"), p, se):
        print(f"  {name:18s} {v:7.3f} +- {e:.3f} kcal  ({v * KCAL / 1e3:7.2f} kJ)")
    for (x, k, h, s), zi in zip(rows, z):
        print(f"  x_ge {x:.1f} {k}  measured {h:6.2f}  model {h + zi * s:6.2f}  ({zi:+.2f} sd)")
    rms = float(np.sqrt(np.mean(z ** 2)))
    print(f"  weighted RMS {rms:.2f} over {len(z)} averages (pass mark 1: <= 1)")
    for x in (0.25, 0.5, 0.75):
        print(f"  excess enthalpy at x_ge {x}: {x * (1 - x) * (L[0][0] + L[1][0] * (2 * x - 1)) / 1e3:.2f} kJ")
