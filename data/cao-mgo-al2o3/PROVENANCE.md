# CaO-MgO-Al2O3 - provenance and limits (2026-11-28)

This ternary has no file of its own. It lives in the five-oxide file (data/slag5) on the three
shipped edges: CaO-Al2O3 (dry v0.2), MgO-Al2O3 and CaO-MgO (data/cao-mgo). Ca3MgAl4O10 joins the
solids (`compounds.py`). Ca12Al14O33 is added only for calculations of runs made in air, shifted
+21.0 kJ on Coughlin and Bonnickson so it melts at 1728 K on the dry edge. The stored model is the
outcome of rule 2 (assessment/RULE.md), written before any fit on the modern data.

## Data

- Fitted (`deaza_1999.csv`, `lee_park_jung_2023.csv`, each read twice, every value agreed):
  - de Aza et al. 1999, Tables III-V: 12 liquids saturated with two solids;
  - the invariant points E1, E2, E3 and P2 (Majumdar 1964, quoted by de Aza), P3, P4 and
    de Aza's points 2 and 3;
  - Lee, Park and Jung 2023, Table I: six glasses co-saturated with lime and periclase.
- Held out, never fitted: Rankin and Merwin 1916 (`rankin_merwin_1916.csv`, read twice, 128
  rows), every quench run of Tables I-XIII and the six invariant points. Three printed
  compositions do not add to 100 within 1 wt% and are skipped.
- Left out, with the reason in RULE.md: Ramakrishna Rao's point 1, Hino et al. 1993, and Ohta and
  Suito 1996 (sealed for the slag blind test).

## The fit (rule 2)

Each measured liquid scores every solid it was saturated with: the temperature at which that
solid first appears in the measured liquid, the other solids held out, minus the measured
temperature. The Ca3MgAl4O10 enthalpy is fitted first; ternary terms are then added one at a time,
the best first, and kept only if they lower the cost by more than 2.

| Step | Ca3MgAl4O10 dH (J) | Terms (kJ) | Cost |
|---|---|---|---|
| enthalpy alone | -1222 | none | 1102.5 |
| + Ca-Mg with Al | -2083 | -91.7 | 750.7 |
| + Ca-Al with Mg | +1160 | -140.1, +22.0 | 389.2 |
| + Mg-Al with Ca (stored) | -34.5 | -269.7239, +146.1363, -39.7439 | 288.7 |

Stored in `compounds.py` (`C3MA2_DH`) and data/slag5/liquid.py (`TERNARY_NEW`). Ca3MgAl4O10 thus
lies almost exactly at Ca3Al2O6 + MgAl2O4. The fit misses the 57 solid-liquid pairs by 38.8 K RMS.
The largest misses are spinel at de Aza Table III, 1400 C (+145 K) and at P3 (+136 K), and lime at
Lee sample 5 (+62 K).

The fit ran on the Sol supercomputer at Arizona State University (job 2554890, 2026-11-28, one
128-core node, about 2 hours; package built by scripts/sol_slag). The shipped file was rebuilt
here from the stored values. It differs from the file the Sol job wrote only in the three terms,
rounded to 0.1 J, and in compound coefficients outside this ternary.

