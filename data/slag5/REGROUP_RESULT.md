# Regrouping AlO1.5, result (2026-12-21)

Both groupings of REGROUP_RULE.md failed at step 2, on the first face refitted (MgO-Al2O3-SiO2).
Nothing ships. The five-oxide file and CaO-Al2O3-SiO2.dat are unchanged, and AlO1.5 stays with the
basic oxides.

## Steps reached

| Step | GA, AlO1.5 alone | GS, AlO1.5 with SiO2 |
|---|---|---|
| 0, engine against pycalphad (limit 1e-6) | 8e-16 | 7e-16 |
| 1, today's terms, iron-free split points 1673 / 1873 K | 47 / 114 | run not finished when this was written |
| 2, MgO-Al2O3-SiO2 refitted | failed | failed |

Today's file has 33 / 2 split points in step 1's check. Step 0 used 40 random quadruplet
distributions per grouping (20 at each of two temperatures) and compared the excess energy.

Step 1 for GA, today's terms with nothing refitted: MgO-Al2O3-SiO2 quench runs 112 K and 4 of 9;
CaO-MgO-Al2O3 held out 144 K and 27 of 49; CaO-Al2O3-SiO2 cost 1152.9 and 55 of 84;
CaO-FeO-Al2O3 above the hull at 112 interior points at 1673 K.

## Step 2, MgO-Al2O3-SiO2

One term, chosen and fitted on the invariants X, N and W by the face's own scan
(assess.py, bounds -250 to +50 kJ), then scored on the quench runs.

| | G0 (shipped) | GA | GS |
|---|---|---|---|
| No term, quench runs | 170 K | 236 K | 284 K |
| Best term, Mg-Si with Al | -95.2 kJ | -116.7 kJ | -239.1 kJ |
| Cost | 1.85 | 172.0 | 226.4 |
| Quench runs, held out (mark 30 K) | 10 K | 87 K | 104 K |
| First crystal (mark 6 of 9) | 6 | 4 | 4 |

Checks. The same scan under G0 returns the shipped term (-95157.7 J, cost 1.853). Sweeps of the
best term over -250 to +50 kJ (GA) and -400 to -100 kJ (GS) found no lower minimum. The face's rule
allows one term, so two-term fits were not tried under GA or GS.

The measurements on this face favour the shipped grouping by a wide margin, so the grouping is
unlikely to be the cause of the split.

## Diagnostic outside the rule: melilite

The iron-free split points lie near melilite, the gehlenite-akermanite solid solution. The file has
only the two end members. A scratch copy was given 19 fixed compositions between them, with ideal
mixing of one coupled unit per formula and nothing fitted, and the 232 two-liquid points of the
shipped file at 1673 K were solved again.

| | Shipped | With ideal melilite |
|---|---|---|
| Iron-free points with two liquids | 33 | 21 |
| Iron-bearing points with two liquids | 199 | 199 |

Melilite is a real phase that the file lacks, and it removes 12 points, but it does not cure the
split. Only points that split before were solved again.

The splits are shallow. The liquid's height above its hull at the 232 points has a median of 83 J
per mole of cations (largest 270) where there is no iron, and 37 J (largest 254) where there is.
For the 21 iron-free points left with melilite the median is 59 J.

## What is left to try

SPLIT_RULE.md stage 1 moved only the MgO-Al2O3-SiO2 terms and held CaO-Al2O3-SiO2 and
CaO-MgO-Al2O3 fixed. Of the 144 split points where a Ca-Si liquid meets a Mg-Al liquid, 105 remain
with the CaO-Al2O3-SiO2 terms off, 105 with the CaO-MgO-Al2O3 terms off and 26 with the
MgO-Al2O3-SiO2 term off. All three faces feed the split, so a joint refit of the three, each still
held to its own data and pass mark, has not been ruled out. It would need its own rule.

The trial grouping setting (environment variable HEPH_AL_GROUP read by data/slag5/liquid.py and
data/cao-al2o3-sio2/build_dat.py) was taken out on 2026-12-26 on Michael's word, since neither grouping
passed; to rerun the trial, put it back as the 2026-12-19 runs had it.
