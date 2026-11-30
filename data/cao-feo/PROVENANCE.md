# CaO-FeO.dat provenance (iron-saturated CaO-FeO, v0.1)

The CaO-FeO edge of the five-oxide slag, under iron saturation with all iron counted as Fe2+
(total iron as FeO), as in data/feo-sio2. Built 2026-11-18. Three kinds of phase:

| Phase | Model | Source |
|---|---|---|
| `CAO-FEO-LIQUID` | MQMQA, Ca2+ and Fe2+ on O, one chemical group | end members imported from data/cao-sio2 (CaO) and data/feo-sio2 (FeO, with `FEO_LIQ_BETA` below 1650 K); excess assessed here |
| `LIME_WUSTITE` | (Ca,Fe)O, one metal site, L0 + L1 (y_Ca - y_Fe) | end members the lime of data/cao-sio2 and the iron-saturated wustite of data/feo-sio2; the form of data/magnesiowustite, so (Ca,Fe,Mg)O can later be one phase |
| `FE_FCC`, `FE_LIQUID` | stoichiometric iron | SGTE unary (Dinsdale 1991) via `espei.refdata`, transcribed in `iron.py`, non-magnetic GHSERFE as in the wustite of data/feo-sio2 |

`build_dat.py` writes the file; `assessment/assess.py` fits `assessment/dataset.py`;
`diagram.py` recomputes the diagram from the written file with all phases (gem);
`assessment/blind_test.py` and `assessment/ferrite_check.py` are the checks below;
`face_check.py` is the CaO-FeO-SiO2 face comparison. Iron spectates: the file has no ferric
iron, so metal only fixes the oxygen potential of iron saturation.

Alpha and delta iron are not written: without the magnetic term (a stoichiometric phase has
no place for it) they are never stable. Gamma iron is the stable form from 1185 to 1667 K; from
1667 to 1811 K real delta iron sits about 0.1 kJ below it, which moves only the oxygen potential.

## Assessed parameters (2026-11-18)

Liquid, Q terms on (Ca,Fe/O,O): [0,0] = -125623.3 + 51.7035 T, [1,0] (chi_Ca) = -36834.4 J.
Lime-wustite: L0 = 24651.1 J, L1 = 4622.0 J (y_Ca - y_Fe), temperature independent (a
temperature term on L0 was freed and stayed at zero). Reference offset of the Larson & Chipman
activities (stoichiometric FeO against the iron-saturated melt): -0.0085 in ln a.

## Data

Read from the scans in juno/literature/oxide-slag; figures digitized on a pixel grid.

| Data | Source | Weight | Use |
|---|---|---|---|
| a(FeO), liquid along iron saturation, 1823 K, five points | Larson & Chipman 1954, JOM 6, 759, Fig. 5 | 0.05 in ln a, one common offset | fit |
| liquid saturated with lime and iron, 1823 K, x_FeO 0.549 | same figure | 0.02 in x | fit |
| lime in equilibrium with liquid and iron, 1473/1573/1673 K, x_FeO 0.090/0.072/0.059 | Timucin & Morris 1970, ASTM STP 472, 25, Fig. 5 | 0.005 | fit |
| solid miscibility gap, 1373 K, x_FeO 0.118 and 0.674 | Tiberg & Muan 1970, Metall. Trans. 1, 435, Fig. 1 | 0.015 | fit |
| a(FeO) in calciowustite, x_FeO 0.799, 1373 K, 0.884 | same, Table III no. 22 | 0.03 in ln a | fit |
| a liquid exists near the join at 1373 K | same, p. 437 | penalty above 1373 K | fit |
| liquid saturated with lime and iron, 1873 K, x_FeO 0.472 | Gurry & Darken 1950, JACS 72, 3906, Fig. 1 (from Fetters & Chipman 1940) | | held out |
| lime limit with wustite at 1363 K, x 0.098, a(FeO) 0.79, a(CaO) 0.94 | Timucin & Morris 1970, Fig. 6 (from Johnson & Muan 1967) | | held out |
| liquidus of 13 melts on the join, the calciowustite minimum and peritectic | Allen & Snow 1955, JACerS 38, 264, Table V and section (4) | | blind test, opened after the parameters were fixed |

