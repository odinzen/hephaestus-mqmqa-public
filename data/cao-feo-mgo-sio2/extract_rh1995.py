"""Write rh1995_ca_mg_silicates.csv from the text layer of Robie & Hemingway (1995), USGS Bull. 2131.

Akermanite (printed p. 321) and merwinite (p. 322) high-temperature tables, read from the PDF's
text layer, not retyped. Each row is T, Cp, S, (H-H298)/T, -(G-H298)/T, dfH, dfG, log Kf; a row
is kept only if -(G-H298)/T = S - (H-H298)/T holds to 0.03 J/K, which catches a misread digit
in any of the three. Rows above the melting point (akermanite 1800 K) are dropped, and so is
akermanite at 1500 K: the bulletin prints S = 650.84, which fails the identity by 0.05 J/K, and the
printed Cp integrated from 1400 K gives 650.89, so the misprint is in S.

Run:  python extract_rh1995.py PATH_TO_BULLETIN.pdf   (needs PyMuPDF)
"""
import re
import sys
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
OUT = HERE / "rh1995_ca_mg_silicates.csv"
# formula, phase, PDF page index, printed page, highest T kept
TABLES = [("Ca2MgSi2O7", "akermanite", 326, 321, 1700.0),
          ("Ca3MgSi2O8", "merwinite", 327, 322, 1600.0)]
MISPRINTS = {("akermanite", 1500.0)}
NUM = re.compile(r"^-?\d+\.\d+$|^\d+$")


def _number(s):
    # the text layer reads a few zeros as o and puts a stray comma in one log K
    s = s.strip().replace("o", "0").replace(",", "")
    return float(s) if NUM.match(s) else None


def rows(page_text):
    vals = [v for v in (_number(s) for s in page_text.splitlines()) if v is not None]
    start = vals.index(298.15)
    out = []
    for i in range(start, len(vals) - 7, 8):
        T, cp, S, ht, gt, dh, dg, _ = vals[i:i + 8]
        if T < 298 or T > 3000 or (T != 298.15 and T % 100):
            break
        out.append((T, cp, S, ht, gt, dh))
    return out


def main(pdf):
    doc = fitz.open(pdf)
    lines = ["# Robie & Hemingway 1995, USGS Bull. 2131 (public domain), high-T tables of akermanite",
             "# (p. 321, to 1700 K, below its 1731 K melting point; the 1500 K row has a misprinted S and is",
             "# left out) and merwinite (p. 322). Extracted",
             "# from the bulletin's text layer by extract_rh1995.py, not retyped; every row passes",
             "# -(G-H298)/T = S - (H-H298)/T to 0.03 J/K. dfH298 in kJ/mol, the rest J/mol/K.",
             "formula,phase,page,T_K,Cp,S,HT_minus_H298_over_T,dfH298_kJ"]
    for formula, phase, idx, printed, t_max in TABLES:
        rr = rows(doc[idx].get_text())
        dfh = rr[0][5]
        kept = 0
        for T, cp, S, ht, gt, _ in rr:
            if T > t_max or (phase, T) in MISPRINTS:
                continue
            if abs(gt - (S - ht)) > 0.03:
                raise SystemExit(f"{phase} {T} K fails the identity: {gt} vs {S - ht:.2f}")
            lines.append(f"{formula},{phase},{printed},{T:g},{cp:.2f},{S:.2f},{ht:.2f},{dfh:.1f}")
            kept += 1
        print(f"{phase}: {kept} rows, dfH298 {dfh} kJ")
    OUT.write_text("\n".join(lines) + "\n", encoding="ascii")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
