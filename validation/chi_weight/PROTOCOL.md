# The reciprocal chi weight in equilibrium: protocol

Written and committed before any prediction is made. Changes after unsealing are listed at the
end with their date and reason; nothing above that list changes.

## The question

In a reciprocal MQMQA liquid (two or more ions on each sublattice), the chi variables of a
G-code excess term also count the quadruplets that pair the fixed ion with another ion of its
sublattice. Lambotte and Chartrand (J. Chem. Thermodyn. 43 (2011) 1678, Eq. A.9) weight them
0.5; pycalphad weights them 1.0. Hephaestus does either (`mqmqa.set_chi_convention`, default
"published", 0.5). The energy at each weight is already checked term by term
(`tests/test_reciprocal_chi_vs_pycalphad.py`). What is not checked is which weight reproduces
equilibria that FactSage calculated. This folder does that, and nothing else.

## Two separate checks

1. **Weight check.** FactSage values that Lambotte and Chartrand publish for the
   Na2O-SiO2-NaF-SiF4 system, recomputed by Hephaestus from the printed parameters at both
   weights. It is a check at the precision of the paper's print, not at machine precision.
2. **Solver check** (`solver_check.py`). At the 0.5 weight, `gem` equilibria on the same file
   against a direct minimization of the total Gibbs energy (`direct_min.py`, scipy SLSQP from
   many random starts over liquid quadruplet amounts in two copies and compound amounts, nothing
   shared with gem but the phase energies). This is a machine-precision check of the solver, and
   says nothing about the weight. (Changed 30 November, before unsealing: the first run failed
   every point on the direct side's own imprecision. SLSQP meets the element balance only to
   about 1e-10 mol, worth 1e-4 J, and two liquid copies could not hold the three liquids gem
   found. The direct minimum is now moved exactly onto the balance and given as many liquid
   copies as the phase rule allows, and gem's tangent plane is checked against every liquid
   composition and every compound by its own minimization, the condition for a global minimum.
   gem passes when it is not above the direct minimum by more than 1e-6 J per mole of atoms and
   nothing lies below its plane by more than 1e-6 J per mole of atoms.)

## The sealed envelope (weight check)

1. A separate reader, which writes no engine code and runs nothing, reads the paper and writes
   `conditions.json` (the printed parameters and the targets, no values) and `SOURCES.md` here,
   and the published values to `factsage_published.json` in a folder outside the repository
   (`SEALED_DIR`). Only its SHA-256 is committed (`SEALED_HASHES.txt`).
2. The session that builds the case file and predicts does not open the paper or the sealed
   file before step 5.
3. `build_case.py` writes the case file (uTDB) from `conditions.json`; `check_case.py` checks
   it against the transcription.
4. `predict.py` computes every target at both weights and the precision bar of each (below),
   and writes `predictions.json`. It is committed with `compare.py` before unsealing.
5. On Michael's go the sealed file is copied in, its hash checked, and `compare.py` runs once.

## The model and the readings (fixed 29 November 2026, before any full prediction run)

Found while building the case, before any prediction:

- **Two of the paper's liquid terms are of kinds the engine cannot hold**: Eq. 21 (a reciprocal
  Delta g_NaSi/FO expanded in quadruplet fractions, MQM Part IV Eq. 49) and Eq. 22 (the effect of
  F on the Na-Si-O term, Part IV Eq. 46, last term). The engine refuses both kinds in a file.
- **The engine's liquid energy differs from MQM Part IV inside the square**
  (`check_energy.py`). The excess terms, the chi variables and their weight agree with an
  independent implementation written from the papers (`paper_energy.py`) to 1e-15, at both
  weights. The standard energies of the Na2/FO and NaSi/FO quadruplets do not: the engine (and
  pycalphad, which gives the same numbers, run as a black box) builds them from pair energies
  weighted by the cation's coordination number, where Part IV Eqs. 35 and 37 weight Na2/FO by the
  anions'. Na has 6 in NaF and 3 in Na2O, so the engine's Na2/FO quadruplet is 33 kJ/mol low at
  1300 K and its energy belongs to another composition (F 1/4 instead of the 1/6 its own mass
  balance gives). On the Na2O-NaF join, which the paper models as ideal, the engine's liquid lies
  53 to 86 kJ below the mechanical mixture of the pure liquids at 1300 K; Part IV gives 6 to 7.5
  kJ, and Thermochimica (run as a black box on the same file) 4.5 to 5.5 kJ. Where no F-O quadruplet is present (the
  Na2O-SiO2 and NaF-SiF4 edges) the two energies agree to 7e-16.

So the weight is tested on the paper's model, not on the engine:

- **Liquid**: `paper_energy.py` (MQM Part IV with Lambotte and Chartrand's Appendix A and Eqs. 18,
  20, 21, 22), solved at fixed composition by `liquid.py` (Newton steps with exact
  complex-step derivatives). Solids: Table 1 through the case file (`check_case.py`).