Not used: Elliott 1955 (JOM 7, 485) Fig. 1 replots Taylor & Chipman for (CaO + MgO)-FetO
melts at 1873 K, log gamma(FetO)/N^2 = -1.0, i.e. a regular solution near -36 kJ; MgO from the
crucibles is lumped with CaO there, so it is not CaO-FeO data. Timucin & Morris Fig. 4 is a
compiled diagram with no stated source; it may draw on Allen & Snow and was not fitted.

## Result

Fitted (14 residuals, cost 7.25, RMS 1.06 sigma), every one recomputed from the written file. Refitted
2026-11-26 on the refitted FeO-SiO2 liquid (FeO(l) slope -28.34 to -27.26 J/K after two Bowen & Schairer
rows were corrected); the 2026-11-18 fit had cost 8.05, RMS 1.11 sigma:

| Target | Model | Measured |
|---|---|---|
| a(FeO) liquid at x_FeO 0.881 / 0.787 / 0.710 / 0.645 / 0.555, 1823 K | 0.884 / 0.802 / 0.724 / 0.637 / 0.463 | 0.90 / 0.80 / 0.70 / 0.60 / 0.50 |
| lime + liquid, 1823 K, liquid x_FeO | 0.517 | 0.549 |
| lime limit with liquid, 1473 / 1573 / 1673 K | 0.090 / 0.067 / 0.057 | 0.090 / 0.072 / 0.059 |
| solid gap, 1373 K | 0.139 / 0.681 | 0.118 / 0.674 |
| a(FeO) calciowustite, x_FeO 0.799, 1373 K | 0.841 | 0.884 |
| lowest liquid on the join | eutectic lime + calciowustite + liquid, 1387 K, liquid x_FeO 0.527 | liquid present at 1373 K |

Held out (predicted, never fitted):

| Target | Model | Measured | Error |
|---|---|---|---|
| lime + liquid at 1873 K, liquid x_FeO (Gurry & Darken) | 0.512 | 0.472 | +2.0 sigma (0.02) |
| lime limit at 1363 K (Johnson & Muan) | 0.135 | 0.098 | +2.5 sigma (0.015) |
| a(FeO) there | 0.793 | 0.79 | +0.1 sigma |
| a(CaO) there | 0.917 | 0.94 | -1.2 sigma |

Blind test, Allen & Snow 1955 (`assessment/blind_test.py`), scored on the 2026-11-18 parameters and not
rerun on the 2026-11-26 refit (that paper is now a sealed source, scored only through the collector): **the model fails it on the FeO-rich
side.** The wustite liquidus of their 12 melts from 4 to 27 wt% CaO is predicted on average
110 K too high (RMS 120 K, worst +170 K near 24 wt% CaO). Their lowest liquid on the join is a
calciowustite minimum at 1381 K near x_FeO 0.69, with calciowustite reaching about CaO.2FeO and
melting incongruently at 1406 K; the model has a eutectic at 1388 K, the temperature close, the
liquid at x_FeO 0.53 instead of about 0.68. Lime is the primary phase from 28.9 wt% CaO with its
liquidus at 1525 K (model 1555 K), but at 34.3 wt% CaO lime still holds at 1731 K where the
model is already liquid at 1512 K. The lime solubility at the peritectic, about 8 mol% FeO by
their lattice parameters, compares with 0.15 in the model at its eutectic.

## Why the FeO-rich side fails: the FeO(l) correction

