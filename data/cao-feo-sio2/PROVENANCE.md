# CaO-FeO-SiO2 liquid ternary terms: provenance (fitted 2026-11-30, shipped 2026-12-01)

The face of the CaO-FeO-MgO-SiO2 and five-oxide liquids. It had no ternary term, and its liquid
split into two liquids in the basic part where nothing measured shows a split (largest 298 J per
mole of cations at Ca 0.5, Fe 0.3, Si 0.2, 1873 K). Assessed by assessment/RULE.md, written before
any fit. The terms live in data/cao-feo-mgo-sio2/build_dat.py (`CFS_TERNARY`, read by
data/slag5/liquid.py) and are in the CaO-FeO-MgO-SiO2 liquid v0.4, its combined file and the
five-oxide file.

## Data

Elliott, JOM 7 (1955) 485, Fig. 4: iso-activity curves of FetO at 1873 K in liquid
FetO-SiO2-(CaO + MgO) at iron saturation, which Elliott smoothed through Taylor and Chipman's
slag-iron measurements (and a few of Winkler and Chipman). PDF in the juno trove,
literature/oxide-slag. `digitize.py` traces the nine solid curves (0.1 to 0.9) into
`elliott_1955_fig4.csv`, 382 points one every 0.02 along each curve. A second reader, working
from the image alone with its own calibration, read every crossing of the curves with
x_SiO2 = 0.1, 0.2 and 0.3 (25 points). All 25 carry the same curve value as the trace and lie
within 0.012 of a trace point, which is the trace's own spacing.

Sealed and not opened: Bowen, Schairer and Posnjak 1933; Allen and Snow 1955; Cheng 2021, Nikolic
2008, Phillips 1958. Left for the ferric-iron step: Hidayat et al. 2012 (two papers) and Phillips
and Muan 1959, run at 1e-5 to 1e-9 atm oxygen or in air. Schairer and Osborn 1950 crystallizes
melilite, which the solids lack.

## Fit (assessment/fit.py)

a(FeO) is the tangent of the liquid's Gibbs energy toward the FeO corner, against pure liquid FeO,
with one common offset for Elliott's FetO reference. 127 points at 0.05 spacing, 73 fitted (every
oxide at least 0.05, SiO2 at most 0.5, CaO at most 0.55), sigma 0.10 in ln a.

| | cost | RMS ln a, fitted | RMS ln a, the 54 not fitted | offset |
|---|---|---|---|---|
| no term (shipped) | 163.29 | 0.212 | 0.486 | -0.036 |
| Ca-Fe with Si alone, -128.2 kJ | 58.21 | | | |
| **selected: Ca-Fe with Si -197274.7 J, Ca-Si with Fe +35261.8 J** | **42.07** | **0.097** | **1.284** | -0.012 |
| all three (Fe-Si with Ca +11.5 kJ) | 41.32, a drop of 0.75, not kept | | | |

The selected pair fits the curves inside the fitted region (each curve's mean within 0.06 in ln a),
but the lime-rich points left out of the fit (CaO 0.6 to 0.76, beyond lime and dicalcium silicate
saturation at 1873 K, where Elliott's curves are extrapolated) move from about 0.7-1.0 too low in
ln a to 1.5-3.2 too low. The Ca-Fe with Si term is four times its prior width.

## The split (data/slag5/split.py, 1/20 lattice of the face, liquid alone)

| | 1573 K | 1673 K | 1773 K | 1873 K |
|---|---|---|---|---|
| shipped, basic points above the hull by > 1 J | 43 (524 J) | 35 (433 J) | 31 (360 J) | 28 (298 J) |
| selected terms | 3 | 2 | 1 | 0 |

With the terms every remaining point lies on a binary edge, which a ternary term cannot touch: the
CaO-SiO2 liquid at Ca 0.8-0.85 (36 to 73 J below 1700 K, several hundred K below its liquidus) and
FeO-SiO2 at 0.5/0.5 at 1573 K, where that binary's own silica gap begins. The pass mark of rule 4
counts edge points too, so by its letter 1773 K fails on the CaO-SiO2 edge point, which is the
same in the shipped file.

In the five-oxide liquid at 1873 K (1/20 lattice, SiO2 at most half the cations), the points above
the hull drop from 279 of 9911 (largest 298 J, on this face) to 25 (largest 102 J). All 25 lie on
the CaO-MgO-SiO2 face with no iron (Ca 0.25-0.55, Mg 0.25-0.55, Si 0.2-0.25), a split of that
face's own liquid that the shipped file has as well, hidden there behind the larger ones.

## What else the terms change

The full equilibrium at 1873 K (gem, every solid):

| Ca / Fe / Si | shipped | selected terms |
|---|---|---|
| 0.50 / 0.30 / 0.20 | 55% dicalcium silicate + liquid with 6% of its cations Si | liquid |
| 0.45 / 0.35 / 0.20 | 53% dicalcium silicate + liquid | liquid |
| 0.55 / 0.25 / 0.20 | 55% dicalcium silicate + liquid | liquid |
| 0.65 / 0.15 / 0.20 | 59% Ca3SiO5, 12% dicalcium silicate, 29% liquid | 80% liquid, lime, Ca3SiO5 |
| 0.60 / 0.30 / 0.10 | 13% lime, 29% Ca3SiO5, 59% liquid | 11% lime, 89% liquid |
| 0.40 / 0.20 / 0.40 | liquid | liquid |

The dicalcium silicate saturation surface moves a long way toward lime. The shipped file's liquid
at that saturation holds almost no silica, which is the same instability that splits it; where
the true surface lies is what the sealed Bowen, Schairer and Posnjak 1933 measures, so it is not
judged here.

## Decision

The rule selects the pair and the face no longer splits inside the ternary, but the pair is large,
worsens the unfitted lime-rich activities sharply and moves the dicalcium silicate liquidus a long
way. Held back on 2026-11-30 for that reason; Michael decided on 2026-12-01 to ship the pair with
these limits stated (data/cao-feo-mgo-sio2/PROVENANCE.md, Known limits). The sealed Bowen,
Schairer and Posnjak 1933 liquidus scores it in the blind test.

## Scored against Bowen, Schairer and Posnjak 1933 (1 December, not blind)

Round 1 of the held-out test (validation/literature) holds 85 liquidus and 15 solidus temperatures
of this face, open since 16 November. Re-run on Michael's go (validation/literature/RESULTS.md,
"Re-run of 1 December"): with the terms the liquidus RMS is 89 K against 84 K without, the solidus
85 K against 55 K. They help the Ca-Fe olivine, wollastonite and Ca2SiO4 fields a little and hurt
the tridymite field (RMS 32 -> 103 K) and the solidus along CaSiO3-FeO (about 40 K lower
throughout), silica-rich melts beyond the fitted region where the Ca-Fe with Si term grows with
silica. A refit on these temperatures would make Bowen's data fitted data, not test data.
Michael kept the terms on 1 December with this limit stated (data/cao-feo-mgo-sio2/PROVENANCE.md).
