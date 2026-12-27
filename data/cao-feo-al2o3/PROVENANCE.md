# CaO-FeO-Al2O3 liquid at iron saturation: data and two ternary terms (2026-12-02)

Two terms ship in the five-oxide liquid (data/slag5/liquid.py TERNARY_NEW), Ca-Fe with Al -16 kJ and
Fe-Al with Ca +92 kJ, chosen under rule 2 of `assessment/RULE.md` from Taniguchi et al.'s FeO activities
with the face kept in one liquid. Rule 1, fitted to Eissa et al., failed its pass mark and is kept below as
the record. This file records the data, how they were put on one reference, and both fits.

## Data

| Source | What | File |
|---|---|---|
| Eissa, El-Fawakhry, Tayor, El-Faramawy, Ahmed, ISIJ Int. 36 (1996) 512-516, doi 10.2355/isijinternational.36.512 | Table 1, the nine TiO2-free rows: a(FeO) of FeO-CaO-Al2O3 melts, 1450 C, iron crucibles, CO2/H2/Ar; FeO 71-86, Al2O3 9.7-18 mol% | `eissa_1996_table1.csv`, read from a page render (the text layer drops digits) |
| Taniguchi, Morita, Sano, ISIJ Int. 37 (1997) 956-961, doi 10.2355/isijinternational.37.956 | Table 5 sample 401 (40 CaO, 60 Al2O3 mass%, gamma(FeO) 1.75, 1723 K) and Fig. 4's three SiO2-free points (48.2 CaO, 51.8 Al2O3 mass%, 1673 K), Cu-Fe alloy equilibration | `taniguchi_1997.csv`, the figure by `digitize.py` |

DOIs and author lists checked against Crossref on 2026-12-02. "Tayor" is spelled so on the paper and on
Crossref. Eissa's Al2O3 is each group's average final analysis, not a per-sample value (his p. 513).

Fig. 4 was digitized from a 600 dpi render. The frame's four sides and five tick marks were located in the scan
(turned about 0.7 degrees), an affine map was fitted to them (largest residual 0.0002 on either axis), and the
filled circles were found as blobs that survive an erosion removing lines and open markers. Readings: N(FeO)
0.0123, 0.0377, 0.0494 at a(FeO) 0.0420, 0.1207, 0.1675 (gamma 3.2-3.4). A reading by eye of the same
circles gave 0.046, 0.12, 0.168; the first circle sits on a drawn line, so its a(FeO) is the least certain.

## One reference

Every activity is put on the iron oxide melt saturated with solid iron in the shipped Fe-O assessment
(data/fe-o), which the model's FeO(l) stands for (data/cao-feo and data/cao-feo-sio2 found it 0.0085 and
0.012 in ln a from Larson & Chipman's and Elliott's iron-saturated FetO).

- **Eissa.** His CO2/H2 ratios through data/gas (water-gas shift included, `phase_diagram.mu_o_of_atmosphere`)
  against solid iron + oxide melt of data/fe-o give a(FeO) 0.392, 0.496 and 0.594 at 1723 K for his printed
  0.4, 0.5 and 0.6. The computed values are fitted. This is an independent check of his conversion, since it
  shares no data with his.
- **Taniguchi.** His gamma(FeO) refers to stoichiometric FeO(l) through his Eq. (10), dG = -256000 + 53.6 T J
  for Fe(l) + 1/2 O2 = FeO(l). The iron-saturated melt of data/fe-o has -157.8 kJ at 1673 K and -155.2 kJ at
  1723 K against his -166.3 and -163.6, so on the common reference his activities are 0.54-0.55 of the
  printed ones. His CO-CO2 equation (5) differs from data/gas by 0.8 kJ (0.05 in log pO2), which cancels at
  1673 K, where his iron activities were calibrated at the same gas through chromite formation (his Eq. (3)).
  That chromite energy cannot be checked here, and at 1723 K his iron activity is extrapolated (Eq. (16)),
  so his absolute level is taken as uncertain by about 0.6 in ln a.

## Rule 1 (`assessment/fit.py --select`, rule written first)

The five-oxide file without this face's terms (`--score`):

| | Eissa RMS ln a (mean) | Taniguchi, ln a calc - meas | Face split, interior points > 1 J |
|---|---|---|---|
| no term | 0.490 (+0.467) | -1.43 to -1.75 | 27 at 1673 K, largest 78 J at Ca 0.45 Fe 0.40 Al 0.15; none at 1773 K |
| rule's selection: Ca-Al with Fe -275.9 kJ | 0.123 (+0.106) | -5.2 to -6.6 | 10 at 1673 K (277 J), 3 at 1773 K (56 J) |

The model's FeO activity is too high in Eissa's iron-rich melts and too low, by a factor 4 to 6, in
Taniguchi's calcium aluminate melts with a little FeO. Eissa's points alone choose a term five times its
prior that lowers a(FeO) everywhere, by a factor of several hundred in the aluminate melts, and that widens
the split. It fails the pass mark on both counts and is not shipped.

**Diagnostic, outside the rule (`--joint`):** Taniguchi's points fitted too, at sigma 0.6.

| Terms (Ca-Fe with Al, Ca-Al with Fe, Fe-Al with Ca), kJ | Eissa RMS | Taniguchi | Face split at 1673 K |
|---|---|---|---|
| all three from zero: +62.0, -168.9, +232.2 | 0.217 | -0.67 to -1.69 | 1 interior point, 8.4 J |
| one at a time, as the rule adds them: +76.5, +250.8, -98.8 | 0.353 | +0.68 to +1.20 | 114 points, up to 7.6 kJ |

