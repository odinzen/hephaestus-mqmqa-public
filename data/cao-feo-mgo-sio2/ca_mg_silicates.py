"""Akermanite, merwinite and monticellite on Robie & Hemingway (1995, USGS Bull. 2131).

The basic calcium-magnesium silicates of CaO-MgO-SiO2, fitted the way data/cao-sio2/silicates.py
fits the calcium silicates (same Cp form, same weights), so the four- and five-oxide files carry
one definition.

- Akermanite Ca2MgSi2O7 and merwinite Ca3MgSi2O8: the high-temperature tables in
  rh1995_ca_mg_silicates.csv (extract_rh1995.py), to 1700 and 1600 K.
- Monticellite CaMgSiO4 has no table, only the 298 K values (p. 32: dfH -2251.0 +- 3.0 kJ,
  S 108.1 J/K) and a heat-capacity equation for 298-1000 K (p. 59, their reference 385, Sharp et
  al.). Rows are made from that equation every 50 K and fitted the same way.

Above the data each function extrapolates. Run it to print the residuals against the rows.
"""
import importlib.util
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("cms_ca_silicates", HERE.parent / "cao-sio2" / "silicates.py")
_sil = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_sil)

T0 = _sil.T0
TABLES = _sil.read_table(HERE / "rh1995_ca_mg_silicates.csv")

# Bull. 2131 p. 59: Cp = A + B T + C T^-2 + D T^-0.5 + E T^2, 298-1000 K
MONTICELLITE_CP = (2.314e2, -8.531e-4, -1.247e6, -1.623e3, -1.333e-6)
MONTICELLITE_DHF, MONTICELLITE_S298 = -2251.0e3, 108.1


def _cp_rows(cp, dhf, s298, t_max, step=50.0):
    """(T, G, S) rows from a heat-capacity equation, integrated by Simpson's rule."""
    A, B, C, D, E = cp
    f = lambda T: A + B * T + C / T**2 + D / math.sqrt(T) + E * T**2
    rows, H, S, T = [(T0, dhf - T0 * s298, s298)], dhf, s298, T0
    while T < t_max - 1e-9:
        T1 = min(t_max, (math.floor(T / step) + 1) * step)
        m = 0.5 * (T + T1)
        H += (T1 - T) / 6 * (f(T) + 4 * f(m) + f(T1))
        S += (T1 - T) / 6 * (f(T) / T + 4 * f(m) / m + f(T1) / T1)
        T = T1
        rows.append((T, H - T * S, S))
    return rows


ROWS = {"Ca2MgSi2O7": TABLES["Ca2MgSi2O7"],
        "Ca3MgSi2O8": TABLES["Ca3MgSi2O8"],
        "CaMgSiO4": _cp_rows(MONTICELLITE_CP, MONTICELLITE_DHF, MONTICELLITE_S298, 1000.0)}

# formula -> [(T_upper, coefficient dict)], the layout of silicates.INTERVALS
INTERVALS = {f: [(6000.0, _sil.fit(r))] for f, r in ROWS.items()}
# formula -> (phase name, Ca, Mg, Si)
PHASES = {"Ca2MgSi2O7": ("AKERMANITE", 2, 1, 2),
          "Ca3MgSi2O8": ("MERWINITE", 3, 1, 2),
          "CaMgSiO4": ("MONTICELLITE", 1, 1, 1)}


def gibbs(formula, T):
    return _sil.gibbs_cf(INTERVALS[formula][0][1], T)


if __name__ == "__main__":
    for f, rows in ROWS.items():
        res = [gibbs(f, T) - G for T, G, _ in rows]
        hi = [r for (T, _, _), r in zip(rows, res) if T >= 1000.0]
        print(f"{PHASES[f][0]:13s} {len(rows)} rows to {rows[-1][0]:.0f} K: worst {max(map(abs, res)):.1f} J,"
              f" from 1000 K {max(map(abs, hi)):.1f} J" if hi else
              f"{PHASES[f][0]:13s} {len(rows)} rows to {rows[-1][0]:.0f} K: worst {max(map(abs, res)):.1f} J")
