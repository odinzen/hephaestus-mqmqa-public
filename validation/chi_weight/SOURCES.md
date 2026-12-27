# Chi-weight check: source

Sealed 2026-11-29. This file holds no FactSage result values; they are sealed in
`factsage_published.json` outside the repository (hash in `SEALED_HASHES.txt`). Inputs and
target conditions are in `conditions.json`.

## Paper

G. Lambotte, P. Chartrand, Thermodynamic optimization of the (Na2O + SiO2 + NaF + SiF4)
reciprocal system using the Modified Quasichemical Model in the Quadruplet Approximation,
J. Chem. Thermodyn. 43 (2011) 1678-1699. https://doi.org/10.1016/j.jct.2011.05.038

Read from Michael's literature store,
`juno/literature/_cross-cutting/methods/Lambotte_Chartrand_2011_JCT43_1678_Na2O_SiO2_NaF_SiF4_reciprocal_system_MQM_quadruplet_approx.pdf`
(SHA-256 4e329547f61ea31b50a32fb421c974c18f89cea01b052d59263ad2b640f9e32e), not modified. No
other implementation's source and no web source was opened.

## Transcription

Every parameter (Table 1, the coordination numbers in Section 3, Eqs. 18, 20, 21, 22) and the model
equations (Eqs. 1, 5-12, A.1-A.11) were transcribed from page images rendered at 200 to 400 dpi and
compared with the PDF text layer, which drops every minus sign and scrambles subscripts. Signs and
chi subscripts come from the images. The nine coordination-number sets satisfy the charge-neutrality
relation (Eq. 6) and reproduce the printed zeta values (Eq. 12).

The binary excess terms are G-code in the chi variables (Eq. 18 for NaSi/O2, Eq. 20 for NaSi/F2).
The paper defines chi with weight 0.5 on the A2XY and ABXY quadruplets twice: in the main text
(Eq. 9) and in the appendix (Eq. A.9, "also when i = j", with the general form A.11). Eq. 21 (the
NaSi/FO reciprocal term) is written in X_{Na2/F2} and X_{Si2/O2}; Eq. 22 adds a Y_F chi^3 term to
NaSi/O2. Na2/FO and Si2/FO are ideal (Conclusion).

## Not printed

- Gas species data (Fact53; SiF4(g) said to equal NIST-JANAF). Needed by L16, L26 and L27-L29,
  which therefore cannot be computed from the paper alone.
- The relations from [12] (Pelton, Chartrand, Eriksson 2001, MQM Part IV): the definitions of Y_i
  and the pair and ion fractions, the proportionality between unary-quadruplet g° and the
  pure-liquid Gibbs energies, the g° of binary and reciprocal quadruplets in terms of unary g° and
  dg, and the mass balances.
- The meaning of X_{Na2/F2} and X_{Si2/O2} in Eq. 21 beyond the notation (read as quadruplet
  fractions, the paper's own use of X_{ij/k2}).
- The FactSage version, and the gas treatment and pressure for Table 2 and Figures 11-16 (Fig. 17
  is stated as calculated without gas). The conditions of the SiF4 partial pressures (L27-L29) are
  only partly stated.
- Liquid SiF4 in Table 1 starts at 298.15 K, above the SiF4 boiling point the paper reproduces.

## Targets

46 targets: 29 tabulated (22 from Table 2, 7 from the text) and 17 digitized liquidus
temperatures from Figures 11-16. 24 are in the reciprocal interior (L19-L22, L27-L29, L30-L46);
22 are edge or unary controls. 41 are computable from printed data; 5 (L16, L26, L27-L29) need gas
data that are not printed. Digitized points were read from the embedded figure rasters at fixed
section compositions, with axes calibrated on the plot frame and checked against tabulated lines in
the same figures; read uncertainty 2 to 4 K per point.
