# CaO-MgO-Al2O3: the rule, written 2026-11-26 after the binary-only prediction and before any fit

Data: Rankin & Merwin 1916 (rankin_merwin_1916.csv; read twice, only agreed values; three
misprinted compositions skipped). Shornikov 2011 tabulates no activities, so no thermochemistry
of the ternary melt is on the shelf. Doman 1963 enters through the CaO-MgO edge only.

1. Prediction from the edges alone (CaO-Al2O3 v0.2 dry, MgO-Al2O3, CaO-MgO), no ternary term:
   reported first (score.py). Result before this rule: liquidus RMS 48 K over the bracketed
   compositions, first solid right at 30 of 50, liquidus at the six invariant compositions 94 K
   above the invariant temperatures on average. The ternary liquid is too unstable.
2. Fitted: the six invariant points only (the model's liquidus at each invariant composition
   against its temperature, sigma 15 K; 20 K for point 6, as printed).
3. Held out, never fitted: every quench run of Tables I-XIII (liquidus brackets and first solid).
4. Terms: one ternary-level enthalpy term, chosen among Ca-Al with Mg, Mg-Al with Ca and Ca-Mg
   with Al by the invariant cost (an exploratory choice among three, said so in the report). A
   second term only if the best single one leaves the invariant RMS above 30 K (2 sigma). Each
   carries a prior of 0 +- 50 kJ, as the CaO-Al2O3-SiO2 terms do.
5. Known limit: Ca12Al14O33 (Rankin & Merwin's 5CaO.3Al2O3) is not in the dry CaO-Al2O3
   assessment; invariant points 2 and 3, where it crystallizes, are fitted for temperature only.

# Rule 2, written 2026-11-27 before any fit on the modern data

Michael rejected both outcomes of rule 1 (no ternary term, or terms that make the held-out runs
worse): "We are not shipping an incomplete assessment that is not the standard we have set." The
investigation that followed (PROVENANCE.md) found the assessment incomplete, not under-fitted: a
stable ternary compound was missing and the modern measurements were unused. Rule 1 stays above
as the record.

Phases. Ca3MgAl4O10 joins the solids (compounds.py), its enthalpy of formation from Ca3Al2O6 +
MgAl2O4 a fitted parameter with prior 0 +- 50 kJ, reaction entropy and heat capacity zero.
Ca12Al14O33 is added for every calculation of a run made in air (de Aza, Majumdar, Rankin &
Merwin), on Coughlin and Bonnickson shifted +21.0 kJ so it melts at 1728 K on the dry edge; that
shift is fixed before this fit and not refitted. Lee et al. sealed Pt capsules, but at 1550-1650 C
Ca12Al14O33 (melting 1455 C) cannot form, so the air file serves them too.

Fitted (deaza_1999.csv, lee_park_jung_2023.csv, each read twice from the page and the text layer,
every value agreed):
1. de Aza Tables III-V: 12 liquids saturated with two solids. Each solid scores the temperature at
   which it first appears in the measured liquid (other solids held out) minus the measured
   temperature, sigma 15 K (the compositions carry 1-4 wt% scatter).
2. Invariant points E1, E2, E3, P2 (Majumdar, quoted by de Aza), P3, P4 and the CaAl4O7-MgAl2O4
   eutectic, and de Aza's point 2 on the MgAl2O4 + CaAl4O7 curve: every named solid the same way,
   sigma the printed uncertainty, at least 10 K. The solids at E1-P2 come from de Aza Fig. 12,
   read twice (mine and an independent reader), agreeing.
3. Lee et al. Table I: six glasses co-saturated with lime and periclase (sample 5 lime only),
   each solid the same way, sigma 15 K.
Parameters: the Ca3MgAl4O10 enthalpy, then the three ternary terms (Ca-Al with Mg, Mg-Al with Ca,
Ca-Mg with Al, prior 0 +- 50 kJ each). The baseline fits the enthalpy alone. A term is kept only if
it lowers the cost by more than 2 (the Akaike penalty for one parameter); terms are added one at a
time, the best first, the enthalpy refitted each time. The model this selects is the one shipped,
whatever the held-out score.

Held out, never fitted: Rankin & Merwin 1916, every quench run and invariant point (score.py, on
the air file), including de Aza's P1, which is Rankin & Merwin's.

Checks reported, not fitted: Lee's MgO in lime and CaO in periclase against the CaO-MgO edge
(Doman); Glushko's Ca3MgAl4O10 at 1960 K; the CaO-Al2O3 eutectics around Ca12Al14O33 (Rankin &
Wright 1668 and 1673 K) after the shift.

Pass mark, fixed now: on the held-out runs, RMS over all compositions (inside the bound = 0) at or
below 30 K and the first solid right at 29 or more of 49, the marks of the edges-alone prediction
(28 K, 29/49) with Ca3MgAl4O10 and Ca12Al14O33 now able to be counted. A miss goes to Michael
unshipped.

Left out, with the reason: Ramakrishna Rao's point 1 (1593 C on the CaAl2O4-MgAl2O4 join),
superseded by de Aza's point 2 in the same place; Hino et al. 1993, whose five lime-crucible melts
total 90-102 wt% and which Lee et al. call contaminated; Ohta & Suito 1996, unopened until Michael
says whether it is the sealed paper. Ca2Mg2Al28O46 and CaMg2Al16O27 (alumina corner, above 1750 C)
stay out: no measurement of their fields is on the shelf (de Aza part II, Goebbels 1995, Iyi 1995
are not), and no fitted or held-out point lies in that corner.