We acknowledge Research Computing at Arizona State University for providing HPC resources that
have contributed to the results in this dataset (D. M. Jennewein et al., The Sol Supercomputer at
Arizona State University, PEARC '23, 296-301, 2023, https://doi.org/10.1145/3569951.3597573).

Lime and periclase are two composition sets of one rock-salt phase. The solver's default start
grid missed a small periclase set beside lime at Lee sample 6, moving its appearance temperature
by 9.5 K, and a grid of 20 steps still missed it at Lee samples 1-4 (by 1 to 9 K). The fit uses
50 steps for these two solids (`fit.py`, `HALITE_GRID`); 50, 100 and 200 steps give the same
temperatures at every Lee pair. The fit run on this computer before this was found (2026-11-27)
was stopped and is not used.

Check, not shipped: the same fit without the three Majumdar invariants that carry Ca12Al14O33
(E1, E2, E3) gives -270.8, +148.6 and -40.7 kJ, and held-out scores within 0.3 K of the stored
fit.

## Held-out result

Scored on the 53 Rankin and Merwin quench compositions with Ca12Al14O33 in the file
(`assessment/score.py`; a composition inside its measured bound counts as 0). Pass mark, fixed in
RULE.md before the fit: liquidus RMS at or below 30 K and the first solid right at 29 or more of
49.

| Liquid | Quench liquidus, RMS | First solid as measured | Invariants, model minus measured |
|---|---|---|---|
| **rule 2, stored** | **18.8 K** | **29 of 49** | mean +79 K, RMS 96 K |
| edges only, no term (dry file, rule 1) | 28.2 K | 29 of 49 | RMS 104 K |
| rule 1 pair, Ca-Al with Mg + Ca-Mg with Al (dry file) | 62.8 K | 23 of 49 | RMS 58 K |

The stored model passes, the first-solid count exactly at the mark. Of the 15 compositions outside
their measured bounds, the RMS miss is 35.3 K (mean +6.8 K, worst 76 K). The model gets
Ca12Al14O33 first in 1 of Rankin and Merwin's 3 fields. Its recurring miss is spinel or CaAl4O7
first where CaAl2O4 was measured. Its liquidus at the invariant compositions lies above Rankin and
Merwin's invariant temperatures, most at points 3 and 4 (+139 and +135 K, spinel first).

## Checks

- Two terms lie well outside their 50 kJ prior: Ca-Mg with Al at 5.4 times it, Ca-Al with Mg at
  2.9 times.
- With every other phase held out, the liquid splits into two at MgO-rich compositions: at 1700 K
  on 45 grid points (27 with no ternary term) and at 1873 K on 13 (none with no term). With the
  solids allowed, neither liquid shows two stable liquids at any of 855 points from 1800 to
  2400 K on a 5 mol% grid. The split lies below the liquidus.
- The CaO-Al2O3 eutectics around Ca12Al14O33 come out 1711.5 and 1725.0 K against Rankin and
  Wright's 1668 and 1673 K (+43 and +52 K). They belong to the dry edge, which no ternary term
  changes.
- Not yet run, though RULE.md lists them: Lee's MgO in lime and CaO in periclase against the
  CaO-MgO edge, and Glushko's Ca3MgAl4O10 at 1960 K.

## Limits

- **Ca12Al14O33** needs water to be stable and is not in the dry edge. With the shift above it
  melts at the right temperature, but the eutectics on either side stay 43-52 K high, and the
  Majumdar invariants are partly an edge problem.
- **No thermochemistry** of the ternary melt was fitted. The one activity source on the shelf is
  sealed for the blind test.
- **Ca2Mg2Al28O46 and CaMg2Al16O27** (alumina corner, above 1750 C) are not modelled; no
  measurement of their fields is on the shelf.

## Rule 1, superseded 2026-11-27

Rule 1 fitted the six Rankin and Merwin invariants on the dry file with no Ca3MgAl4O10. Its stored
pair (Ca-Al with Mg -48.5 kJ, Ca-Mg with Al -117.1 kJ) scored worse on the held-out quench runs
than no term at all (table above). Michael rejected both outcomes of rule 1, and the investigation
found the assessment incomplete: a stable ternary compound was missing and the modern
measurements were unused. Rule 2 followed.

## Code provenance

`assessment/score.py` and `assessment/assess.py` were written in this repository on 2026-11-26;
`assessment/fit.py`, `compounds.py` and scripts/sol_slag on 2026-11-27. They call only
Hephaestus. In the session that wrote the 2026-11-27 files, pycalphad's and Thermochimica's
sources were open for separate work, the reference values of pycalphad PR #700. Nothing from
either is in these files.
