# Five-oxide split: the rule, written 2026-12-16 before any fit

Approved by Michael the same day ("Approve the rule"), before any fit was run.

## Why

At 1673 K, with every solid, 232 points of the basic 1/20 lattice (SiO2 at most half the cations)
hold two liquids, and 4 more do not solve (split_full.py). No measurement shows two liquids in
basic slags of these oxides. The split is in the four- and five-oxide interior. No face splits on
its own at those points, and every split point holds CaO, Al2O3 and SiO2 with MgO, FeO or both.

Two families, traced by setting one face's terms to zero and re-solving the 232 points
(split_by_face.py, `--at`):

| Terms at zero | Still two liquids (of 232) | Ca-Si liquid against Mg-Al liquid (144) | Fe-rich liquid against Ca-Si liquid (88) |
|---|---|---|---|
| none | 232 | 144 | 88 |
| MgO-Al2O3-SiO2, Mg-Si with Al -95.2 kJ | 112 | 26 | 86 |
| CaO-FeO-SiO2, Ca-Fe with Si -197.3, Ca-Si with Fe +35.3 kJ | 145 | 96 | 49 |
| CaO-Al2O3-SiO2 | 195 | 105 | 90 |
| CaO-MgO-Al2O3 | 218 | 105 | 113 |
| CaO-FeO-Al2O3, CaO-MgO-SiO2, FeO-MgO-SiO2 | 228-232 | 140-144 | 87-89 |
| every ternary term | 843 two-liquid points on the whole lattice (not only the 232) | | |

So the terms are needed (without any, the split nearly quadruples), but two faces' terms were chosen
on the face alone and carry the split into the interior. The MgO-Al2O3-SiO2 term was fitted to three
invariants near cordierite, on the silica-rich side. The CaO-FeO-SiO2 pair fits Elliott's curves
(RMS 0.097 in ln a) but its 54 points not fitted went from RMS 0.486 to 1.284.

## The condition every refit must meet

Condition S: in the five-oxide file with every solid, at 1673 and 1873 K, no point of the basic 1/20
lattice holds two oxide liquids (each at least 1e-6 mol of atoms per mol). A point counts as split
only if it is split at T and at T +- 0.5 K (solver noise). A point that does not solve at all three
temperatures counts as split. A point one lattice step from a binary edge that itself splits by
more than 1 J at that temperature is reported and not counted (that split belongs to the binary,
as rule 2 of data/cao-feo-al2o3 counts it).

## Stage 1: MgO-Al2O3-SiO2

- Data and cost as data/mgo-al2o3-sio2/assessment/RULE.md: invariants X, N and W (Keith & Schairer
  1952), sigma 10 K, sapphirine's entropy re-derived at each trial. Prior 0 +- 50 kJ per term.
- Terms: Mg-Si with Al, Al-Si with Mg, Mg-Al with Si (Poschmann r = 1, temperature-independent).
- Search: each term on a 10 kJ grid from -150 to +150 kJ. First every single term, then every pair
  (full product grid), then all three only if no pair meets condition S. During the search,
  condition S is checked on the iron-free part of the lattice. The fewest terms that meet it, at the
  lowest cost, are taken, then one more term at a time, kept only if the lowest passing cost drops
  by more than 2. The best point is refined by 2 kJ steps with condition S still enforced.
  Condition S is checked on candidates in order of cost, so the first that meets it is the lowest
  passing cost; this changes how long the search takes, not what it selects.
- Pass mark, fixed now: on the held-out quench runs (never fitted), liquidus RMS at or below 30 K
  and the first crystal right at 6 or more of 9. Today: 10 K, 6 of 9. Binaries alone: 170 K, 7 of 9.
- Amendment, 2026-12-19, approved by Michael ("Amend and continue") after the single-term results
  were known: a candidate whose RMS miss on the three fitted invariants exceeds 30 K is not checked
  for condition S and cannot be selected. Why: the search took the fewest terms first, and the
  first single term to meet condition S (Mg-Al with Si at -140 kJ) misses X, N and W by 195, 213
  and 200 K, so it would have been selected, failed the pass mark and ended stage 1 before any pair
  was tried. Every single term that fits the invariants within 30 K (Mg-Si with Al, -80 to -150 kJ)
  splits. The held-out quench runs were not looked at in making this change.
- Stopped 2026-12-20 by Michael ("Stop and write up") with no candidate meeting condition S within
  30 K: every single and pair term set that fits the invariants within 30 K splits, and the
  three-term set had 1500 of 27000 candidates fitted. Nothing ships from stage 1. Result and
  trade-off in SPLIT_STAGE1_RESULT.md.

## Stage 2: CaO-FeO-SiO2

- Data and cost as data/cao-feo-sio2/assessment/RULE.md: Elliott 1955 Fig. 4, the 73 fitted points,
  sigma 0.10 in ln a, one free offset. Prior 0 +- 50 kJ per term.
- Terms: Ca-Fe with Si, Ca-Si with Fe, Fe-Si with Ca, searched as in stage 1 on a 10 kJ grid from
  -250 to +100 kJ, with stage 1's terms in place and condition S on the whole lattice.
- Pass marks, fixed now: the face's own condition (rule 4 there: no face point with SiO2 at most
  half more than 1 J above the liquid's hull at 1773 and 1873 K) still met, and RMS on the 73
  fitted points at or below 0.15 in ln a. Today: 0.097. No term: 0.212.
- Reported, not marks: RMS on the 54 points not fitted, and Bowen, Schairer & Posnjak 1933 through
  round 1 (not blind).

## What is reported either way

Each stage's cost, terms and held-out scores before and after. The whole-lattice split count at
1673 and 1873 K after each stage. The four unsolved points of today's file. The held-out results
of the faces not refitted, which cannot change because they share no term (CaO-MgO-Al2O3 Rankin &
Merwin 18.8 K, 29 of 49; CaO-FeO-Al2O3 Taniguchi). Recomputed to confirm.

## Shipping

If a stage finds no term set that meets condition S and its pass mark, nothing ships. The result
goes to Michael with the trade-off measured (the best face cost that meets S, and the fewest split
points at the face's own best cost). Otherwise the terms go into data/slag5/liquid.py TERNARY_NEW
(stage 1) and data/cao-feo-mgo-sio2/build_dat.py (stage 2, shared with the four-oxide file, which
is rebuilt and its tests rerun). Nothing is committed until Michael says. The blind round is then
predicted on that commit.
