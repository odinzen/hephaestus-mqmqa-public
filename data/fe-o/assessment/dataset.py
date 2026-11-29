"""Measured Fe-O data for the assessment, read from the transcribed tables in ../data.

Each loader returns records (dicts) with T in kelvin and the furnace atmosphere as given, so
the oxygen potential is computed here from the gas composition with data/gas (never from the
papers' 1945 gas constants). `role` is "fit" or "held_out"; held-out data are predicted, never
fitted. Sources, pages and weights: ../PROVENANCE.md.
"""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
K = 273.15


def _rows(name):
    with open(DATA / name, encoding="utf-8") as fh:
        lines = [ln for ln in fh if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def o_fe_of_r(r):
    """O/Fe of an iron oxide from r = (Fe2+ + Fe3+)/Fe2+, the Darken & Gurry unit."""
    return 1.0 + 0.5 * (1.0 - 1.0 / r)


# Darken & Gurry 1946 Table I series -> atmosphere (kind, value) for phase_diagram.mu_o_of_atmosphere
DG46_ATM = {
    "A": ("CO2/CO", 0.376), "B": ("CO2/CO", 1.00), "C": ("CO2/H2 initial", 2.23),
    "D": ("H2O/H2", 7.10), "E": ("CO2:CO:H2O initial", (1.0, 1.0, 14.1)),
    "F": ("CO2/H2 initial", 7.13), "G": ("CO2/H2 initial", 28.3), "H": ("H2O", None),
    "I": ("CO2", None), "J": ("pO2", 0.0391), "K": ("pO2", 0.21), "L": ("pO2", 1.0),
}
# Table II (magnetite) series
DG46_MT_ATM = {"A": ("CO2/H2 initial", 28.3), "B": ("H2O", None), "C": ("CO2", None),
               "D": ("pO2", 0.0391), "E": ("pO2", 0.21), "F": ("pO2", 1.0)}


def liquid_compositions():
    """D&G 1946 Table I: liquid oxide composition against the atmosphere."""
    out = []
    for r in _rows("darken_gurry_1946_table_I.csv"):
        kind, val = DG46_ATM[r["series"]]
        out.append(dict(src="DG1946 T.I", series=r["series"], T=float(r["Temp., °C."]) + K,
                        atm=(kind, val), o_fe=o_fe_of_r(float(r["(Fe++ + Fe+++)/Fe++ r"])),
                        role="fit"))
    return out


def liquid_iron_saturated():
    """D&G 1946 Table III A (liquid oxide in an iron crucible) and III B (its CO2/CO ratio)."""
    comp = [dict(src="DG1946 T.IIIA", T=float(r["Temp., °C."]) + K,
                 o_fe=o_fe_of_r(float(r["(Fe++ + Fe+++)/Fe++ r"])), role="fit")
            for r in _rows("darken_gurry_1946_table_IIIA.csv")]
    gas = [dict(src="DG1946 T.IIIB", T=float(r["Temp., °C."]) + K,
                atm=("CO2/CO", float(r["pCO2/pCO"])), role="fit")
           for r in _rows("darken_gurry_1946_table_IIIB.csv")]
    return comp, gas


def magnetite_compositions():
    """D&G 1946 Table II: magnetite composition against the atmosphere (r = inf rows, which
    are hematite, dropped)."""
    out = []
    for r in _rows("darken_gurry_1946_table_II.csv"):
        rv = r["(Fe++ + Fe+++)/Fe++ r"]
        if not rv or "∞" in rv:
            continue
        o_fe = o_fe_of_r(float(rv))
        out.append(dict(src="DG1946 T.II", series=r["series"], T=float(r["Temp., °C."]) + K,
                        atm=DG46_MT_ATM[r["series"]], o_fe=o_fe, delta=3.0 - 4.0 / o_fe,
                        role="fit"))
    return out


def _atm_of_gas_text(text, log_po2):
    t = text.replace(" ", "")
    if "pCO2/pCO=" in t:
        return ("CO2/CO", float(t.split("pCO2/pCO=")[1]))
    if "pCO2/pH2=" in t:
        return ("CO2/H2 initial", float(t.split("pCO2/pH2=")[1]))
    if t.startswith("CO2,1atm") or t == "CO2":
        return ("CO2", None)
    if "(Ironcrucible)" in t:
        return ("iron", None)
    return ("pO2", 10 ** float(log_po2))


def transitions():
    """D&G 1946 Table IV: wustite melting (A), magnetite melting (B) and magnetite/hematite
    (C) temperatures in fixed atmospheres, with the stated +- in K."""
    out = []
    for r in _rows("darken_gurry_1946_table_IV.csv"):
        kind = {"A": "wus_liq", "B": "mt_liq", "C": "mt_hem"}[r["section"]]
        out.append(dict(src=f"DG1946 T.IV{r['section']}", kind=kind,
                        T=float(r["Temp., °C."]) + K,
                        sigma_T=float(r["Temp. uncertainty (± °C.)"]),
                        atm=_atm_of_gas_text(r["Composition of gas"], r["Log pO2 (atm.)"]),
                        role="held_out" if kind == "mt_hem" else "fit"))
    return out


def wustite_liquid_compositions():
    """D&G 1946 Table VII: solid and liquid at wustite melting (O/Fe = N2/N1)."""
    return [dict(src="DG1946 T.VII", T=float(r["M. p., °C."]) + K,
                 o_fe_solid=float(r["Composition of Solid N2/N1"]),
                 o_fe_liquid=float(r["Composition of Liquid N2/N1"]), role="fit")
            for r in _rows("darken_gurry_1946_table_VII.csv")]


def fixed_points():
    """D&G 1946 Fig. 1 recommended points (T, wt% O, gas). Used for invariants."""
    out = {}
    for r in _rows("darken_gurry_1946_table_fig1_points.csv"):
        out[r["Point"]] = dict(T=float(r["°C."]) + K if r["°C."] else None,
                               wt_o=float(r["% O"]) if r["% O"] else None,
                               co2_co=float(r["Pco2/Pco"]) if r["Pco2/Pco"] else None,
                               po2=float(r["PO2- (atm.)"]) if r["PO2- (atm.)"] else None)
    return out


def o_fe_of_wt_o(w):
    return (w / 15.9994) / ((100.0 - w) / 55.845)


# Sjoden et al. 1986: Fe, FexO || ZrO2-CaO || NiO, Ni, held out
F_FARADAY = 96485.33


def sjoden_fe_wustite():
    """Raw EMF (Table I) to the Gibbs energy of x Fe + 1/2 O2 = FexO at iron saturation,
    J per mole O: dG = -2FE + dG(NiO), with the NiO/Ni reference the authors used (Charette
    & Flengas, their Eq. 7: -233651 + 84.893 T J/mol, 911-1376 K)."""
    out = []
    for r in _rows("sjoden_1986_table_1.csv"):
        T, E = float(r["T (K)"]), float(r["E (V)"])
        dg = -2 * F_FARADAY * E + (-233651.0 + 84.893 * T)
        out.append(dict(src=f"Sjoden1986 expt {r['Expt']}", T=T, dG=dg, role="held_out"))
    return out


def dieckmann_delta(n_per_T=9):
    """Dieckmann 1982: delta of Fe(3-delta)O4 from his fitted K_V, K_I (Fig. 2 legends, Eq. 13),
    at log a_O2 spread across the magnetite field he measured (bounded by his Eqs. 23, 24).
    His data are figures only; these points stand for them, accuracy 'better than 10 %'."""
    out = []
    for r in _rows("dieckmann_1982_fig2_constants.csv"):
        if not r["figure"].startswith("Fig. 2"):
            continue
        tc = float(r["T [deg C]"])
        T = tc + K
        kv = float(r["K_V"])
        ki = float(r["K_I"].replace("·10^", "e"))
        lo = -29480 / T + 6.75 * math.log10(T) - 10.5      # wustite/magnetite, his Eq. 23
        hi = -26200 / T + 15.12                             # magnetite/hematite, his Eq. 24
        for j in range(n_per_T):
            la = lo + (hi - lo) * (j + 0.5) / n_per_T
            a = 10 ** la
            # Eq. 13 solved for delta
            f = lambda d: (d - (1 - 3 * d) ** 3 / (2 + 2 * d) ** 2 * kv * a ** (2 / 3)
                           + (2 + 2 * d) ** 2 / (1 - 3 * d) ** 3 * ki * a ** (-2 / 3))
            lo_d, hi_d = -0.2, 0.3
            for _ in range(200):
                mid = 0.5 * (lo_d + hi_d)
                if f(lo_d) * f(mid) <= 0:
                    hi_d = mid
                else:
                    lo_d = mid
            out.append(dict(src=f"Dieckmann1982 {tc:.0f}C", T=T, log_ao2_bar=la,
                            delta=0.5 * (lo_d + hi_d), role="fit"))
    return out


# ---------------------------------------------------------------- Darken & Gurry 1945 (wustite)
def _r_mean(row, keys):
    vals = [float(row[k]) for k in keys if row.get(k, "").strip()]
    return sum(vals) / len(vals)


def _gas_of_section(sec):
    """'A. CO2/CO = 0.377' -> atmosphere; '(b)' marks an initial CO2-H2 mixture."""
    body = sec.split(".", 1)[1].replace("(b)", "").strip()
    name, val = [t.strip() for t in body.split("=")]
    return ("CO2/H2 initial", float(val)) if name == "CO2/H2" else ("CO2/CO", float(val))


def wustite_compositions():
    """D&G 1945 Tables V, VI, VII: wustite O/Fe against gas and temperature. Table V
    section C (initial CO2-H2 mixture) is held out."""
    out = []
    keys = ["(Fe++ + Fe+++)/Fe++ r top", "(Fe++ + Fe+++)/Fe++ r", "(Fe++ + Fe+++)/Fe++ r bottom"]
    last_T = None
    for r in _rows("darken_gurry_1945_table_V.csv"):
        sec = r["Gas mixture (section)"]
        # the second sample of a braced pair carries its partner's temperature
        tc = float(r["Temp., °C."]) if r["Temp., °C."].strip() else last_T
        last_T = tc
        out.append(dict(src="DG1945 T.V" + sec[0], T=tc + K,
                        atm=_gas_of_section(sec), o_fe=o_fe_of_r(_r_mean(r, keys)),
                        role="held_out" if sec.startswith("C") else "fit"))
    keys6 = ["(Fe++ + Fe+++)/Fe++ top", "(Fe++ + Fe+++)/Fe++ r", "(Fe++ + Fe+++)/Fe++ bottom"]
    for r in _rows("darken_gurry_1945_table_VI.csv"):
        sec = r["Temperature (section)"]
        tc = float(sec.split(".", 1)[1].strip().rstrip("°"))
        out.append(dict(src="DG1945 T.VI", T=tc + K, atm=("CO2/CO", float(r["CO2/CO"])),
                        o_fe=o_fe_of_r(_r_mean(r, keys6)), role="fit"))
    for r in _rows("darken_gurry_1945_table_VII.csv"):
        out.append(dict(src="DG1945 T.VII", T=1400.0 + K, atm=("CO2/CO", float(r["CO2/CO"])),
                        o_fe=o_fe_of_r(float(r["Fe++ + Fe+++/Fe++ r"])), role="fit"))
    return out


def iron_wustite_gas():
    """D&G 1945 Table II: CO2/CO of iron + wustite (definitive)."""
    return [dict(src="DG1945 T.II", T=float(r["Temp., °C."]) + K, co2_co=float(r["pCO2/pCO"]),
                 role="fit") for r in _rows("darken_gurry_1945_table_II.csv")]


def wustite_magnetite_gas():
    """D&G 1945 Table III: wustite + magnetite; CO2-H2 rows as the initial mixture."""
    out = []
    for r in _rows("darken_gurry_1945_table_III.csv"):
        atm = (("CO2/H2 initial", float(r["pCO2/pH2"])) if r["pCO2/pH2"].strip()
               else ("CO2/CO", float(r["pCO2/pCO"])))
        out.append(dict(src="DG1945 T.III", T=float(r["Temp., °C."]) + K, atm=atm, role="fit"))
    return out


def boundary_compositions():
    """D&G 1945 Table VIII (1100-1400 C, from their data) and Table XII (600-1000 C, the
    selected values; below 1000 C partly other authors'): wustite O/Fe at the iron and
    magnetite boundaries, with the gas ratio where Table XII selects one."""
    out = []
    for r in _rows("darken_gurry_1945_table_VIII.csv"):
        T = float(r["T, °C."]) + K
        if r["A. Iron (Fe++ + Fe+++)/Fe++ r"].strip():
            out.append(dict(src="DG1945 T.VIII", side="Fe", T=T,
                            o_fe=o_fe_of_r(float(r["A. Iron (Fe++ + Fe+++)/Fe++ r"])), role="fit"))
        if r["B. Magnetite (Fe++ + Fe+++)/Fe++ r"].strip():
            out.append(dict(src="DG1945 T.VIII", side="Mt", T=T,
                            o_fe=o_fe_of_r(float(r["B. Magnetite (Fe++ + Fe+++)/Fe++ r"])), role="fit"))
    for r in _rows("darken_gurry_1945_table_XII.csv"):
        tc = float(r["T, °C."])
        if tc >= 1100:
            continue
        T = tc + K
        out.append(dict(src="DG1945 T.XII", side="Fe", T=T,
                        o_fe=o_fe_of_wt_o(float(r["Fe-wüstite boundary % O"])),
                        co2_co=float(r["Fe-wüstite boundary pCO2/pCO Selected value"]), role="fit"))
        out.append(dict(src="DG1945 T.XII", side="Mt", T=T,
                        o_fe=o_fe_of_wt_o(float(r["Wüstite-magnetite boundary % O"])),
                        co2_co=float(r["Wüstite-magnetite boundary pCO2/pCO Selected value"]), role="fit"))
    return out


def holmes_fe_wustite():
    """Holmes et al. 1986 (GCA 50, 2439, Table 3): segmented fit of their EMF for x Fe + 1/2 O2
    = Fe(sat)O, J per mole O, 837-1644 K. Held out; their raw data are not printed."""
    segs = [(837.0, 1042.0, (-303097.0, 683.498, -91.3978, 0.05180)),
            (1042.0, 1184.0, (-259869.0, 29.852, 4.4638, 0.0)),
            (1184.0, 1644.0, (-275770.0, 134.841, -8.4742, 0.0))]
    out = []
    for lo, hi, (a, b, c, d) in segs:
        for T in range(int(lo // 50 + 1) * 50, int(hi), 50):
            out.append(dict(src="Holmes1986", T=float(T),
                            dG=a + b * T + c * T * math.log(T) + d * T * T, role="held_out"))
    return out