- **Z_O of NaSi/FO** is taken from Eq. 6. The printed set (2, 7.9204, 12.4375, 2.1630) misses the
  paper's own neutrality condition by 1.9e-5, which leaves no liquid holding all four ions; Z_O
  alone can meet it within its printed digit (2.163044).
- **R = 8.31451** (the SGTE value). The paper does not state R; its effect is below 0.01 K.
- **Eq. 37 of Part IV** adds Delta g deg_AB/XY to the reciprocal quadruplet in full, while its
  Eq. 36 and Eq. 38 imply half. Both readings are computed ("printed", the primary, and "half").
  The two move interior results by about as much as the weight does, so the four combinations
  (weight 0.5 or 1.0, reading printed or half) are scored together (below).
- **Gas** is left out (condensed phases only), as Fig. 17 states; L16 and L26-L29 need gas data
  the paper does not print and are reported as not computed.
- **Targets** are solved as saturation equations (`predict.py`): melting of a pure phase or a
  congruent compound; edge eutectics and peritectics (the solids taking part read from gem on
  the printed file, where the engine's energy is the paper's); a section's eutectic as the point
  where the liquid on the section is saturated with both solids (the Alkemade saddle); the
  ternary eutectic where three solids saturate one liquid; the liquidus at a composition as the
  first saturation met on cooling from a temperature where the liquid is stable against every
  solid (above their printed ranges the solids' Cp is held constant, Table 1 footnote a, which
  can make a solid more stable than the liquid again far above its melting point; those are
  passed over and noted). Enthalpies of fusion from G - T dG/dT of both sides at the computed
  melting point. Every interior result is checked for a solid not named that would
  precipitate first and, at the printed parameters, for a liquid that would split.
- **Also computed, not scored**: the engine as shipped (its own liquid energy plus Eqs. 21 and
  22 from `paper_energy.py`) at both weights, to show what Hephaestus itself predicts.

## The precision bar (fixed before any prediction)

For each target:

- `h`, the print precision of the published value: half a unit of its last printed digit
  (an integer kelvin gives 0.5 K, a mole fraction printed to 0.01 gives 0.005), or the stated
  read uncertainty of a digitized value.
- `r`, the effect of the rounding of the printed parameters: every printed parameter of the
  liquid, the compounds and the gas that enter the target is moved independently, uniformly
  within half a unit of its last printed digit, 20 times (fixed seed); `r` is the largest change
  of the prediction from the unperturbed one, at the 0.5 weight. The same 20 draws are run at
  1.0 and the larger of the two `r` is used. (Written as 40 before any run; reduced to 20 on
  29 November, before any full run, for run time.) The draws are made for the "printed" reading
  and the same `r` is used for "half".
- `gap`, the difference between the 0.5 and 1.0 predictions from the unperturbed file.

A target **resolves the weight** when `gap > 2 (h + r)`: the two predictions, each widened by
`h + r`, then do not overlap. Every other target is **non-discriminating** and is reported with
its numbers but is not counted as evidence for either weight. Targets outside the reciprocal
interior (a liquid holding only one cation or one anion) have `gap = 0` by construction and are
controls: they test the case file and the solver, not the weight.

A perturbed run that fails is not counted. A target with fewer than 30 of its 40 perturbed runs
is reported but not scored.

The liquid minimization accepts only a converged result (gradient below 0.1 J/mol in every
direction the element balance leaves free) and is restarted otherwise; at the printed
parameters each interior result is also checked from 8 random starts for a second minimum.
(Added 29 November after a first full run showed unconverged solves producing false jumps of
about 23 K between draws; that run is discarded. No published value had been opened.)
The check for a splitting liquid (a 12 x 12 grid over the square) skips grid points that do not
converge and reports how many; a second run was stopped for this, since the grid's SiF4-rich
corners near 1000 K failed and took the target with them. The engine-as-shipped runs (listed,
not scored) accept a converged gradient below 10 J/mol.

## How resolving targets are scored (fixed before unsealing)

For a resolving target, with `d_w` = |prediction at weight w - published value|, under each
reading of Eq. 37 separately:

| Class | Rule |
|---|---|
| 0.5 | `d_0.5 <= h + r` |
| 1.0 | `d_1.0 <= h + r` |
| neither | both larger; the nearer weight is reported, not counted |

A weight is supported by this paper only if, under one reading, most resolving targets class
the same weight and few class "neither". If the readings disagree, the result says so and which
reading the controls favor. Each target's four predictions (weight x reading) are also listed
with their distances, so a target that only one combination matches is visible.

Non-discriminating targets and controls are scored the same way (agree when `d_0.5 <= h + r`)
to show whether the case file reproduces the paper at all. If most controls disagree, the case
file or the transcription is wrong and the weight result does not stand, whatever it shows.

Every target is reported in one class. None is dropped. A target that cannot be computed
(missing data, or the engine refuses) is reported as such with the reason.

## After unsealing

No target, precision rule or class changes. A transcription error found afterwards may be
corrected; the first result stays in the record and the corrected one is reported beside it,
marked post hoc. Changing the engine's default weight is Michael's decision, not this check's.

## Changes after unsealing

(none)
