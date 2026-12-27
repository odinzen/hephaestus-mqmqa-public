# Regrouping AlO1.5: the rule, written 2026-12-21 before any fit

Approved by Michael the same day ("Approve the rule"), before any fit was run.
Outcome, 2026-12-21: both groupings failed step 2, nothing ships (REGROUP_RESULT.md).

## Why

SPLIT_STAGE1_RESULT.md: no MgO-Al2O3-SiO2 term set both fits the face's invariants and keeps the
CaO-MgO-Al2O3-SiO2 liquid from splitting. The term the face needs (Mg-Si with Al, about -100 kJ)
splits the CaO-bearing liquid wherever it is carried in. How a term is carried into larger melts is
set by the chemical groups. Today SiO2 is one group and CaO, FeO, MgO and AlO1.5 the other, so
AlO1.5 is interpolated as a basic oxide alongside CaO.

The interpolation override route was dropped on 2026-12-21. pycalphad 0.11.2 refuses an override
line in the layout the engine reads ("Unknown extrapolation type 1"). The engine's layout was
inferred from files, with no published description, and the project's writers refuse such phases.
Groups are standard in the file format, and the engine's group interpolation is checked against
pycalphad (tests/test_chemical_groups.py).

## Groupings, fixed now

- G0 (shipped): {SiO2}, {CaO, FeO, MgO, AlO1.5}.
- GA: {SiO2}, {AlO1.5}, {CaO, FeO, MgO}. AlO1.5 is its own group. In a basic-oxide-silica pair
  it goes with neither side; in a pair of AlO1.5 with a basic oxide, the other basic oxides go with
  the basic oxide.
- GS: {SiO2, AlO1.5}, {CaO, FeO, MgO}. AlO1.5 goes with silica.

GA is tried first. GS is tried only if GA fails a step below. The order is fixed now so that the
choice is not made on results. If GA passes, GS is not run.

## What changes, and what does not

Groups enter only when three or more cations are present, so the binaries are unchanged. Faces
without AlO1.5 are unchanged: CaO-MgO-SiO2, CaO-FeO-SiO2, FeO-MgO-SiO2, CaO-FeO-MgO, and the
CaO-FeO-MgO-SiO2 file. The four assessed alumina faces are refitted, each under its own existing
rule, unchanged apart from the grouping:

| Face | Rule | Fitted | Pass mark (its own) |
|---|---|---|---|
| MgO-Al2O3-SiO2 | mgo-al2o3-sio2/assessment/RULE.md (SPLIT_RULE.md stage 1's invariant cost, without condition S) | invariants X, N, W | held-out quench runs RMS <= 30 K, first crystal >= 6 of 9 |
| CaO-MgO-Al2O3 | cao-mgo-al2o3/assessment/RULE.md, rule 2 | de Aza, Lee et al., invariants | held-out Rankin & Merwin RMS <= 30 K, first solid >= 29 of 49 |
| CaO-Al2O3-SiO2 | cao-al2o3-sio2/assessment/assess.py --fit, as v0.4 | Rankin & Wright, Kay & Taylor, Zaitsev | no held-out set; cost <= 461.0 (v0.4's 459.0 + 2) and primary phase right >= 63 of 84 |
| CaO-FeO-Al2O3 | cao-feo-al2o3/assessment/RULE.md, rule 2 | Taniguchi | its own no-split condition at 1673 and 1773 K |

The unassessed alumina faces (FeO-MgO-Al2O3, FeO-Al2O3-SiO2) carry no terms and are reported as
predictions.

## Steps (per grouping, in order; a failed step ends the grouping)

0. Before anything else, a code check. The five-oxide liquid under the grouping, written by the
   builder, gives the same Gibbs energy in the engine and in pycalphad at 20 random compositions
   and two temperatures, within 1e-6 relative. A failure stops the work and goes to Michael as an
   engine finding.
1. Prediction, not a fit. Today's terms under the new grouping: each face's scores and the
   iron-free split count at 1673 and 1873 K, reported.
2. Iron-free faces. Refit MgO-Al2O3-SiO2, then CaO-MgO-Al2O3, then CaO-Al2O3-SiO2. Each must meet its
   own pass mark. The iron-free split count after MgO-Al2O3-SiO2 alone is reported, not a mark,
   because the other two faces' terms were fitted under the old grouping at that point.
3. The pre-check, a mark. Condition S (SPLIT_RULE.md, the same definition) on the iron-free 1/20
   lattice at 1673 and 1873 K, with the three refitted faces in place. If it fails, the grouping
   fails and CaO-FeO-Al2O3 is not touched.
4. CaO-FeO-Al2O3, refitted by its rule 2.
5. SPLIT_RULE.md stage 2 (CaO-FeO-SiO2), as written there, with condition S on the whole lattice
   and the regrouped faces in place.

If neither grouping reaches the end, nothing ships, and the result goes to Michael with each
grouping's furthest step and its split counts.

## Reported either way

For each grouping that runs: every face's fitted cost, terms and held-out scores, before and after.
Split counts at each step. Round 1's predictions recomputed, to show the faces without AlO1.5 are
unchanged.

## Shipping

The grouping is set in one place, data/slag5/liquid.py, and read by every fit tool and builder that
writes an AlO1.5-bearing liquid. tests/test_fit_tools_match_shipped.py extends to it. On a pass:
- the five-oxide file (private) takes the grouping and the refitted terms;
- CaO-Al2O3-SiO2.dat, a shipped public file, takes them too, so there is one set of terms. That
  release goes to the public repository only when Michael says.

Nothing is committed until Michael says. The blind round is then predicted on that commit.
