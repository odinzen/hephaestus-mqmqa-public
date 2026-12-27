# CaO-FeO-MgO-Al2O3-SiO2 - provenance and limits (v0.1, 2026-11-26)

The five-oxide slag under iron saturation: one MQMQA liquid over Ca, Fe2+, Mg, Al and Si on O,
with every solid of its edges and faces. Built by `build_dat.py` from `liquid.py` and `solids.py`,
which assemble what the other builders ship and fit nothing themselves. Private only.

## One set of oxide pairs

Michael, 2026-11-26, asked whether to build the file on one set of oxide pairs and refit the
shipped higher-order terms on them: "Yes, one set" (after "Yes? I don't know" and a plain
explanation). So every edge here is the edge its own assessment ships, and the four-oxide
CaO-FeO-MgO-SiO2 and three-oxide CaO-Al2O3-SiO2 files were moved onto the same edges:

| Edge | Source | What changed for the other files |
|---|---|---|
| CaO-SiO2 | data/cao-sio2 v0.4 | none |
| FeO-SiO2 | data/feo-sio2, refitted 2026-11-26 after two Bowen & Schairer rows were corrected | FeO-MgO-SiO2, CaO-FeO-MgO-SiO2, CaO-FeO, FeO-Al2O3 and Fe-O rebuilt or refitted on it |
| MgO-SiO2 | data/mgo-sio2 (three-way fit N1) | none |
| FeO-MgO | the FeO-MgO-SiO2 assessment | none |
| CaO-FeO | data/cao-feo (assessed) | CaO-FeO-MgO-SiO2 wrote it ideal before |
| CaO-MgO | data/cao-mgo, new, on Doman et al. 1963 | CaO-FeO-MgO-SiO2 carried an 11.5 kJ term fitted to Bowen's liquidus, which put Doman's eutectic 53 K low |
| CaO-AlO1.5 | data/cao-al2o3 dry v0.2 | CaO-Al2O3-SiO2 v0.3 wrote the v0.1 terms |
| MgO-AlO1.5 | data/mgo-al2o3 | none |
| FeO-AlO1.5 | data/feo-al2o3, liquid refitted 2026-11-26 | none |
| SiO2-AlO1.5 | data/al2o3-sio2 v0.2 | none |

**Chemical groups.** SiO2 is in its own group, the other four together, as in every shipped
silicate file (Michael, on CaO-Al2O3-SiO2: "Yes do it consistently").

## Ternary terms

| Face | Terms | Source |
|---|---|---|
| FeO-MgO-SiO2 | Fe-Si with Mg, Mg-Si with Fe | data/feo-mgo-sio2, shipped values kept |
| CaO-MgO-SiO2 | Ca-Si with Mg 3.2 kJ, Mg-Si with Ca -3.9 kJ | data/cao-feo-mgo-sio2, kept: a refit on the new edges changed the cost by less than the solver noise |
| CaO-Al2O3-SiO2 | +43.0, -129.9, -155.3 kJ | data/cao-al2o3-sio2 v0.4, refitted on the v0.2 edge |
| MgO-Al2O3-SiO2 | Mg-Si with Al -95.2 kJ | new, data/mgo-al2o3-sio2/PROVENANCE.md |
| CaO-MgO-Al2O3 | Ca-Mg with Al -269.7 kJ, Ca-Al with Mg +146.1 kJ, Mg-Al with Ca -39.7 kJ | new, rule 2 of data/cao-mgo-al2o3/assessment/RULE.md, fitted on Sol; data/cao-mgo-al2o3/PROVENANCE.md |
| CaO-FeO-SiO2 | Ca-Fe with Si -197.3 kJ, Ca-Si with Fe +35.3 kJ | data/cao-feo-sio2, since 2026-12-01; limits in data/cao-feo-mgo-sio2/PROVENANCE.md |
| FeO-Al2O3-SiO2, FeO-MgO-Al2O3 | none | no data on the shelf |
| CaO-FeO-Al2O3 | Ca-Fe with Al -16.0 kJ, Fe-Al with Ca +92.0 kJ | new, rule 2 of data/cao-feo-al2o3/assessment/RULE.md, on Taniguchi et al. 1997 with the face kept in one liquid; data/cao-feo-al2o3/PROVENANCE.md |

