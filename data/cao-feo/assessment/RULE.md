# CaO-FeO refit rule, written 2026-11-28 before any fit with the new data

Why: Schürmann and Kraume 1976 (Arch. Eisenhüttenwes. 47, 327, Fig. 2a), round-2 fit data of the
held-out literature test (validation/literature/fit_round2.csv, not sealed), measured the
calciowustite liquidus at iron saturation. Scored before this rule, the shipped file puts it up
to 193 K too high near 23 wt% CaO and the lime liquidus at 29 wt% CaO 45-55 K too low. The file
was fitted to no liquidus on the join before.

Fitted: everything assessment/assess.py fits now (dataset.py), plus Schürmann Fig. 2a, 27
thermal-analysis points (25 with calciowustite primary, 2 with lime), digitized, total iron as
FeO. Each point scores the temperature at which the rock-salt solid first appears in the liquid
of that composition with iron present, minus the measured temperature, sigma 15 K (no
uncertainty stated; repeat runs at one composition scatter by up to 36 K).

Not fitted, with the reason:
- Schürmann Fig. 4 (liquids held with iron at 1523-1723 K) and the ferric content of those melts:
  they measure Fe3+, which this file does not model.
- Schürmann's invariants involving dicalcium ferrite (T XIII and others): no ferrite in the file,
  which is meant for 1400 K and above (PROVENANCE.md, "Calcium ferrite at iron saturation").

Held out, unchanged: Gurry and Darken 1950 (lime liquidus at 1873 K) and Johnson and Muan 1967 via
Timucin and Morris (lime limit at 1363 K and its activities). Allen and Snow 1955 stays sealed.

Parameters: the seven of assess.py (liquid [0,0] a + bT and [1,0]; solid L0 a + bT and L1; the
Larson and Chipman offset). Then, one at a time and the best first, liquid terms [0,1], [2,0] and
a T coefficient on [1,0], each kept only if it lowers the cost by more than 2. The end members,
including the shared FeO(l) correction of data/feo-sio2, are not touched.

Shipped: the model this selects, unless a held-out point moves past 3 sigma or the old fitted
targets get worse by more than 2 in total cost, either of which goes to Michael unshipped.