FeO(l) carries `FEO_LIQ_BETA` from data/feo-sio2: below 1650 K the supercooled FeO liquid is
raised by 28.34 J/K times (1650 K - T), about 7 kJ at 1400 K, calibrated there on the fayalite and
wustite liquidus of FeO-SiO2. In CaO-FeO this pushes the wustite liquidus up. With the
correction set to zero and nothing refitted, the liquid on the wustite liquidus at 1573 K moves
from x_FeO 0.695 to 0.874 (Allen & Snow: about 0.88), and the eutectic drops below 1300 K.
Refitted on the same data with the correction at zero (`assess.py --fit --feo-liq-beta=0`,
diagnosis only, not shipped, and fitted after the blind test had been seen, so for it the test
is no longer blind): cost 6.97 against 8.05; liquid [0,0] -69542.8 + 19.95 T, [1,0] -35596.1,
solid L0 24596.1, L1 5816.7; every held-out point within 1.5 sigma (1873 K lime liquidus
0.502, lime limit at 1363 K 0.113 with a(FeO) 0.778, a(CaO) 0.927); a liquid on the join at
1373 K as Tiberg & Muan see. Against Allen & Snow the wustite liquidus error halves (mean
+52 K, RMS 58 K, worst +84 K), but the lime side gets worse: A-48 (28.9 wt% CaO) 77 K low,
and A-41 (34.3 wt%) liquid at 1383 K where they still have lime at 1731 K. So the correction
explains about half of the FeO-side miss; in both versions the CaO-rich liquid is too stable
between 1400 and 1700 K, which points at the shipped CaO(l) (its fusion enthalpy, 79.5 kJ at
2845 K, is an estimate, data/cao-sio2) or at the lime-limit data the fit leans on there.

The correction belongs to the shared FeO liquid, so this file keeps it, as the program rule
requires. Whether to move the supercooled FeO(l) level out of the end member and into the
FeO-SiO2 excess is Michael's decision (it changes a shipped number of data/feo-sio2).

## Calcium ferrite at iron saturation

With iron present, ferrous oxide can disproportionate into a ferrite:
2 CaO + 3 FeO = Ca2Fe2O5 + Fe. From Robie & Hemingway 1995 (hematite p. 192, wustite p. 190) and
Jacob, Dasgupta & Waseda 1999 (Z. Metallkd. 90, 486, eq. 10: 2 CaO + Fe2O3 = Ca2Fe2O5,
-45280 - 13.51 T J, measured 975-1275 K), with the CaO and FeO activities of the assessed
lime-wustite where lime and calciowustite coexist (`assessment/ferrite_check.py`):

| T (K) | 1100 | 1200 | 1300 | 1400 | 1500 |
|---|---|---|---|---|---|
| dG, kJ | -16.0 | -10.6 | -4.9 | +1.2 | +7.7 |

So dicalcium ferrite plus iron replaces lime plus calciowustite below about 1380 K (+-40 K for a
2 kJ uncertainty in the data, which are extrapolated above 1275 K). This agrees with the
measurements: Allen & Snow find C2F in iron-saturated melts quenched at 1048-1084 degC (Table V,
A-18, A-28, A-48, A-41) and Timucin & Morris draw lime + C2F and wustite + C2F below about
1050 degC (Fig. 4); Tiberg & Muan see none at 1373 K. CaFe2O4 + Fe is stable only below about
1040 K and only without excess lime. No calcium ferrite is stable at iron saturation above about
1400 K, and this file, which has no ferric iron, is meant for 1400 K and above.

## The CaO-FeO-SiO2 face of the shipped quaternary

`face_check.py` builds the CaO-FeO-SiO2 face of the shipped quaternary liquid in memory, as
shipped (CaO-FeO ideal) and with this file's CaO-FeO terms added on the same indices, and
counts the nodes of a 1/40 grid (741 interior points) where the liquid alone splits in two.
A split with one liquid above x_SiO2 0.85 is the measured silica-rich gap of the FeO-SiO2 and
CaO-SiO2 binaries (metastable below the liquidus); any other split is the basic two-liquid
region no measurement supports. Nothing is written into data/cao-feo-mgo-sio2.

| T | silica-rich gap | basic split, shipped | basic split, with this edge |
|---|---|---|---|
| 1700 K | 118 | 211 | 93 |
| 1873 K | 105 | 188 | 71 |

The edge removes a little more than half of the spurious region and narrows it: at 1700 K the
widest split was an FeO-rich basic liquid (CaO/FeO/SiO2 0.15/0.78/0.07) against a lime
silicate liquid (0.59/0.10/0.31); with the edge the two liquids are 0.25/0.60/0.15 and
0.44/0.28/0.28. It does not go away: a CaO-FeO-SiO2 ternary term is still needed, as the
quaternary's PROVENANCE says. (The shipped count is higher than the "about 100 nodes" there,
which counted by a different rule; both counts here use the one rule above.)

