# MgO-Al2O3-SiO2 - provenance and limits (2026-11-26)

This ternary has no file of its own. It lives in the five-oxide file (data/slag5), which carries
the three shipped binary liquids, the solids of every edge, and the two ternary compounds here
(`compounds.py`). The rule was written before any ternary result (assessment/RULE.md).

## Data (each read twice, only agreed values kept)

| Source | What | File |
|---|---|---|
| Keith & Schairer 1952 | quench runs of ten melts near cordierite-sapphirine-spinel-mullite; six invariant points, three with compositions | keith_schairer_1952.csv |
| Robie & Hemingway 1995, p. 334 | cordierite heat capacity, entropy and formation enthalpy table | rh1995_cordierite.csv |
| Charlu, Newton & Kleppa 1975, Table 2 | formation enthalpies from the oxides at 970 K: sapphirine, cordierite, spinel | compounds.py `DH_OX` |

One reading disagreement: Keith & Schairer melt 52S at 1460 C. Checked on the page, it reads
"Small amount sapphirine in glass".

## Compounds

- **Cordierite** Mg2Al4Si5O18: Robie & Hemingway's table, fitted to the Cp form the shipped
  silicates use, within 92 J over the table.
- **Sapphirine** Mg7Al18Si3O40: Charlu's enthalpy of 0.6 cordierite + 5.8 spinel + 2 corundum =
  sapphirine, +8.43 kJ, put on the shipped cordierite, spinel and corundum. The reaction's heat
  capacity is taken as zero. Its entropy is the one fitted compound parameter, set by invariants
  X and W: +131.6 J/K (X +131.7, W +131.5).

## Liquid

1. **Prediction, the three binaries and no ternary term.** The quench-run liquidus came out
   170 K high (RMS over the ten melts, mean +170 K), first crystal as measured 7 of 9, invariants
   X, N and W 180-197 K high. Sapphirine's entropy came out -63 J/K, the wrong sign for a
   disordered compound. By rule 4 (a miss above 60 K), a ternary term was added.
2. **The term**, chosen among three by the invariant cost (an exploratory choice among three),
   fitted to the three invariants with compositions (X, N, W, sigma 10 K), sapphirine's entropy
   re-derived at each trial:

   | Term | Value | Cost |
   |---|---|---|
   | Mg-Si interaction with Al | -95.2 kJ | 1.85 |
   | Al-Si interaction with Mg | -24.9 kJ | 502.4 |
   | Mg-Al interaction with Si | -42.1 kJ | 510.5 |

   The Mg-Si term was adopted (`data/slag5/liquid.py` `TERNARY_NEW`), 1.9 times its 50 kJ prior.

## Results from the written file

| | Prediction (no term) | With the term |
|---|---|---|
| X, 1482 C (fitted) | +180 K | 0 K |
| N, 1460 C (fitted) | +195 K | +3 K |
| W, 1453 C (fitted) | +197 K | +1 K |
| **held out:** quench-run liquidus, 10 melts, RMS (mean) | 170 K (+170) | 10 K (-9) |
| **held out:** first crystal as measured | 7 of 9 | 6 of 9 |

With the term the three spinel melts (59S, 50K, 54S) crystallize sapphirine first, 9-17 K below
the measured liquidus. The other three invariants (P, M, V) are printed without compositions and
are not scored.

## Limits

- **Sapphirine's entropy absorbs everything else.** It has no measured entropy or heat capacity,
  and the spinel calorimetry disagrees: the shipped MgAl2O4 has dH from the oxides -36.5 kJ
  (Navrotsky & Kleppa), Charlu -22.5 kJ at 970 K. Cordierite: shipped -83.1 kJ, Charlu
  -66.4 kJ. Forsterite agrees within 0.6 kJ. Not changed here.
- **Only the cordierite-sapphirine-spinel-mullite corner is tested.** Rankin & Merwin 1918 and
  Osborn & Muan, which cover the whole triangle, are not on the shelf. Elsewhere the liquid is a
  prediction.
- **No mixing enthalpy or activity data** for the ternary melt are on the shelf.

## Code provenance

`compounds.py` and `assessment/assess.py` were written in this repository on 2026-11-26. No other
implementation's source was opened while writing them.
