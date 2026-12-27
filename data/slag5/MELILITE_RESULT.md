# Melilite result (2026-12-25)

Run under MELILITE_RULE.md (approved 2026-12-25). Shipped into the private CaO-FeO-MgO-Al2O3-SiO2.dat
on 2026-12-26 on Michael's "Add melilite"; the rebuilt file is byte for byte the one checked here. The
public CaO-Al2O3-SiO2.dat is unchanged.

## Pass marks

| Mark | Result |
|---|---|
| 1. Fit to Charlu, Newton & Kleppa 1981 Table 2 (11 runs, 7 compositions) | Pass. Weighted RMS 0.49 (mark 1 or less), worst point 1.2 of its own standard deviation |
| 2. Engine against pycalphad on MELILITE (20 compositions at 1000, 1500, 1873 K) | Pass. Largest relative difference 4.6e-16; pycalphad loads the file |
| 3. Faces unchanged (378 equilibria on CaO-Al2O3-SiO2 and CaO-MgO-SiO2, 1400/1600/1800 K) | Pass. Same phases everywhere, largest energy difference 5.8e-11 J/mol |

Fitted terms (charlu_1981_melilite.csv, melilite.py): L0 = 12.08 +- 2.17 kJ, L1 = -11.98 +- 3.46 kJ,
no temperature dependence. Excess enthalpy 3.39, 3.02 and 1.14 kJ/mol at x(gehlenite) 0.25, 0.5 and
0.75, which agrees with the authors' own Margules fit to within 0.05 kJ.

## Split (reported, not a pass mark)

| | Shipped file | With melilite |
|---|---|---|
| Iron-free condition S, 1673 K | 33 | 30 |
| Iron-free condition S, 1873 K | 2 | 2 |
| Full lattice, 1673 K, two liquids | 232 (151 all five oxides, 48 no MgO, 33 no FeO) | 229 (151, 48, 30) |
| Points above the liquid's hull, 1673 K | 576 | 576 (liquid unchanged) |
| No phase combination found, 1673 K | 4 | the same 4 iron-rich points |

Melilite takes three points out of the split, all iron-free and lime-alumina rich (Ca 0.40-0.45,
Al 0.20-0.25), where larnite and melilite now crystallize from one liquid. It appears beside two
liquids at 22 more points, 9 of them iron-free. The deepest split, 270 J at Ca 0.4, Mg 0.15, Al 0.15,
Si 0.3, is unchanged. The ideal-mixing trial (2026-12-19) left 21 iron-free points; the measured
positive mixing enthalpy makes the solid solution less stable, so it removes fewer.
