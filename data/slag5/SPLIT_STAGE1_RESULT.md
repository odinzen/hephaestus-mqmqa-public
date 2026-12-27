# Five-oxide split, stage 1 result (2026-12-20)

Stage 1 of SPLIT_RULE.md (MgO-Al2O3-SiO2 terms) found no term set that fits the face and keeps the
CaO-MgO-Al2O3-SiO2 liquid from splitting. Under the rule nothing ships from stage 1, and the file
keeps today's term (Mg-Si with Al, -95.2 kJ). Michael stopped the search on 2026-12-20 ("Stop and
write up") partway through the three-term candidates.

## What was searched

| Terms | Candidates | Fitted within 30 K | Checked for splits | Split-free |
|---|---|---|---|---|
| one | 90 | 8 | 42 (in cost order, before the 30 K amendment) | 1, misses 203 K |
| two | 2700 | 384 | 384 | none |
| three | 1500 of 27000 fitted when stopped | not reached | none | |

The 30 K line is the amendment of 2026-12-19 (SPLIT_RULE.md). Split checks are on the iron-free part
of the 1/20 lattice at 1673 and 1873 K. Log: stage1.jsonl and tradeoff.jsonl beside split_refit.py's
log directory (scratch, not in the repo).

## The conflict

The fit to the face's invariants (Keith & Schairer X, N, W) needs the Mg-Si with Al term near
-100 to -120 kJ. Every candidate that carries it splits the CaO-bearing liquid at 1673 K. The
Mg-Al with Si term alone at -140 or -150 kJ removes the split, but then the invariants are missed
by about 200 K, and adding only -20 kJ of Mg-Si with Al brings a split back:

| Mg-Si with Al | Mg-Al with Si | Invariant miss (RMS) | Split points, 1673 / 1873 K |
|---|---|---|---|
| -95.2 kJ (shipped) | 0 | 1.7 K | 33 / 2 |
| -100 kJ (best fit) | 0 | 1.7 K | 34 / 2 |
| 0 | -140 kJ | 203 K | 0 / 0 |
| 0 | -150 kJ | 208 K | 0 / 0 |
| -20 kJ | -140 kJ | 193 K | at least 1 / not checked |
| -20 kJ | -150 kJ | 199 K | at least 1 / not checked |

The returning split points sit near Ca 0.3, Mg 0.25, Al 0.15 to 0.2, Si 0.25 to 0.3 (cation
fractions). Rows marked "at least" stopped at the first confirmed split.

So the term size the face needs is not the problem the search can fix. What splits the liquid is
how the model carries the Mg-Si with Al term into melts that contain CaO. In the shipped files
SiO2 is its own chemical group and CaO sits in the same group as MgO and Al2O3, and that grouping
sets how the term spreads into the four-oxide melt.

## Stage 2 cannot pass as written

Stage 2 (CaO-FeO-SiO2) checks condition S on the whole lattice. The 33 iron-free split points above
are untouched by any CaO-FeO-SiO2 term (those terms vanish without iron), so stage 2 would fail
however its terms are set. Running it needs its condition limited to the iron-bearing points, which
is a rule change.

## Options

1. Change how the Mg-Si with Al term reaches CaO-bearing melts: a different interpolation for the
   MgO-Al2O3-SiO2 subsystem (the engine can read FactSage-style interpolation overrides on the
   refused-models branch, not merged), or a different grouping for Al2O3. Needs a new written rule.
   The grouping change would move every alumina face already assessed (CaO-Al2O3-SiO2,
   CaO-MgO-Al2O3, CaO-FeO-Al2O3) and reopen them; the override touches only this face's terms.
2. Add a CaO-MgO-Al2O3-SiO2 term that offsets the split. Needs four-oxide liquidus data, and any
   data fitted leaves the pool the Slag Atlas round can test.
3. Run stage 2 alone with condition S limited to iron-bearing points (rule change), so the
   iron-rich split family (88 of the 232 points in the shipped file) is fixed while option 1 is
   worked out.
4. Open the blind round with the split region declared: predictions at points where the file
   splits are reported as such and scored separately. Weakest, since the split is a model defect
   the round would then measure.
