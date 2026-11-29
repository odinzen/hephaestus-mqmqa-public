"""Blind test of the frozen CaO-FeO file against Allen & Snow 1955 (J. Am. Ceram. Soc. 38, 264),
held out of the assessment and opened only after the parameters were fixed.

Table V (p. 275): melts on the lime-wustite join in iron crucibles, compositions as plotted
(wt% CaO, total iron as "FeO"), quenched from above and below the liquidus. The liquidus is
bracketed by the highest quench holding crystals and the lowest all-liquid quench. Section
(4) (p. 269): calciowustite has a minimum at about 26 wt% CaO and 1108 degC, reaches about
CaO.2"FeO" and melts incongruently at 1133 degC to lime and liquid; lime takes up about 8 mol%
FeO.

Run:  python blind_test.py [other.dat]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "python"))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402

DAT = HERE.parent / "CaO-FeO.dat"
LIQ = "CAO-FEO-LIQUID"
K = 273.15

# (sample, wt% CaO plotted, highest degC with crystals, lowest degC all liquid, primary solid)
TABLE_V = [("A-60", 4.35, 1336, 1343, "wustite"), ("A-61", 7.4, 1307, 1312, "wustite"),
           ("A-26", 8.4, 1299, 1305, "wustite"), ("A-70", 12.6, 1247, 1257, "wustite"),
           ("A-17", 14.0, 1264, 1270, "wustite"), ("A-89", 15.9, 1215, 1221, "wustite"),
           ("A-8", 16.9, 1201, 1206, "wustite"), ("A-50", 18.1, 1193, 1201, "wustite"),
           ("A-18", 21.8, 1151, 1157, "wustite"), ("A-28", 22.8, 1145, 1150, "wustite"),
           ("A-67", 24.4, 1133, 1137, "wustite"), ("A-30", 27.4, 1134, 1135, "wustite"),
           ("A-48", 28.9, 1240, 1264, "lime")]
# A-41 (34.3 wt% CaO) still holds lime at 1458 degC: its liquidus is above 1731 K
LIME_ABOVE = ("A-41", 34.3, 1458 + K)


def x_feo(w_cao):
    n_ca, n_fe = w_cao / 56.077, (100.0 - w_cao) / 71.844
    return n_fe / (n_ca + n_fe)


def all_liquid(db, T, x):
    r = gem.equilibrium(db, T, {"CA": 1.0 - x, "FE": x, "O": 1.0})
    return all(s.phase == LIQ for s in r.sets)


def liquidus(db, x, lo=1200.0, hi=3000.0):
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if all_liquid(db, mid, x) else (mid, hi)
    return hi


def main():
    db = mqmqa.Database.read(sys.argv[1] if len(sys.argv) > 1 else str(DAT))
    print("  sample  wt% CaO  x_FeO   measured K (bracket)   model K   model - measured")
    errs = []
    for name, w, t_lo, t_hi, solid in TABLE_V:
        x = x_feo(w)
        m = 0.5 * (t_lo + t_hi) + K
        t = liquidus(db, x)
        errs.append(t - m)
        print(f"  {name:6s}  {w:5.1f}   {x:.3f}   {m:7.1f} ({t_lo + K:.0f}-{t_hi + K:.0f})   {t:7.1f}   {t - m:+6.1f}  {solid}")
    name, w, t_min = LIME_ABOVE
    t = liquidus(db, x_feo(w))
    print(f"  {name:6s}  {w:5.1f}   {x_feo(w):.3f}   above {t_min:.0f}           {t:7.1f}")
    wus = [e for e, row in zip(errs, TABLE_V) if row[4] == "wustite"]
    print(f"\n  wustite liquidus, {len(wus)} melts: mean {sum(wus) / len(wus):+.0f} K, "
          f"RMS {(sum(e * e for e in wus) / len(wus)) ** 0.5:.0f} K, worst {max(wus, key=abs):+.0f} K")


if __name__ == "__main__":
    main()
