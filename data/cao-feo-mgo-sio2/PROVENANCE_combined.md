# CaO-FeO-MgO-SiO2 combined multiphase file provenance and limits

One ChemSage .dat holding every candidate phase of the system, so a full multiphase equilibrium
can be run. Built 2026-08-26. This note was rewritten on 2026-11-30 from the file and its builder,
because the earlier text described an older file (eight phases, separate periclase and wustite, a
CaO(l) melting interval).

    liquid              CAO-FEO-MGO-SIO2-LIQUID (MQMQA SUBQ)
    solid solutions     OLIVINE, ORTHOPYROXENE, CLINOPYROXENE, MAGNESIOWUSTITE (CEF SUBL)
    oxides              CRISTOBALITE, LIME (stoichiometric)
    calcium silicates   WOLLASTONITE CaSiO3, RANKINITE Ca3Si2O7, LARNITE Ca2SiO4,
                        HATRURITE Ca3SiO5 (stoichiometric)
    Ca-Mg silicates     AKERMANITE Ca2MgSi2O7, MERWINITE Ca3MgSi2O8, MONTICELLITE CaMgSiO4
                        (stoichiometric, since 2026-12-01; section below)

Fourteen phases in all. `tests/test_cao_feo_mgo_sio2_combined.py` checks the list.

## Assembly

`build_combined_dat.py` fits nothing. It splices text the shipped builders write.

- **Liquid.** The block written by `build_dat.py` in this folder, described in PROVENANCE.md.
- **Olivine, orthopyroxene, clinopyroxene.** From data/olivine-opx-cpx. The orthopyroxene is the
  two-site model of data/olivine-opx, with the Thieblot, Tequi and Richet (1999) enstatite heat
  capacity above 800 K and the enstatite step above the 1360 K ortho to proto transition.
- **Magnesiowustite.** From data/magnesiowustite. Periclase and wustite are its two ends. Lime
  stays a separate phase because CaO-MgO has a wide solvus.
- **Cristobalite and lime.** The Gibbs functions the CaO-SiO2 binary uses.
- **Calcium silicates.** The Robie and Hemingway (1995) functions of data/cao-sio2/silicates.py,
  shared with the CaO-SiO2 and CaO-Al2O3-SiO2 files. Wollastonite is pseudowollastonite, the
  high-temperature form. Larnite has two intervals, alpha' and alpha, joined at 1710 K by the
  measured 14.1 kJ transition. Rankinite carries a -1768 J shift in its enthalpy of formation,
  assessed with the CaO-SiO2 liquid and inside the +-10 kJ uncertainty Robie and Hemingway give.

Element order is Ca, Fe, Mg, Si, O throughout. The .dat writer lays the file out as FactSage does.

## Melting scale

There has been no CaO(l) correction since 2026-09-29. The two CaO-MgO-SiO2 ternary terms of the
liquid carry that interaction. Pure diopside melts congruently at 1673 K in this file (measured
1664-1670 K). Forsterite melts 83 K low, inherited from MgO-SiO2.

## What is validated

- **pycalphad reads all fourteen phases** and runs a full multiphase `equilibrium`.
- **The splice is faithful.** The liquid block equals the standalone liquid file, and the olivine,
  orthopyroxene and clinopyroxene energies equal the standalone solids database to machine
  precision.
- **The primary phases are physical.** A mafic, low-Ca melt crystallizes olivine first, and a
  Ca-rich melt crystallizes a calcium phase. Wollastonite and larnite crystallize on the
  calcium-rich side at low FeO.
- **Diopside melts between 1650 and 1690 K** (solid stable below, liquid above).

## Known limits

- **Iron saturation only.** Fe is Fe2+ throughout, with no Fe3+.
- **The CaO-FeO-SiO2 face has no ternary term** and carries a two-liquid region in basic, lime-
  and iron oxide-rich melts that no measurement supports. Since 2026-11-26 the CaO-FeO edge is
  the assessed binary (data/cao-feo), which shrinks that region (PROVENANCE.md). Hephaestus
  v0.8.1 shipped this file with an ideal CaO-FeO edge and the larger region.
- **The quaternary interior is a prediction.** There is no quaternary term.
- **Near-endmember and congruent compositions** remain numerically stiff for the global solver.

## Basic Ca-Mg silicates (2026-12-01)

Akermanite, merwinite and monticellite were missing, so basic CaO-MgO-SiO2 melts crystallized
periclase and dicalcium silicate where these phases have fields, and the blind test listed its
akermanite and monticellite invariants as not represented (validation/literature/RESULTS.md).
`ca_mg_silicates.py` fits them on Robie & Hemingway (1995) the way data/cao-sio2/silicates.py fits
the calcium silicates, and the five-oxide file takes the same functions:

| Phase | Data | Fit residual |
|---|---|---|
| akermanite | high-T table p. 321 to 1700 K (`rh1995_ca_mg_silicates.csv`, 1500 K row left out, misprinted S) | 7 J from 1000 K |
| merwinite | high-T table p. 322 to 1600 K | 13 J from 1000 K |
| monticellite | 298 K values p. 32 and the Cp equation of p. 59, valid to 1000 K | 0.3 J; above 1000 K an extrapolation |

Nothing is adjusted. Checks in the combined file:

- Each is the only solid at its own composition at 1600 K, and akermanite and monticellite at
  1400 K as well.
- Akermanite melts congruently at 1766 K against the 1731 K Robie & Hemingway print, a test of
  the liquid, which was not fitted to it.
- Monticellite melts incongruently to periclase and liquid between 1700 and 1725 K.
- **Merwinite is not stable below about 1590 K.** It has the formula of larnite plus
  monticellite, and Robie & Hemingway's own 298 K Gibbs energies of formation (p. 32) put it
  16.3 kJ above that pair, far beyond their stated uncertainties (merwinite 3.0, monticellite
  3.1, larnite 1.5 kJ). The fitted functions give +1.4 kJ at 1400 K and -0.7 kJ
  at 1700 K. Above 1700 K it melts to larnite, periclase and liquid. Its field here is a narrow
  window, 1590 to 1700 K; how far the real one reaches is a phase-diagram question no source on
  the shelf was assessed for, so merwinite is carried as published and not shifted.

## Sources

Every parameter comes from the shipped databases named above, and their PROVENANCE files carry
the citations. The Ca-Mg silicates are the exception: Robie & Hemingway (1995), USGS Bull. 2131,
section above.

Repro: `build_combined_dat.py` (rebuilds the liquid and solids files, then splices them into
CaO-FeO-MgO-SiO2-combined.dat), `validate_combined.py`.
