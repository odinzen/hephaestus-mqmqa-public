"""Is a calcium ferrite stable with metallic iron on the CaO-FeO join?

With iron present, ferrous oxide can give up iron to form a ferric compound:

    2 CaO + 3 FeO(wustite) = Ca2Fe2O5 + Fe          (dicalcium ferrite)
    CaO + 3 FeO(wustite)   = CaFe2O4 + Fe           (monocalcium ferrite)

dG = dfG(Fe2O3) - 3 dfG(Fe0.947O) + dG(ferrite from CaO + Fe2O3) - RT (n ln a_CaO + 3 ln a_FeO)

Sources, read from the scans:
  dfG of hematite and of iron-saturated wustite Fe0.947O: Robie & Hemingway 1995, USGS Bull.
  2131, pp. 190 and 192 (wustite is the model's solid FeO, data/feo-sio2).
  2 CaO + Fe2O3 = Ca2Fe2O5: -45,280 - 13.51 T J (+-275), CaO + Fe2O3 = CaFe2O4: -37,480 + 1.16 T
  J (+-250): Jacob, Dasgupta & Waseda 1999 (Z. Metallkd. 90, 486), eq. 10 and eq. 6,
  measured 975-1275 K.
Activities of CaO and FeO from the assessed lime-wustite where lime and calciowustite coexist,
the compositions at which the ferrite reaction is most favoured.

Run:  python ferrite_check.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import phase_diagram as pdg  # noqa: E402

R = 8.3145
# T (K): dfG kJ/mol, Robie & Hemingway 1995 (wustite table ends at 1600 K)
DFG_FE2O3 = {1000: -562.8, 1100: -538.0, 1200: -513.2, 1300: -488.4, 1400: -463.8,
             1500: -439.2, 1600: -414.7}
DFG_WUSTITE = {1000: -199.0, 1100: -192.5, 1200: -185.9, 1300: -179.3, 1400: -172.8,
               1500: -166.3, 1600: -159.9}


def dg_c2f(T):
    return -45280.0 - 13.51 * T


def dg_cf(T):
    return -37480.0 + 1.16 * T


def main():
    print("   T    3FeO=Fe+Fe2O3   C2F+Fe pure   C2F+Fe in gap   CF+Fe pure   (kJ)")
    for T in sorted(DFG_FE2O3):
        redox = 1000.0 * (DFG_FE2O3[T] - 3.0 * DFG_WUSTITE[T])
        c2f, cf = redox + dg_c2f(T), redox + dg_cf(T)
        gap = pdg.solid_gap(float(T))
        if gap:
            x = gap[0]
            lg_ca, lg_fe = pdg.lw.ln_gamma(1.0 - x, float(T))
            ln_ca, ln_fe = math.log(1.0 - x) + lg_ca, math.log(x) + lg_fe
            in_gap = c2f - R * T * (2.0 * ln_ca + 3.0 * ln_fe)
            tag = f"{in_gap / 1000:+8.1f} (aCaO {math.exp(ln_ca):.2f}, aFeO {math.exp(ln_fe):.2f})"
        else:
            tag = "   no gap"
        print(f"  {T}   {redox / 1000:+8.1f}       {c2f / 1000:+8.1f}      {tag}   {cf / 1000:+8.1f}")


if __name__ == "__main__":
    main()