## Limits

- Fe2+ only. Iron-saturated lime-rich melts hold about 6 mol% Fe2O3 at lime saturation
  (Larson & Chipman); it is counted as FeO, so the liquid excess carries the effect of ferric
  iron.
- The liquid excess entropy is large (+51.7 J/K on [0,0]). The lime-limit data at 1473-1673 K
  ask for a liquid more strongly bound at low temperature than the 1823 K activities; with the
  shipped CaO(l) (fusion enthalpy an estimate) and FeO(l) the only way to meet both is a
  temperature-dependent interaction, which also makes the lime liquidus nearly vertical
  (x_FeO 0.53 from 1400 to 1700 K). An alternative with a temperature-independent liquid and a
  -43 J/K term on the solid L0 cost 16.2 against 8.05, with a similar lime liquidus.
- Larson & Chipman's own data disagree with each other through the CaO fusion data: their lime
  saturation at 1823 K needs a strongly negative CaO activity in the melt (regular-solution
  equivalent near -57 kJ), their FeO activities a nearly ideal one (near -7 kJ).
- No data on the FeO-rich liquidus entered the fit; see the blind test.

## Papers wanted (not on the shelf)

- W. A. Fischer and H. J. Fleischer, Arch. Eisenhuttenw. 32 (1961) 1-10, cited by Tiberg & Muan
  (ref. 2) for the CaO-FeO equilibria.
- R. E. Johnson and A. Muan, Trans. TMS-AIME 239 (1967) 1931-1939: activities in lime and
  calciowustite at 1080 degC with iron (used here only through Timucin & Morris Fig. 6).
- W. C. Hahn Jr., PhD thesis, Pennsylvania State University 1960: limits of the solid solutions.
- K. L. Fetters and J. Chipman, Trans. AIME 140 (1940) 170 (Larson & Chipman ref. 2): slag-metal
  equilibria, the source of the lime and iron saturated melt at 1873 K.
- Taylor and Chipman, cited by Elliott 1955 (ref. 7): FeO activities in basic
  slags in MgO crucibles.
- M. Timucin, PhD thesis, University of Missouri-Rolla (about 1970): the data behind Timucin &
  Morris 1970.

## Refit of 2026-11-28 on the uncorrected FeO(l)

Refitted under assessment/RULE.md with Schürmann and Kraume 1976 (Fig. 2a, 27 liquidus points,
round-2 fit data) on the FeO(l) whose below-melting correction is now 0 (data/slag5/
ENDMEMBER_RULE.md). On the old FeO(l) the rule's fit failed (cost 435, Gurry and Darken at
10 sigma). Now: cost 38.91 with a T coefficient on the liquid [1,0] kept; the calciowustite
liquidus within about 15 K at every Schürmann point and his lime liquidus at 29 wt% CaO within
15 K; the lime limit at 1363 K improves from 2.5 to 0.7 sigma. Two results are worse: the most
CaO-rich Larson and Chipman activity (-4.7 sigma) and the held-out lime liquidus at 1873 K, Gurry
and Darken, +6.5 sigma (was +2.0), past the rule's 3 sigma. Both are lime-saturated melts with
21-24% of their iron as Fe3+, which this file does not model; the ferric-iron step is where the
lime side gets fixed. Shipped on Michael's decision to move the correction (2026-11-28).
The section "Why the FeO-rich side fails" above describes the file before this refit.
After the refit the lowest liquid on the join is the eutectic lime + calciowustite + liquid at
1395 K with the liquid at x_FeO 0.69 (1388 K at 0.53 before). tests/test_cao_feo.py checks the
refit's bounds: lime + liquid at 1823 K within 3.5 sigma and the held-out 1873 K point within 7,
both on the FeO-rich side; Larson and Chipman's activities within 3 sigma except the most CaO-rich
point (5); the solid gap within 2.5; Schürmann's liquidus within 30 K at every point. Michael chose
this version over the one fitted without Schürmann (2026-11-29), which kept the original targets
within 2 sigma but left Schürmann's liquidus about 100 K high near 23 wt% CaO and 150 K low on
the lime side.
