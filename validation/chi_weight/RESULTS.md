# The reciprocal chi weight in equilibrium: results

Unsealed 30 November 2026, 20:40 UTC, on Michael's go. `compare.py` ran once over
`published/factsage_published.json` (SHA-256 1ecb0d7f...9853, equal to the hash committed on
29 November before any prediction). Full table in `comparison.md`, every number in
`comparison.json`. Nothing in PROTOCOL.md changed after unsealing.

## Answer

The 0.5 weight (Lambotte and Chartrand 2011, Eq. A.9, Hephaestus's default) reproduces the
FactSage equilibria the paper publishes. The 1.0 weight (pycalphad's) does not.

Of the 19 interior targets where the two weights differ by more than twice the precision bar,
18 match 0.5 within the bar and none matches 1.0. One (L22) matches neither. At 1.0 the same
targets miss by 4.6 to 70 K, and the ternary eutectic compositions by up to 0.13 in mole
fraction.

## Weight check (printed reading of MQM Part IV Eq. 37)

| Class | Rows | Targets |
|---|---|---|
| 0.5 | 23 | 18 |
| 1.0 | 0 | 0 |
| neither | 4 | 1 (L22) |
| too close to tell, agrees | 26 | 22 |
| too close to tell, disagrees | 3 | 3 |
| not computed (needs unprinted gas data) | 5 | 5 |

The precision bar is h + r, half the last printed digit (or the figure-reading uncertainty) plus
the largest change over 20 roundings of the printed parameters at each weight. A target
discriminates only when the gap between the weights exceeds 2(h + r).

Interior targets, distance from the published value (K, or mole fraction for x):

| Target | Published | At 0.5 | At 1.0 | Bar |
|---|---|---|---|---|
| L19 T | 1189.3 | +0.04 | +70.39 | 0.10 |
| L19 x | 0.4504 | 0.0000 | -0.1340 | 0.0008 |
| L20 T | 1072.9 | -0.05 | +12.50 | 0.07 |
| L20 x | 0.7075 | 0.0000 | +0.0460 | 0.0001 |
| L21 T | 1052.6 | -0.01 | +23.42 | 0.06 |
| L21 x (NaF, Na2O, SiO2) | 0.1202, 0.3297, 0.5501 | all 0.0000 | -0.0344, -0.0007, +0.0352 | 0.0001 |
| L30 T | 1298.5 | +0.59 | +6.48 | 2.01 |
| L32 T | 1232.8 | -0.06 | +27.84 | 2.09 |
| L33 T | 1238.7 | -0.44 | +41.83 | 2.01 |
| L34 T | 1309.5 | +0.09 | +8.47 | 3.01 |
| L35 T | 1236.9 | +0.24 | +31.70 | 2.09 |
| L36 T | 1190.0 | +0.25 | +65.53 | 2.09 |
| L37 T | 1175.3 | -0.52 | +19.99 | 2.01 |
| L38 T | 1239.5 | -0.04 | +29.49 | 2.09 |
| L39 T | 1217.8 | -0.31 | +42.68 | 2.09 |
| L41 T | 1220.7 | +0.05 | +38.05 | 2.09 |
| L42 T | 1158.3 | +0.37 | +36.62 | 2.07 |
| L43 T | 1101.5 | +0.05 | +4.66 | 2.01 |
| L44 T | 1245.6 | -0.29 | +10.99 | 4.09 |
| L45 T | 1360.9 | +0.02 | -15.36 | 4.01 |
| L46 T | 1501.1 | +0.29 | +16.77 | 4.02 |
| L22 T | 1027.8 | -5.08 | -12.58 | 0.06 |
| L22 x (NaF, Na2O, SiO2) | 0.0685, 0.1987, 0.5801 | +0.009, +0.038, +0.106 | +0.021, +0.026, +0.106 | 0.0001 |

The tabulated targets (L19 to L21, bar about 0.1 K) are reproduced at 0.5 to within 0.05 K and
the fourth decimal of every composition. Interior L31 and L40 do not discriminate and agree at
both weights.

**L22**, the NaF + Na2Si2O5 + SiO2 eutectic, is not reproduced at either weight. The computed
liquid is 0.11 richer in SiO2 than the published one, and at the computed point Na6Si8O19 (a
compound not named in the reaction) is more stable than the three solids, so the computed
invariant is metastable. Both weights miss by about the same composition, so the miss is not a
weight effect. It points at the solid data or at how the paper names this invariant. Not
investigated, and if it is, the result is reported beside this one as post hoc.

## Controls (the edges, where the weight has no effect)

22 edge targets (melting points, edge eutectics and peritectics, enthalpies of fusion) agree
with the paper within its print: temperatures within 0.06 K, enthalpies within 0.04 kJ/mol.
Three edge eutectic compositions miss by one to three units in the fourth decimal (L03 0.1328
against 0.1325, L05 0.2225 against 0.2226, L17 0.2449 against 0.2450) while their temperatures
agree, too small to bear on the case file. The case file reproduces the paper.

## The other reading of Eq. 37

With the reciprocal standard term at half ("half"), 23 of 27 discriminating rows match neither
weight. FactSage, as the paper used it, adds the term in full, as Part IV Eq. 37 is printed.

## Solver check

At the 0.5 weight, gem against a direct minimization of the total Gibbs energy at 8 points:
8 of 8 pass. gem is never above the direct minimum (gem minus direct from -3.61e-05 to 0 J per
mole of atoms, against 1e-6 allowed), and nothing lies below gem's tangent plane by more than
1.08e-10 J per mole of atoms (`solver_check.json`).

## What this does not say about Hephaestus as shipped

The weight was tested on the paper's model (`paper_energy.py`), whose excess terms, chi
variables and weight agree with the engine's to 1e-15 (`check_energy.py`). The engine as shipped
cannot load this paper's liquid. It refuses two of its term kinds (Eqs. 21 and 22), and its
standard energies of the mixed-anion quadruplets differ from Part IV when a cation's
coordination number differs between the two anions (Na 6 in NaF, 3 in Na2O). pycalphad,
run as a black box, gives the same numbers as the engine. Run with Eqs. 21 and 22 added
from outside, the engine converged on only four interior targets and missed them by 23 to
355 K (L32 at 878 K against 1233 K, L44 at 965 K against 1246 K). That is a separate finding for Michael, not part of the
weight result (ENGINE_FINDING.md). No engine code or default changed here.

## Records

- Predictions: `predictions.json`, committed in 0130293 before unsealing (engine at c63cbf8; the
  worktree had uncommitted validation scripts at run time, `files_dirty`, no engine source).
- Provenance: Thermochimica and pycalphad were run as black boxes only. No other implementation's
  source was opened (SOURCES.md).
- A second paper, Alders et al. (2025), was sealed as well and cannot test the weight
  (`alders2025/FEASIBILITY.md`). Its values stay sealed.
