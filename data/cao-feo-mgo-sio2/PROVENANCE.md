# CaO-FeO-MgO-SiO2 oxide liquid (Ca-Fe-Mg-Si slag melt) provenance and limits

The four-oxide silicate melt of the steel-slag / basalt family: a single MQMQA (SUBQ)
liquid over Ca, Fe, Mg, Si and O. It is the melt that crystallizes the ferromagnesian
silicates (olivine, orthopyroxene, clinopyroxene, data/olivine-opx-cpx). Built 2026-08-26.
Each ternary face is its shipped ternary or binary-derived face, and in every binary limit the melt
reduces to the shipped binary exactly. Nothing quaternary is fitted.

## Liquid (SUBQ; Ca+2 / Fe+2 / Mg+2 / Si+4 / O)

Endmembers and excesses are read from the shipped builders (single source of truth):

| Edge or term | Source |
|---|---|
| CaO-SiO2 | CaO-SiO2 v0.4, five silica-weighted terms (data/cao-sio2) |
| FeO-SiO2 | FeO-SiO2 v0.4, four terms plus the FeO(l) interval below 1650 K (data/feo-sio2) |
| MgO-SiO2 | the three-way fit N1, with the MgO(l) heat-capacity excess and the explicit Mg-Si ordering row (data/mgo-sio2) |
| FeO-MgO, Fe-Si with Mg, Mg-Si with Fe | data/feo-mgo-sio2 (`TERNARY_EXCESS`) |
| CaO-MgO | the assessed binary on Doman et al. 1963 (data/cao-mgo), since 2026-11-26 |
| Ca-Si with Mg 3249.8 J, Mg-Si with Ca -3864.9 J | `build_dat.CMS_TERNARY` |
| CaO-FeO | the assessed binary (data/cao-feo), since 2026-11-26 |
| Ca-Fe with Si -197274.7 J, Ca-Si with Fe +35261.8 J | `build_dat.CFS_TERNARY`, since 2026-12-01 (v0.4), data/cao-feo-sio2 |

The CaO-MgO-SiO2 terms were fitted on 2026-10-05 together with the MgO-SiO2 liquid and the
FeO-MgO-SiO2 terms (`data/mgo-sio2/assessment/joint3.py`), against 40 liquidus points of Bowen
(1914): cost 22.35, 36 of 40 primary phases as measured; forsterite field 8 K, pyroxene 16 K and
silica 17 K mean absolute miss; diopside liquidus 1665 K at Bowen's forsterite-pyroxene point
against 1664 K measured (`assessment/assess.py` reports the face). Pure diopside melts
congruently at 1673 K in the combined file (liquid against the clinopyroxene endmember; measured
1664-1670 K), inside the window `tests/test_cao_feo_mgo_sio2_combined.py` checks.

**2026-11-26: two edges now come from their own assessments.** Until then the CaO-MgO edge was a
single 11522.6 J term fitted with the CaO-MgO-SiO2 terms to Bowen's liquidus, and CaO-FeO was
ideal. Both binaries are now assessed on their own data (data/cao-mgo, data/cao-feo), so the
five-oxide file and this one share one set of oxide pairs (Michael: "Yes, one set"). The 11522.6 J
term put the CaO-MgO eutectic 53 K below Doman's. On the new CaO-MgO edge the two shipped
CaO-MgO-SiO2 terms score cost 22.07 against Bowen (1914), 36 of 40 primary phases as measured,
forsterite field 8 K, pyroxene 16 K, silica 17 K mean absolute miss. A refit gave 3396.6 and
-4309.5 J at cost 22.00, a change inside the solver noise (the same point scores 22.01-22.06), so
the shipped terms were kept.

**Chemical groups: Ca, Fe and Mg in group 1, Si in group 2**, the layout of the FeO-MgO-SiO2
liquid, so its Ca-free face is that shipped liquid exactly. There is no CaO(l) correction since
2026-09-29: v0.2 shifted CaO(l) so diopside melted at 1670 K, and the CaO-MgO-SiO2 terms now
carry that interaction instead.

## Validation

- **Reduction to the shipped files.** Each binary edge equals its shipped binary, and the Ca-free
  face equals the shipped FeO-MgO-SiO2 liquid (`tests/test_cao_feo_mgo_sio2_liquid.py`,
  `tests/test_mgsi_ordering_consistency.py`).
- **pycalphad reads the quaternary** and is the reference for its multicomponent equilibria. The
  primary phase used in the tests is the highest single-solid saturation temperature; a solid
  counts only if it lowers the Gibbs energy below the liquid alone, because pycalphad's full-phase
  equilibrium can miss the liquid at these compositions.

## Known limits

- **The CaO-FeO-SiO2 terms (v0.4) fix one problem and bring three limits.** Until v0.3 the face had
  no ternary term and, with Si in its own group, split into two liquids in the basic part where no
  measurement shows a split. The two terms fitted to Elliott's 1955 FeO activities at 1873 K remove
  every split inside the face from 1573 to 1873 K (data/cao-feo-sio2/PROVENANCE.md). Michael
  decided on 2026-12-01 to ship them with these limits stated:
  - The Ca-Fe with Si term, -197 kJ, is four times the width of its prior.
  - Lime-rich melts beyond Elliott's fitted region (CaO 0.6 to 0.76 of the cations) have FeO
    activities 1.5 to 3.2 too low in ln a, against 0.7 to 1.0 too low without the terms.
  - The dicalcium silicate saturation surface at 1873 K moves a long way toward lime: melts such as
    Ca 0.5, Fe 0.3, Si 0.2 are all liquid, where v0.3 had them over half dicalcium silicate.
  - Against Bowen, Schairer and Posnjak's 1933 liquidus and solidus (round 1 of the held-out
    test, re-run on 1 December, not blind) the terms score worse: liquidus RMS 89 K against 84 K
    without them, solidus 85 K against 55 K. They help the olivine, wollastonite and Ca2SiO4 fields
    a little and lower the liquidus of silica-rich melts in the tridymite field (RMS 32 -> 103 K)
    and the solidus along CaSiO3-FeO by about 40 K. Michael kept them on 1 December with this
    stated (validation/literature/RESULTS.md, "Re-run of 1 December").
- **The interior is a prediction.** No quaternary term; the ternary terms come from the
  CaO-MgO-SiO2, FeO-MgO-SiO2 and CaO-FeO-SiO2 faces only.
- **Inherited from the binaries:** forsterite melts 83 K low and the MgO-SiO2 dome sits high
  (data/mgo-sio2).
- **Liquid only.** This file has no solid phases; `build_combined_dat.py` adds them
  (PROVENANCE_combined.md).

## Sources

The four binary PROVENANCE files (data/cao-sio2, data/feo-sio2, data/mgo-sio2, and the
data/feo-mgo-sio2 ternary) and data/cao-feo-sio2 carry every citation and fitted parameter;
nothing new is introduced here.

Repro: `build_dat.py` (writes CaO-FeO-MgO-SiO2-liquid.dat from the shipped binaries),
`validate.py` (binary-limit reductions + the pycalphad comparison).
