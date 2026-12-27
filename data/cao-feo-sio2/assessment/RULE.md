# CaO-FeO-SiO2: the rule, written 2026-11-30 before any fit

Why: the face has no ternary term, and its liquid splits into two liquids in the basic, lime- and
iron oxide-rich part where no measurement shows a split (data/cao-feo-mgo-sio2/PROVENANCE.md, Known
limits; data/slag5/PROVENANCE.md, 2026-11-30). In the five-oxide file at 1873 K the largest split
is 298 J per mole of cations at Ca 0.5, Fe 0.3, Si 0.2.

Data on the shelf, unsealed: Elliott 1955 (JOM 7, 485), Fig. 4, iso-activity curves of FetO at
1873 K in liquid FetO-SiO2-(CaO + MgO) slags at iron saturation, smoothed by Elliott through the
activities Taylor and Chipman measured against liquid iron (and a few of Winkler and Chipman).
Sealed, not opened: Bowen, Schairer and Posnjak 1933 (round 1) and Allen and Snow 1955; Cheng 2021,
Nikolic 2008 and Phillips 1958 (round 2). Not used: Hidayat et al. 2012 (both papers, round 2 fit
data) and Phillips and Muan 1959, run at oxygen pressures of 1e-5 to 1e-9 atm or in air, where the
melts hold ferric iron this file does not model; they wait for the ferric-iron step. Schairer and
Osborn 1950 is iron-saturated but crystallizes melilite, which the solids do not carry.

1. Prediction first: the shipped five-oxide file, no CaO-FeO-SiO2 term, scored against the data
   below (`fit.py --score`). Result before this rule: offset -0.063, RMS 0.335 in ln a over all
   382 digitized points; the middle curves (a = 0.4 to 0.7) run about 0.1 high in ln a, the
   lime-rich ends of the 0.1 to 0.3 curves 0.3 to 0.9 low.
2. Fitted: Fig. 4, the nine solid curves (0.1 to 0.9), digitized by tracing each curve
   (digitize.py) and checked against an independent reading at x_SiO2 = 0.1, 0.2 and 0.3; points
   one every 0.05 along each curve. Kept for the fit: every oxide at least 0.05 (closer to an edge
   Elliott extended the curves from the binaries), x_SiO2 at most 0.5, and x_CaO at most 0.55
   (beyond it the liquid at 1873 K is saturated with lime or dicalcium silicate and the curves are
   extrapolated). The rest are reported, not fitted. Each point scores ln a(FeO) of the liquid plus
   one common offset minus ln of the curve's value, sigma 0.10. The offset (Elliott's FetO
   saturated with iron against stoichiometric FeO, as in data/cao-feo) is fitted with no prior.
   MgO, lumped with CaO by Elliott, is taken as CaO.
3. Terms: the three of the face, Ca-Fe with Si, Ca-Si with Fe and Fe-Si with Ca (Poschmann r = 1,
   temperature-independent, the data being at one temperature), prior 0 +- 50 kJ each. Added one at
   a time, the best first, the offset refitted each time; a term is kept only if it lowers the cost
   (half the sum of squared residuals plus the priors) by more than 2.
4. Pass mark, fixed now: with the selected terms, no point of the CaO-FeO-SiO2 face with x_SiO2 at
   most 0.5 lies more than 1 J per mole of cations above the liquid's lower convex hull on a 1/20
   lattice at 1773 and 1873 K (split.py, the lowest of three nearby solves per point). Reported, not
   a pass mark: the same count over the five-oxide lattice at 1873 K.
5. Shipped: the selected terms, in data/cao-feo-mgo-sio2/build_dat.py beside the CaO-MgO-SiO2 terms,
   so the four- and five-oxide files carry one set. If the fit leaves the face split, the result
   goes to Michael unshipped.
6. Held out: Bowen, Schairer and Posnjak 1933, scored only through the round-1 literature test.
