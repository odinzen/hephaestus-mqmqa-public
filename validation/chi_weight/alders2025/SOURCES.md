# Chi-weight check, second case: source

Sealed 2026-11-30. This file holds no FactSage result values; they are sealed in
`factsage_published.json` outside the repository (hash in `SEALED_HASHES.txt`). Inputs and
target conditions are in `conditions.json`.

## Paper

D.C. Alders, B.A.S. Rooijakkers, R.J.M. Konings, A.L. Smith, Experimental Investigation and
Thermodynamic Modeling Assessment of the NaCl-NaI-MgCl2-MgI2 Quaternary System, J. Phys. Chem. C
129 (2025) 2726-2738. https://doi.org/10.1021/acs.jpcc.4c07788 (CC BY 4.0)

Read from Michael's literature store, not modified:

- `juno/literature/_cross-cutting/methods/Alders_etal_2025_JPCC129_2726_NaCl-NaI-MgCl2-MgI2_assessment.pdf`
  (SHA-256 c2993bb334a3a5f2137e38f6c755674748f31d161125488eddd78e482edb4575)
- `juno/literature/_cross-cutting/methods/Alders_etal_2025_JPCC129_2726_NaCl-NaI-MgCl2-MgI2_supporting_information.pdf`
  (SHA-256 ba122ae4d93dcc35de5918b060568c7fd5b62ae5dcd6b67f525322aecd2d55cd). The supporting
  information holds experimental DSC tables and one XRD refinement only.

No other implementation's source and no web source was opened.

## Transcription

Table 2 (pure phases, printed rotated), Table 3 (coordination numbers), Eqs. 1-23 and Tables 4-8
were transcribed from page images rendered at 200 to 500 dpi and compared with the PDF text layer,
which drops minus signs and scrambles subscripts. Signs, subscripts and superscripts come from the
images. Numbers are kept as printed strings. The eight coordination-number rows satisfy the
charge-neutrality relation (Eq. 3). The Cp coefficients of Na6MgCl8 equal 6 NaCl + MgCl2 as the
text says; those of Na2Mg3Cl8 equal 3 NaCl + 2 MgCl2, which does not match the formula. They are
kept as printed and flagged.

## What a recomputation needs that is not printed

- The coordination numbers of the reciprocal NaMg/ClI quadruplet (absent from Table 3, no rule
  given), and the chi definition when both anions are present (only the binary Eq. 10 is printed).
  The task assumes the post-2011 definition.
- The composition variables of the reciprocal terms (Eqs. 15, 16) and of the ternary term (Eq. 17),
  and whether the superscript 0 in Eqs. 15 and 16 means a constant. Units of all excess terms.
- The relations from Pelton et al. 2001 (MQM Part IV) for quadruplet Gibbs energies and mass balance.
- The solid-solution models: sublattices, which ions each solution dissolves inside the reciprocal
  system, whether the terminal solutions on each edge are one phase or two, and end-member Gibbs
  energies of components dissolved in a foreign lattice. Only the excess terms (Eqs. 21-23) are
  printed. Phase names are inconsistent between tables, figures and captions, and the paper
  contradicts itself on NaCl-NaI solid solubility.
- The FactSage version (8.2 in the text, 7.2 in the reference list), the pressure, and the Cp form
  (Eq. 2 prints dT^2, the Table 2 header prints dT).

No gas phase appears in the paper.

## Targets

44 targets: 27 tabulated (16 from Tables 4-7, 7 from Table 8, 4 corner labels of Figure 15) and 17
digitized liquidus temperatures from Figures 11 (NaCl-MgI2, 9 points) and 13 (NaI-MgCl2, 8 points).
24 are in the reciprocal interior (the Table 8 invariants and all digitized points); 20 are binary
or unary controls. 18 are computable from printed data alone: the unary melting points, the
NaCl-MgCl2 invariants, and the NaCl-NaI eutectic if its solid model is read as described. All
interior targets and the NaI-MgI2 and MgCl2-MgI2 eutectics need an assumption about a solid
solution. Digitized points were read from the embedded figure rasters at fixed section compositions,
with axes calibrated on the tick marks (about 1 K per pixel); read uncertainty 2 to 3 K per point.

## Sealed file schema

`factsage_published.json` is an object with key `entries`, a list of objects:

- `id` (string), `source` (string), `digitized` (boolean), `T_K` (string as printed when tabulated,
  number when digitized).
- Tabulated eutectic rows and Table 8 rows add `composition` (string, or list of two strings for
  Table 8) and `composition_basis` (string).
- Digitized rows add `x_MgI2` (Figure 11) or `x_MgCl2` (Figure 13) as a number and
  `read_uncertainty_K` (number).

No entry carries a `unit` key: every value is printed in kelvin.
