# CaO-FeO-Al2O3: the rule, written 2026-12-02 before any fit

Why: the face has no ternary term and no data were on the shelf (data/slag5/PROVENANCE.md). At 1673 K
its liquid alone splits at 27 interior points of the 1/20 lattice, largest 78 J per mole of cations at
Ca 0.45, Fe 0.40, Al 0.15, and in the five-oxide file with every solid the split survives as two
liquids, one iron-rich and one aluminate-rich (2026-12-01).

Data, all at iron saturation or against metal, read on 2026-12-02 (Michael's downloads):

- Eissa et al. 1996 (ISIJ Int. 36, 512), Table 1, the nine rows with no TiO2 (liquid FeO-CaO-Al2O3 at
  1450 C in iron crucibles under CO2/H2/Ar, FeO 71-86 mol%, Al2O3 9.7-18 mol%)
  (`eissa_1996_table1.csv`).
- Taniguchi, Morita and Sano 1997 (ISIJ Int. 37, 956): Table 5 sample 401 (40 CaO, 60 Al2O3 mass%,
  dilute FeO, 1723 K) and the three SiO2-free points of Fig. 4 (48.2 CaO, 51.8 Al2O3 mass%, 1673 K),
  digitized by `digitize.py` (`taniguchi_1997.csv`).
- Not used for this face: Zhao, Jak and Hayes 1999 and Jang's 2016 thesis (every melt holds SiO2; left
  unopened as later tests of the five-oxide slag); Taniguchi's Table 4 (every melt holds SiO2).

One reference for every activity, the iron oxide melt saturated with solid iron in the shipped Fe-O
assessment (data/fe-o), which the model's FeO(l) stands for (data/cao-feo and data/cao-feo-sio2 found it
0.01 in ln a from Larson & Chipman's and Elliott's iron-saturated FetO):

- Eissa's activities follow from his gas ratios through data/gas and data/fe-o: 0.392, 0.496 and 0.594
  for CO2/H2 0.263, 0.320 and 0.370, against his printed 0.4, 0.5 and 0.6. The computed values are used.
- Taniguchi's are tied to his Eq. (10) for stoichiometric FeO(l), 8.5 kJ more stable than the
  iron-saturated melt of data/fe-o at 1673-1723 K, so on that reference they are 0.55 of the printed
  values. At 1673 K his iron activities are calibrated through chromite formation (his Eq. (3)), which
  this repository cannot check, and at 1723 K they are extrapolated (his Eq. (16)). Their absolute level
  is uncertain by about 0.6 in ln a.

1. Prediction first (`fit.py --score`, the shipped five-oxide file, no term): Eissa RMS 0.490 in ln a,
   mean +0.467 (the model's FeO activity too high, most where CaO is highest); Taniguchi -1.43 to -1.75
   on the iron-saturated reference (too low, by a factor 4 to 6), -2.02 to -2.37 against the printed values.
2. Fitted: Eissa's nine points, ln a(FeO) of the liquid minus ln a measured, sigma 0.10, no offset.
   Taniguchi's four are reported on both readings, not fitted, for the reason above.
3. Terms: the three of the face, Ca-Fe with Al, Ca-Al with Fe and Fe-Al with Ca (Poschmann r = 1,
   temperature-independent), prior 0 +- 50 kJ each. Added one at a time, the best first; a term is kept
   only if it lowers the cost (half the sum of squared residuals plus the priors) by more than 2.
4. Pass mark, fixed now. With the selected terms, no interior point of the face (every cation at least
   0.05) lies more than 1 J per mole of cations above the liquid's lower convex hull on a 1/20 lattice
   at 1673 and 1773 K (split.py, `--face=CA,FE,AL`). The CaO-AlO1.5 edge point (Ca 0.8, 78 J at
   1673 K) belongs to that binary and is reported. Reported, not a pass mark: Taniguchi's points, and
   the five-oxide lattice at 1673 K with every solid (how many points are two liquids, 529 before).
5. Shipped: the selected terms in data/slag5/liquid.py TERNARY_NEW, the only file with this face. If the
   face stays split, or Taniguchi's points move the wrong way by more than their 0.6 uncertainty, the
   result goes to Michael unshipped.

# Rule 2, written 2026-12-02 before any fit under it

Rule 1 failed (PROVENANCE.md). Eissa's nine points chose Ca-Al with Fe at -276 kJ, which lowered
a(FeO) in Taniguchi's melts a further factor of 30-100 and split the face at both temperatures. Rule 1
stays above as the record. Three findings, all made before this rule, set the new one.

- Eissa's absolute level is in doubt. His 79/3/18 and 76/6/18 melts carry 24 wt% Al2O3, and Fischer &
  Hoffmann's FeO-Al2O3 liquidus (data/feo-al2o3) is 1600 C at 23.6 wt%, so near the FeO-Al2O3 edge at
  1450 C they would hold hercynite (the model puts 13% and 24% spinel in them); his Al2O3 is each group's
  average analysis, which a suspended spinel would raise. His activities also need gamma(FeO) 0.6-0.8,
  a negative deviation that neither binary shows on the FeO side (data/cao-feo, CaO-FeO near ideal) and
  that his own CaO-rich points carry most. Taniguchi's gamma of 1.0-1.9 (common reference) in calcium aluminate is the
  direction the binaries and the basicity argue for.
- Refitting the FeO-AlO1.5 edge with its own liquidus kept moves neither paper (no leverage).
- One term at a time over -60 to +60 kJ (scratch scan, reported in PROVENANCE.md): Ca-Fe with Al
  negative closes the face split at 1673 K except one point, Ca 0.75 Fe 0.05 Al 0.20 (10-13 J), and
  leaves Eissa unchanged; Fe-Al with Ca positive raises Taniguchi's a(FeO) without opening the split;
  Ca-Al with Fe raises Taniguchi when positive but splits the face.

The point left over sits one lattice step from the CaO-AlO1.5 edge, whose own liquid splits at Ca 0.75-0.85
(78 J at Ca 0.80, 1673 K) with or without any ternary term. That edge belongs to data/cao-al2o3 and lies
in the lime field at 1673 K, so the split is metastable there. This rule counts it to the binary.

1. Fitted: Taniguchi's four points, ln a(FeO) of the liquid minus ln a on the iron-saturated reference,
   sigma 0.6 each (his absolute level, as rule 1 states). Eissa's nine are reported, not fitted.
2. Terms: the same three, prior 0 +- 50 kJ each. Cost: half the sum of squared residuals plus the
   priors.
3. Condition every term set must meet (rule 1's pass mark, now a constraint on the fit): no interior
   point of the face (every cation at least 0.05) more than 1 J above the liquid's lower hull on the 1/20
   lattice at 1673 and 1773 K, except interior points with Fe 0.05 next to a CaO-AlO1.5 edge point that
   itself splits by more than 1 J at that temperature, which are reported.
4. Search: each term on a 10 kJ grid from -100 to +100 kJ (two prior widths). The fewest terms that meet
   the condition, at their lowest cost on the grid, then one more term at a time, kept only if the lowest
   passing cost drops by more than 2. With two or three terms the grid is the full product; the best
   point is then refined by 2 kJ steps around it, condition still enforced.
5. Reported, not marks: Eissa (RMS and mean), each Taniguchi point, the edge points, and the five-oxide
   lattice at 1673 K with every solid (two-liquid points, 529 before).
6. If no grid point meets the condition, or the selected terms leave Taniguchi further from his values
   than with no term, nothing ships and the result goes to Michael. Otherwise the terms go into
   data/slag5/liquid.py TERNARY_NEW and the file is rebuilt; nothing is committed until Michael says.