## Solids

The rock salt is one phase over lime, wustite, periclase and the AL2_3O defect species, with the
interactions of the binary files that assessed them and none between Ca and Al. The spinel is
one phase over MgAl2O4, FeAl2O4, Al8/3O4 and Mg4O4. Corundum carries FeO. Olivine, the two
pyroxenes, the calcium silicates, calcium aluminates, mullite, anorthite, cordierite,
sapphirine, Ca3MgAl4O10 (34.5 J below Ca3Al2O6 + MgAl2O4, data/cao-mgo-al2o3), melilite,
merwinite and monticellite (Robie & Hemingway, data/cao-feo-mgo-sio2/ca_mg_silicates.py, since
2026-12-01; merwinite's limit in data/cao-feo-mgo-sio2/PROVENANCE_combined.md), cristobalite and
iron (fcc and liquid) complete the set. Where two builders carry the
same end member, `solids.py` asserts they agree to the last digit.

Melilite (since 2026-12-26, MELILITE_RULE.md) is one solid solution of gehlenite (from
data/cao-al2o3-sio2) and akermanite (Robie & Hemingway), each end member unchanged, so every
three-oxide face keeps its result. Its two Redlich-Kister terms, L0 = 12.08 kJ and L1 = -11.98 kJ
per mole of formula unit with no temperature dependence, are fitted to the solution enthalpies of
Charlu, Newton & Kleppa 1981 (Table 2, `charlu_1981_melilite.csv`, `melilite.py`; weighted RMS
0.49). Results in MELILITE_RESULT.md: it takes 3 of the 232 two-liquid points at 1673 K out of
the split.

## Checks

- `tests/test_slag5_liquid.py`: every binary edge, the FeO-MgO-SiO2 and CaO-Al2O3-SiO2 faces and a
  CaO-FeO-MgO-SiO2 interior point equal the shipped files within 0.001 J (13 pass). A liquid built
  with SiO2 in the other group fails all three face checks by 460-1530 J.
- `tests/test_slag5_solids.py`: the fifteen compounds equal the shipped CaO-Al2O3-SiO2 and
  CaO-FeO-MgO-SiO2 files, and the rock salt, spinel and corundum equal the CaO-MgO, MgO-Al2O3,
  FeO-Al2O3 and CaO-FeO files on their species (22 pass). A swapped species mapping is caught
  (23 kJ).

## Held-out results of the faces assessed here

| Face | Held out | Result |
|---|---|---|
| MgO-Al2O3-SiO2 | Keith & Schairer quench runs, 10 melts | liquidus RMS 10 K, first crystal 6 of 9 |
| CaO-MgO-Al2O3 | Rankin & Merwin quench runs, 53 compositions | liquidus RMS 18.8 K, first solid 29 of 49 (pass mark 30 K and 29 of 49) |
| CaO-MgO edge | Doman liquidus, 3 points | -27, +12, +8 K |
| FeO-Al2O3 edge | five left-out liquidus points | RMS 8.0 K |

CaO-Al2O3-SiO2, FeO-SiO2 and FeO-MgO-SiO2 use all their data in the fit, so they have no
held-out set. The blind test against the Slag Atlas and the sealed papers has not been run: it
needs predictions frozen and the collector process of validation/literature/RULES.md.

## Predictions with no data (`predict_fe_ternaries.py`, `predictions/`)

On a grid of tenths of the cations, every oxide present (36 points each, all solved).
Regenerated 2026-12-01: the files written on 2026-11-29 predate that day's FeO-SiO2 and FeO(l)
changes (the 2026-11-29 file gives the new values), and the CaO-FeO-SiO2 terms and Ca-Mg silicates
of 2026-12-01 do not reach these faces. CaO-FeO-Al2O3 regenerated 2026-12-02 with its two terms; the file without
them (commit 194d8eb) had the lowest liquidus at 1029 C (C3A) and rock salt first at 20 points. The terms
move single grid points by up to 145 K, raising the liquidus where Fe and Al are both high and lowering it
toward lime. No liquidus data for this face are on the shelf to say which is closer.

| Face | Primary fields on the grid | Lowest liquidus on the grid |
|---|---|---|
| FeO-Al2O3-SiO2 | spinel 20, mullite 8, cristobalite 6, corundum 2 | 1386 C at x_Fe 0.5, x_Al 0.1, x_Si 0.4 (spinel) |
| FeO-MgO-Al2O3 | rock salt 23, spinel 13 | 1671 C at x_Fe 0.6, x_Mg 0.1, x_Al 0.3 (spinel) |
| CaO-FeO-Al2O3 | rock salt 15, spinel 12, C3A 5, CA2 2, one point each corundum, CA | 1172 C at x_Ca 0.3, x_Fe 0.3, x_Al 0.4 (spinel) |

Near fayalite the model keeps olivine first to 1.5% alumina in the cations (1196 C) and turns to
spinel by 2% (1196 C; 1332 C at 5%), so the fayalite field lies below the grid's first alumina row.

## Limits

- **Fe-cordierite** (Fe2Al4Si5O18), with a small primary field in FeO-Al2O3-SiO2, is not in the
  file: no assessed data are on the shelf.
- **Ca12Al14O33** is absent from the shipped file (dry slags only, data/cao-al2o3-sio2/PROVENANCE.md).
  `build_dat.build(air=True)` adds it for runs made in air, as the CaO-MgO-Al2O3 fit does.
- **Fe2+ only.** The liquid carries no ferric iron; Fe-O (data/fe-o) does, and the two FeO
  liquids differ (data/fe-o/PROVENANCE.md, design note).
- **Spinel and cordierite calorimetry disagree** with Charlu et al. 1975
  (data/mgo-al2o3-sio2/PROVENANCE.md).
- **The interior is a prediction.** No quaternary or quinary term is fitted.

## Code provenance

`liquid.py`, `solids.py`, `build_dat.py` and `predict_fe_ternaries.py` were written in this
repository on 2026-11-26. No other implementation's source was opened while writing them. `melilite.py`
and the melilite blocks of `solids.py` were written here on 2026-12-25, likewise with no other
implementation's source open (checked against the session transcript).

## Not shipped (2026-11-29)

A check before publishing solved one equilibrium in every shipped database. In this file a basic
melt (cation fractions Ca 0.2, Fe 0.25, Mg 0.2, Al 0.2, Si 0.2) at 1873 K splits into two liquids,
which no measurement supports; with the three CaO-MgO-Al2O3 terms set to zero it stays one liquid.
The terms passed the CaO-MgO-Al2O3 checks on their own (no stable split from 1800 to 2400 K on that
face), but with iron and silica present they drive the five-oxide liquid apart. One equilibrium also
takes one to two minutes here. Michael decided to keep the file out of the calculator and the Library
until CaO-MgO-Al2O3 is refitted under a rule that forbids a liquid split inside the five-oxide slag.

### The split traced to CaO-FeO-SiO2 (2026-11-30)

`data/slag5/split.py` measures it: the liquid alone on a 1/20 grid of cation
fractions at 1873 K, each point's height above the lower convex hull of the liquid's own Gibbs
energy. Outside the silica-rich corner (SiO2 at most half the cations), 279 of 9911 points lie more
than 1 J above the hull with the CaO-MgO-Al2O3 terms and 356 without them. The largest height,
298 J at Ca 0.5, Fe 0.3, Si 0.2, sits on the CaO-FeO-SiO2 face and is the same in both. The terms
do not cause the split. They move the edge of a two-liquid region that is already in the liquid,
the one CaO-FeO-MgO-SiO2 lists as a known limit (no CaO-FeO-SiO2 ternary term), onto the test melt.
Along that melt's tie-line the liquid without the terms lies 117 J above the chord as well.
A CaO-MgO-Al2O3 refit cannot remove it; a CaO-FeO-SiO2 term comes first. (Recounted after
split.py took the lowest of three nearby solves per point: 279, unchanged.)

### CaO-FeO-SiO2 terms in (2026-12-01)

With the CaO-FeO-SiO2 terms of data/cao-feo-sio2 the count at 1873 K drops from 279 to 25, all on
the CaO-MgO-SiO2 face with no iron (largest 102 J at Ca 0.3, Mg 0.5, Si 0.2), a split of that
face's own liquid that was hidden behind the larger one. The file stays out of the calculator and
the Library until that face and the CaO-MgO-Al2O3 terms pass the same check.

### The split at 1673 K, liquid against every solid (2026-12-01)

The 1/20 lattice at 1673 K (data/slag5/split.py) has 934 of 9911 basic points above the hull,
largest 537 J at Ca 0.25, Mg 0.55, Al 0.15, Si 0.05. A full equilibrium with every solid at each
of the 934 points (before the Ca-Mg silicates were added) gives two liquids at 529 of them. All
529 contain Ca and Al, none is Al-free, and at 331 the two liquids differ most in Al: an
aluminate-rich melt against an iron- or silica-rich one. The 2026-11-29 test melt (Ca 0.2, Fe 0.25,
Mg 0.2, Al 0.2, Si 0.2), one liquid at 1873 K since the CaO-FeO-SiO2 terms, is two liquids at
1673 K, before those terms too, and with the CaO-MgO-Al2O3 terms set to zero as well.

On the faces at 1673 K (liquid alone, basic points above the hull):

| Face | Shipped terms | CaO-MgO-Al2O3 terms at zero |
|---|---|---|
| CaO-FeO-Al2O3 (no ternary term) | 30, largest 78 J | 30, 78 J |
| CaO-MgO-Al2O3 | 33, largest 523 J | 20, 78 J |
| CaO-Al2O3-SiO2 | 18, largest 327 J | 18, 327 J |
| CaO-FeO-SiO2 | 2, largest 36 J (CaO-SiO2 edge) | 2 |
| FeO-Al2O3-SiO2 | 0 | 0 |

The 78 J sits on the CaO-Al2O3 edge (Ca 0.8, far below its liquidus) and inside CaO-FeO-Al2O3 at
Ca 0.45-0.5, Fe 0.35-0.4, Al 0.15. The CaO-Al2O3-SiO2 split lies under its solids: in the shipped
CaO-Al2O3-SiO2 file none of its split points is two liquids in a full equilibrium at 1673 or
1773 K. So besides the CaO-MgO-Al2O3 refit already needed, the CaO-FeO-Al2O3 face carries a split of
its own (closed on 2026-12-02, below). Setting the CaO-MgO-Al2O3 terms to zero does not
help: the whole lattice then has 967 basic points above the hull at 1673 K (against 934), largest
966 J at Ca 0.5, Mg 0.1, Al 0.15, Si 0.25, inside CaO-MgO-Al2O3-SiO2 with no iron, where the
CaO-Al2O3-SiO2 face's own split reaches in.

### CaO-FeO-Al2O3 terms in (2026-12-02)

With Ca-Fe with Al -16 kJ and Fe-Al with Ca +92 kJ (data/cao-feo-al2o3) the 1673 K lattice has 576 points
above the hull (from 934). Solved with every solid, 232 are two liquids, against 527 in the file without
the terms (same day, same script; 529 before the Ca-Mg silicates). Four more points did not solve at 1673 K
(no phase combination found); two solve as two liquids at 1673.5 K and all four are two liquids in the
file without the terms. No two-liquid point without SiO2 is left (71 before, 17 of them on this face and
54 in CaO-FeO-MgO-Al2O3). The remaining split belongs to the silicate side. Of the 232, 151 hold all five
oxides, 48 have no MgO and 33 no FeO. The file stays out of the calculator and the Library.

The Ca-Mg silicates added on 2026-12-01 crystallize the CaO-MgO-SiO2 face's split points at
1673 K (solved in the four-oxide file: merwinite, monticellite and periclase where 11 of them held
21-75% liquid before); at 1873 K those points keep their assemblages.
