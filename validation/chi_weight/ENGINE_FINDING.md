# The engine's mixed-anion quadruplet energies

Found while building the chi-weight case, investigated 30 November 2026 after the unsealing,
fixed 1 December 2026 on Michael's go (last section).

## What is wrong

In an MQMQA liquid each quadruplet carries a standard Gibbs energy built from the pure ones.
For a quadruplet with one cation and two anions, A2/XY, MQM Part IV Eq. 35 weights the two pure
quadruplets by the anions' coordination numbers. The engine weights them by the cation's
(`mqmqa_reference_energy` in src/mqmqa.c, with `Ztab` filled from the cation's Z in
src/equil.c). The two agree whenever the cation has the same coordination number with both
anions. They differ when it does not.

In Lambotte and Chartrand's Na-Si-F-O liquid, Na has Z = 6 with F and Z = 3 with O. One mole of
the Na2/FO quadruplet holds Na 0.5, F 1/6 and O 1/6. Part IV's energy is that of the pure
liquids mixed at exactly this composition. The engine's is the energy of the pure liquids mixed
at Na 0.5, F 1/4 and O 1/8, a different composition, so its reference energy is not consistent
with the quadruplet's own mass balance. The result is 33 kJ too low per mole of Na2/FO at
1300 K (32.0 kJ at 900 K, 34.6 kJ at 1800 K). The reciprocal quadruplet NaSi/FO is 132 kJ low
for the same reason. Si has Z = 6 with both anions, so Si2/FO agrees exactly.

Quadruplets with two cations and one anion use the cations' numbers in both Part IV (Eq. 33) and
the engine, so liquids with a single anion are not affected.

## Evidence

- `standard_energy_form.py` computes the difference between the two weightings from the printed
  coordination numbers. It equals what `check_energy.py` measures on the engine itself (-32.0,
  -33.0, -34.6 kJ at 900, 1300, 1800 K). Take that difference off and the engine equals Part IV
  to 7e-16 over 240 random mixtures. Nothing else in the energy differs (excess, chi variables,
  the weight, the entropy).
- With Part IV's weighting, the liquid reproduces the FactSage values Lambotte and Chartrand
  publish (RESULTS.md, 18 of 19 interior targets within the print, the tabulated ones within
  0.05 K). With the engine's weighting, the solves converged for only four interior targets and
  missed them by 23 to 355 K.
- On the Na2O-NaF join, which the paper models as ideal, Part IV puts the liquid 6 to 7.5 kJ
  below the mixture of the pure liquids at 1300 K and the engine 53 to 86 kJ below.
  Thermochimica, run as a black box on the same file, gives 4.5 to 5.5 kJ. pycalphad, run as a
  black box, gives the engine's numbers.

## What it touches

No database Hephaestus ships has an MQMQA liquid with two anions. A scan of every .dat, .tdb
and .utdb in the repository found 71 single-anion MQMQA phases and one with two anions (this
case file). Nothing shipped changes. The error appears only when a user loads a reciprocal salt
or oxide-fluoride file (two or more anions) whose cations change coordination number between
anions, as Na does between fluoride and oxide here.

The pycalphad comparison tests (`tests/test_reference_energy_vs_pycalphad.py` and the others)
cannot catch it, since pycalphad gives the same numbers. They are translation checks.

## What a fix would involve (as put to Michael)

The reference energy would weight each quadruplet's pure-quadruplet energies by Part IV
Eqs. 33, 35 and 37, cation numbers for cation-mixed quadruplets and anion numbers for
anion-mixed ones. The reciprocal quadruplet follows Eq. 37 as printed. This check found that
FactSage adds that term in full, not at half. Single-anion liquids would not move (to rounding).
Two-anion liquids would move, away from pycalphad and toward FactSage. The pycalphad tests would
need a stated exclusion for two-anion liquids, and a FactSage-checked reciprocal case (this one)
would become the guard.

## The fix (1 December 2026)

`mqmqa_reference_z` (src/mqmqa.c) gives the reference energy's table the Part IV weight of each
pair in each quadruplet, and all four places that build the table call it (src/equil.c,
src/vis3d.c, python/mqmqa/equilibrium.py, web/calc_core.js). With one anion it returns the
cation's Z exactly, as before, so single-anion liquids are unchanged bit for bit. Checks:

- `check_energy.py` on the fixed engine: all nine quadruplets equal Part IV to 1.2e-10 J, random
  mixtures to 9e-16 relative (before, Na2/FO and NaSi/FO were 33 and 132 kJ off).
- `tests/test_reference_energy_part_iv.py`: two-anion quadruplets against Eqs. 33, 35, 37 at
  900, 1300, 1800 K, and single-anion tables equal to the cation's Z exactly. Given the old
  weighting it fails on Na2/FO (-33042 J) and NaSi/FO (-131882 J).
- Full suite: 1133 passed, 1 skipped, 9 expected failures (33 min).
- The browser engine (web/hephaestus.js rebuilt) builds the same table as Python on this case,
  to 0.
- `engine_after_fix.py` (post hoc, `engine_after_fix.json`): every interior target now solves
  on the engine at both weights and equals the paper model's result within 0.0005 K and 2.5e-7
  in mole fraction (before, 4 of 21 solved, missing by 23 to 355 K). The engine still cannot
  load Eqs. 21 and 22 from a file. Those two terms are added from outside, as before. (Since 1 December
  it can: RECIPROCAL_TERMS.md.)

Engine results now differ from pycalphad for two-anion liquids whose cations change
coordination between anions. The repository's pycalphad tests have no such liquid and all pass.