Two term sets of 100-250 kJ, far apart, fit the same 13 points about as poorly. The data do not fix three
terms, and no set found meets both papers. Neither is used.

## Rule 2 (`assessment/fit.py --rule2`, rule written first)

Taniguchi's four points fitted at sigma 0.6, Eissa's nine reported; every trial must keep the face in one
liquid at 1673 and 1773 K (RULE.md rule 2, item 3). The search ran each term on a 10 kJ grid over +-100 kJ
(every trial in `assessment/rule2_grid.csv`):

| Step | Best term set meeting the condition, kJ | Cost |
|---|---|---|
| no term (fails the condition) | | 13.03 |
| one term | Ca-Fe with Al -20 | 13.64 |
| + Fe-Al with Ca, kept | -20, +90 | 2.18 |
| + Ca-Al with Fe, not kept (drop under 2) | -40, +80, +20 | 1.91 |
| refined by 2 kJ, shipped | Ca-Fe with Al -16, Fe-Al with Ca +92 | 2.09 |

| | Eissa RMS ln a (mean) | Taniguchi, ln a calc - meas | Face split, interior points > 1 J |
|---|---|---|---|
| no term | 0.490 (+0.467) | -1.43 to -1.75 | 27 at 1673 K (78 J), none at 1773 K |
| shipped | 0.464 (+0.442) | -0.19 to -0.34 | 1 at 1673 K (11.7 J at Ca 0.75 Fe 0.05 Al 0.20, beside the CaO-AlO1.5 edge's own split, counted to that binary), none at 1773 K |

A single term cannot both close the split and raise a(FeO) in calcium aluminate. Ca-Fe with Al negative closes
it and Fe-Al with Ca positive lifts Taniguchi's points by a factor of 3.3 to 4.1 without reopening it. The +92 kJ
is under two prior widths and does not touch either edge. Eissa's iron-rich melts stay 0.23-0.63 high in
ln a, the CaO-richest most, as before any term. The rebuilt file itself reproduces these numbers (checked on
the shipped .dat, not a fit.py trial).

Five-oxide lattice at 1673 K, 1/20 steps, every point where the liquid alone splits solved again with every
solid (data/slag5/PROVENANCE.md):

| | Liquid-alone split points | Two liquids with every solid | Of these with no SiO2 |
|---|---|---|---|
| without the terms (commit 194d8eb) | 934 | 527 | 71 (17 on this face) |
| with them | 576 | 232, and 4 the solver could not reach (two liquids at 1673.5 K or in the old file) | 0 |

The face's liquidus prediction (data/slag5/predictions) moves by up to 145 K at single grid points and its
lowest liquidus from 1029 C to 1172 C; there are no liquidus data for this face to judge either. Taniguchi's
1723 K melt (sample 401) is CA plus 42% liquid in the file with or without the terms, a matter of the
CaO-Al2O3 edge (data/cao-al2o3), so the model's a(FeO) there is that of the liquid held homogeneous.

## Why rule 1 failed

The two papers ask for opposite things. Eissa's melts need gamma(FeO) 0.6-0.8, a(FeO) below the model's, and
Taniguchi's need gamma 1.0-1.9 on the common reference, a(FeO) four to six times above the model's. Rule 1
fitted only Eissa, so its term drove the aluminate side the wrong way.

The FeO-AlO1.5 edge is not the cause. Its three liquid terms (data/feo-al2o3), refitted with both papers'
points added and the edge's own liquidus and invariants kept, moved by under 0.5 kJ (-12.35, +15.00, -22.69 kJ
against the shipped -12.41, +15.15, -23.09) and left both papers where they were. An earlier draft of this
file blamed the edge's hercynite; that had the direction backwards, since a spinel too stable against a fitted
liquidus calls for a more stable liquid and a lower a(FeO), not a higher one.

Eissa's level is in doubt on two counts. His 79/3/18 and 76/6/18 melts carry 24 wt% Al2O3, and Fischer &
Hoffmann's FeO-Al2O3 liquidus is 1600 C at 23.6 wt%, so at 1450 C, three percent CaO away from that edge, they
would hold hercynite; in a full equilibrium the five-oxide file puts 13-17% and 24-26% spinel in them (without and with the
terms). His Al2O3 is each
group's average analysis, which suspended spinel would raise. And neither binary shows a negative deviation
on the FeO side (data/cao-feo finds CaO-FeO near ideal), while his CaO-richest points carry the largest one.
Taniguchi's gamma of 1 or more in calcium aluminate is the direction the basicity argues for.

## Open

- Eissa's level: a second iron-rich data set (a(FeO) in FeO-CaO-Al2O3 at iron saturation with phase
  analysis) would show whether his gamma below 1 or the model is wrong there.
- Taniguchi's chromite calibration: find the source of his Eq. (3) to put his points on the common reference.
- Still sealed or unopened for the five-oxide slag: Zhao, Jak and Hayes 1999 (MMTB 30B, 597) and Jang's 2016
  thesis (UQ, doi 10.14264/uql.2016.1042), every melt with SiO2.

Repro: `python digitize.py PATH_TO_TANIGUCHI.pdf`; `python assessment/fit.py --score | --select | --rule2 | --joint`.
