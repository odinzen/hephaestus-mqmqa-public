# Can Alders et al. (2025) test the reciprocal weight?

No. The sealed Alders values stay sealed and are not scored.

The paper prints the Na,Mg//Cl,I liquid parameters but not three readings that a
reimplementation has to choose (listed in ASSUMPTIONS.md). Those choices move every point
inside the square by far more than the weight does, so no printed value can tell 0.5 from 1.0.
A target would count only if the weight gap exceeded 2(h + r + a), where h is the printing
precision, r the rounding spread and a the spread over the unprinted readings.

## Table 8 invariants (pure solids, T in K)

| Row | Reading | w = 0.5 | w = 1.0 | Weight gap |
|---|---|---|---|---|
| 1 | primary | 628.70 | 630.62 | 1.92 |
| 1 | Eq 37 half | 684.79 | 686.12 | 1.33 |
| 1 | Eqs 15-16 first | 716.27 | 717.21 | 0.95 |
| 1 | anion chi second | 638.01 | 640.40 | 2.39 |
| 2 | primary | 566.47 | 569.78 | 3.31 |
| 2 | Eq 37 half | 644.54 | 646.81 | 2.27 |
| 2 | Eqs 15-16 first | 686.18 | 687.67 | 1.49 |
| 2 | anion chi second | 576.41 | 579.85 | 3.44 |
| 4 | primary | 540.86 | 545.46 | 4.60 |
| 4 | Eq 37 half | 635.44 | 638.24 | 2.80 |
| 4 | Eqs 15-16 first | 682.22 | 683.95 | 1.74 |
| 4 | anion chi second | 549.02 | 553.48 | 4.46 |
| 5 | primary | 546.43 | 550.69 | 4.26 |
| 5 | Eq 37 half | 636.90 | 639.56 | 2.66 |
| 5 | Eqs 15-16 first | 682.26 | 683.91 | 1.65 |
| 5 | anion chi second | 555.55 | 559.73 | 4.18 |

The readings spread each invariant over 88 to 141 K (a), against weight gaps of 1 to 5 K.
A resolving gap would need to exceed roughly 180 to 290 K. The weight always raises the
invariant, but the unknown reading offset is forty times larger, so the sign cannot be used
either. Picking the reading from the sealed values would fit the test to its own answer.

## Liquidus sections

The same holds on the NaCl-MgI2 and NaI-MgCl2 sections (probe.py, probe_variants.py). The
largest weight gap is 9.9 K (NaI-MgCl2 at 0.40, where the primary phase changes with the
weight), while the readings move the liquidus there by
20 to 190 K. The binary edges cannot fix the readings because the three choices act only
where both cations and both anions are present.

## What would make it testable

The FactSage files or the authors' statement of Eq 37 and Eqs 15-16 as applied. Without them
Alders stays a sealed record only.

The Table 8 rows with the printed solid solutions (`probe_invariants.py --solutions`) did not
finish in a day and were stopped on 1 December. On the sections the solutions moved the
liquidus by 10 K at most, which cannot close a gap of 180 K or more, so the result stands
without them.

Scripts: probe.py (liquidus), probe_variants.py (sections under each reading),
probe_invariants.py (Table 8 rows; `--variants`, `--solutions`).
