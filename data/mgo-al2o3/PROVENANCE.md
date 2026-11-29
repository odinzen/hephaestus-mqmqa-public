# MgO-Al2O3 v0.1 - provenance and limits

Built 2026-11-18 for the CaO-FeO-MgO-Al2O3-SiO2 slag program. One file, `MgO-Al2O3.dat`, written
by `build_dat.py` from the assessment in `assessment/assess.py` + `assessment/dataset.py`. Every
number quoted under "Results" is recomputed from the written file, with all its phases, by the
engine's general solver (`validate.py`); `plot_diagram.py` draws the diagram the same way.

## Phases

| Phase | Model | Pure-phase Gibbs energy |
|---|---|---|
| Liquid | MQMQA, Mg2+ and Al3+ on O2- (pairs MgO, AlO1.5) | MgO liquid from `data/mgo-sio2/build_dat.py` (`OXIDES["MgO"]`, with its assessed liquid heat capacity `MGO_LIQ_DCP`); AlO1.5 liquid is `ALO15` of `data/cao-al2o3/build_dat.py` |
| PERICLASE | species solution (RKMP): MGO + AL2_3O (Al2/3O) | MGO is the shipped periclase (`mgo-sio2` `OXIDES["MgO"]`); AL2_3O assessed here |
| SPINEL | species solution (RKMP): MGAL2O4 + AL8_3O4 (Al8/3O4) + MG4O4 | MGAL2O4 is the shipped `data/spinel/endmembers.py` "spinel", unchanged; AL8_3O4 and MG4O4 are assessed here and stored as the shared entries "defect_alumina" and "mgo_excess" of that module, with the MgAl2O4-defect term `SPINEL_MG_DEFECT_L` |
| Al2O3_corundum | stoichiometric | `AL2O3_SOLID` of `data/cao-al2o3/build_dat.py` |

All are imported, never copied. Species names are TDB-safe and each RKMP phase lists its species by
name (pycalphad's order), the convention the FeO-Al2O3 file follows, so the two spinels merge. `tests/test_fit_tools_match_shipped.py` holds the fitting code's
periclase, spinel and corundum to the shipped file, and `tests/test_mgo_al2o3.py` holds the file
to the build and the fitting code's solid solutions to the engine (agreement 1e-6 J). pycalphad
reads the file and gives the same periclase and spinel energies as the engine to 1e-10 J
(1500-2600 K, checked 2026-11-18; pycalphad lists species in name order).

## Models

**Spinel nonstoichiometry.** Spinel takes Al2O3 into solid solution at high temperature (Fujii et
al. 2000 measure 48.4-57.5 mol% Al2O3 at 1700 K and 46.5-64.2 at 1900 K; Rankin & Merwin 1916 call
the series toward alumina nearly complete). The Al-rich range is the exchange 3 Mg2+ = 2 Al3+ + one
vacancy, whose end is the defect spinel Al8/3O4 (gamma-alumina composition, 4/3 Al2O3 per 4 O).
The MgO-rich range (Fujii, and Alper et al. 1962 up to 39 wt% MgO at the eutectic) is carried by
a species Mg4O4, 4 MgO in the spinel lattice.

**Why species, not sublattices.** The engine's sublattice phases (SUBL) take element constituents
only, and Mg, Al and vacancies mixing on one site cannot be written that way with charge-neutral
end members: some end members would carry net charge, which in a file with oxygen gas (the Fe3+
program) would let the spinel take up or lose oxygen at an arbitrary price. A species solution
names each species with its own composition, so every one is neutral (`tests/test_mgo_al2o3.py`
checks it). It mixes one site per formula; the Al2/3-plus-vacancy unit carries the rest of its
configurational entropy as a constant, `S_INT` = -R(2/3 ln 2/3 + 1/3 ln 1/3) = 5.29 J/K, so that Mg,
Al and vacancies are random on that site exactly. The same exchange in rock salt gives periclase its
Al2/3O species with the same constant. The Mg4O4 arrangement (which sites the extra Mg takes) is not
known; its entropy beyond the species mixing is in its fitted entropy.

**Liquid.** One excess term, (a + bT) on the (Mg,Al/O,O) quadruplet, and the composition of
strongest Mg-Al ordering (the coordination lever `sro_x`, as `MGSI_SRO_X` in MgO-SiO2). Liquids
with the ordering fixed at the spinel composition, or with one or two composition-dependent terms
added, did no better: with the ordering held at spinel the cost had not come below 75 (against 37)
when those runs were stopped, an added (0,1) term left the cost at 36.6, and freeing the ordering
with two or three terms drove it to x_Al 0.96 with cancelling terms of 300 kJ. So the liquid is one
term and the ordering point.

**Inversion** (Mg/Al exchange between the spinel's tetrahedral and octahedral sites) is not modeled:
the shipped MgAl2O4 carries none, and the measured cation distributions on the shelf do not fit any
simple model (O'Neill & Navrotsky 1983, Am. Mineral. 68, 181, conclusion). See the write-up below.

## Sources and weights

Read from the PDFs in Juno (`literature/oxide-slag`, `literature/Refractory-Oxides`,
`literature/Spinels`, `literature/CaO-Al2O3`); scans read from rendered page images. Temperatures
converted to kelvin (+273.15), no temperature-scale correction. Sigma is one standard deviation.

| Data | Source, locator | Use | Sigma |
|---|---|---|---|
| Liquidus, 7 points (90-33 wt% MgO) | Alper, McNally, Ribbe & Doman 1962, J. Am. Ceram. Soc. 45, 263, Table I p. 265 | fitted | 20 K |
| Periclase + spinel eutectic 1995 C at 45 wt% MgO; periclase 18 wt% Al2O3 and spinel 39 wt% MgO there | Alper 1962 Table I, pp. 265-268 | fitted | 15 K; 1.5 wt% |
| Spinel melting 2105 C | Alper 1962 Table I | fitted | 15 K |
| Periclase solidus: 6.5 wt% Al2O3 at 2365 C, 12.5 at 2125 C | Alper 1962 pp. 267-268 (cell dimensions, Fig. 6) | fitted | 1.0, 1.5 wt% |
| Periclase with spinel at 1680 C, about 2 wt% Al2O3 | Alper 1962 p. 268 | fitted | 1 wt% |
| Spinel with MgO at 1680 C, 31 wt% MgO | Alper 1962 p. 268 (refractive index) | held out | 1.5 wt% |
| Spinel boundaries at 1700, 1800, 1900 K, both sides | Fujii, Nagasaka & Hino 2000, ISIJ Int. 40, 1059, Table 4 p. 1064 | fitted | 1 mol% |
| Same at 1873 K | Fujii 2000 Table 4 | held out | 1 mol% |
| Spinel with corundum at 1500 C, 80.5 wt% Al2O3 | Fischer & Hoffmann 1955, Arch. Eisenhuttenw. 26, 63, Tafel 6 p. 67 | held out | 2 wt% |
| Spinel + corundum eutectic 1925 C | Rankin & Merwin 1916, J. Am. Chem. Soc. 38, 568, p. 572 | fitted (temperature only) | 40 K |
| Spinel melting 2135 C, periclase + spinel eutectic 2030 C at 45 wt% MgO | Rankin & Merwin 1916 p. 572 | held out | 20 K |
| Heats of solution of (1-x)MgAl2O4-xAl8/3O4, x = 0-0.65, 9 points | Navrotsky et al. 1986, as replotted by McHale, Navrotsky & Perrotta 1997, J. Phys. Chem. B 101, 603, Fig. 6 p. 608 (digitized) | fitted, sets Al8/3O4 enthalpy and the spinel mixing enthalpy | 1 kJ |
| Coarse gamma-Al2O3 13.4 +- 2.0 kJ/mol above corundum; corundum heat of solution 30.9 kJ | McHale et al. 1997 p. 608 | fitted (prior on Al8/3O4) | 2.0 kJ |
| MgO and Al2O3 activities in spinel, 1800 and 1873 K | Fujii 2000 Table 5 p. 1064 | held out | 0.3 in ln a |
| Gibbs energy of MgO + Al2O3 = MgAl2O4, 1651-1850 K | Fujii 2000 Table 2 p. 1063 | compared (shipped spinel) | |
| MgAl2O4 enthalpy of formation from the oxides, -8.72 +- 0.29 kcal at 970 K | Navrotsky & Kleppa 1968, J. Inorg. Nucl. Chem. 30, 479, Table 4 (and 1966, Inorg. Chem. 5, 192) | shipped spinel, unchanged | |
| MgAl2O4 heat content 298-1800 K | Bonnickson 1955, J. Phys. Chem. 59, 220, Table II | check of the shipped spinel | |
| MgAl2O4 entropy 80.9 +- 0.6 J/K | Klemme & Ahrens 2007, Phys. Chem. Miner. 34, 59 | check (shipped 80.63, King 1955) | |

Priors (sigma): Al8/3O4 and Al2/3O entropies beyond `S_INT` 0 +- 10 and 0 +- 20 J/K, Mg4O4 entropy
0 +- 20 J/K, spinel mixing entropy 0 +- 10 J/K, liquid entropy term 0 +- 15 J/K.

**Not used, and why.**
- Rankin & Merwin's spinel + corundum eutectic liquid at 98 wt% Al2O3: 2 wt% MgO lowers the
  liquidus of corundum by R T^2 x / dH_fus = about 20 K whatever the liquid's interactions, not the
  125 K their temperature implies. They call every mixture's melting point unsatisfactory (dotted
  lines, their Fig. 2). Their temperature is fitted with 40 K; the composition is not.
- Fischer & Hoffmann's EMF (about 270 mV for spinel + MgO): a diffusion potential in a cell with
  partly electronic conductors, interpreted only qualitatively by the authors (p. 69).
- Shepherd, Rankin & Wright 1909 (AJS 28, 293): no MgO-Al2O3 melting data (p. 313), only optics.
- Fujii 2000's entropy of spinel formation (15.7 J/K) is not measured: they set it by analogy with
  CaAl2O4 and BaAl2O4 (p. 1063).

## Assessed parameters (`build_dat.ASSESSED`; the spinel ones are stored in `data/spinel/endmembers.py`)

| Parameter | Value |
|---|---|
| Al8/3O4: enthalpy above 4/3 corundum | 19.92 kJ (14.94 per Al2O3; McHale 13.4 +- 2.0) |
| Al8/3O4: entropy beyond S_INT | 1.96 J/K |
| MgAl2O4-Al8/3O4 interaction | 4362.65 + 10.42 T J |
| Mg4O4: enthalpy, entropy above 4 periclase | 119.28 kJ, 39.33 J/K |
| Al2/3O: enthalpy above 1/3 corundum, entropy beyond S_INT | 28.29 kJ, 6.90 J/K |
| Periclase interaction | 29.04 kJ |
| Liquid: (a + bT) on (Mg,Al/O,O) | 27225.6 - 25.7356 T J |
| Liquid: x_Al of strongest ordering | 0.4605 (charge-proportional default 0.4) |

Fit RMS residual 1.48 over 38 fitted residuals (the calorimetry, the phase-boundary compositions,
and driving forces at the measured liquidus points, scaled to kelvin by 25 J/K per cation).

**Stability guard.** Where no data reach, a fitted solid can turn up stable. A first fit (RMS
1.37) made periclase rich in Al2/3O (a rock-salt alumina) stable beside corundum above about
1925 K, and let the Mg4O4 spinel appear beside periclase near 3050 K; the general solver on the
written file found it. The fit now requires periclase above the spinel + corundum plane at
1700-2300 K and above the Al-rich liquid at 2450-3000 K, and spinel above the liquid at 2450-3000
K and beside periclase at 2600-3050 K. The stored fit meets every one (worst -2 J).

## Results (from the written file, `validate.py`)

| Quantity | Model | Measured | Use |
|---|---|---|---|
| Spinel melting (congruent) | 2356.7 K (2084 C) at 51.7 mol% Al2O3 | 2378 K, Alper 2105 +- 15 C | fitted, 21 K low |
| | | 2408 K, Rankin & Merwin 2135 +- 20 C | held out, 51 K low |
| Periclase + spinel eutectic | 2284.9 K (2012 C), liquid 46.8 wt% MgO | 2268 K at 45 wt% MgO, Alper | fitted, 17 K high |
| | | 2303 K at 45 wt% MgO, Rankin & Merwin | held out, 18 K low |
| Periclase at that eutectic | 13.2 wt% Al2O3 | 18 wt%, Alper | fitted |
| Spinel at that eutectic | 38.2 wt% MgO (39.0 mol% Al2O3) | 39 wt% MgO, Alper | fitted |
| Spinel + corundum eutectic | 2262.4 K (1989 C), liquid 94.0 wt% Al2O3; spinel 84.0 mol% Al2O3 | 2198 K (1925 +- 40 C), Rankin & Merwin | fitted, 64 K high |
| Spinel range, 1700 K | 48.0-58.4 mol% Al2O3 | 48.4-57.5, Fujii | fitted |
| Spinel range, 1800 K | 46.9-60.7 | 47.3-61.1, Fujii | fitted |
| Spinel range, 1873 K | 45.9-62.9 | 47.5-62.3, Fujii | held out |
| Spinel range, 1900 K | 45.5-63.9 | 46.5-64.2, Fujii | fitted |
| Spinel with corundum, 1773 K | 60.0 mol% | 62.0 (80.5 wt% Al2O3), Fischer & Hoffmann | held out |
| Spinel with MgO, 1953 K | 44.7 mol% | 46.8 (31 wt% MgO), Alper | held out |
| Periclase with spinel, 1953 K | 2.4 mol% Al2O3 (5.8 wt%) | about 0.8 (2 wt%), Alper; under 1 mol% at 1700-1900 K, Fujii | fitted / text |

**Held-out prediction error.** Phase diagram: RMS 1.9 sigma over the 7 held-out boundaries and
invariants; in physical units the spinel melting point 51 K low and the MgO-side eutectic 18 K low
(Rankin & Merwin), the 1873 K spinel range -1.6 and +0.6 mol%, the 1773 K corundum-side limit -2.0
mol%, the 1953 K MgO-side limit -2.1 mol%. Activities (Fujii 2000 Table 5): on the Al2O3-rich side
of spinel (52.5-63.4 mol%) a(Al2O3) is predicted within 0.01-0.15 (ln a within 0.2); a(MgO) is 2-3
times Fujii's there, and on the MgO-rich side 5-11 times. Fujii's MgO activity falls eightfold
between 47.3 and 48.0 mol% Al2O3 (0.917 to 0.109 at 1800 K) while their own Table 4 puts the MgO
saturation of spinel at 47.3 mol%; no dilute-defect model gives that drop over 0.7 mol%, so their
composition scale and the activities cannot both hold near stoichiometry. Their activity product at
50 mol% gives a spinel formation energy 6-7 kJ more negative than the shipped one (next item).

**Spinel formation energy (shipped, compared).** MgO + Al2O3 = MgAl2O4: model -41.2 kJ at 1700 K,
-41.6 at 1850 K. Fujii's seven direct measurements (1651-1850 K) range -41.7 to -55.4, mean -47.2;
they report Rosen & Muan about 10 kJ less negative than theirs, and Tretjakow & Schmalzried -35.1 kJ
at 1273 K (model -40.0). The shipped value sits inside the spread of the measurements. The shipped
spinel follows Bonnickson's measured heat content within 0.6 kJ in G at 1000-1800 K (the shipped
heat capacity is the oxide sum).

## Known limits

- Spinel melts 21-51 K below the two measurements, and the liquidus of spinel is flat (2012 to 2084
  to 1989 C across 39-84 mol% Al2O3) because the solid solution is wide at those temperatures.
- Periclase holds too little Al2O3 at the eutectic (13 against 18 wt%) and too much at 1680 C (2.4
  against 0.8 mol%): Alper's steep solvus would need a temperature dependence the species model
  cannot give without making rock-salt alumina stable beside corundum, which the guard forbids. Only
  Alper measured it; Fujii confirms the low-temperature side is under 1 mol%.
- The liquid has one excess term; the MgO-side liquidus near 21-25 mol% Al2O3 sits 55-65 K high.
- The Mg4O4 species is a convenience for the MgO excess; its large entropy (39 J/K) stands in for an
  arrangement of the extra Mg that no source on the shelf resolves.
- The format writers carry RKMP phases from commit 97b5925 (the FeO-Al2O3 session's), picked onto
  this branch; .xtdb still refuses them.
- Line sampling (`cef_line_gibbs`, used by the older browser path in `src/equilibrium.c`, by
  `vis3d` and by `ternary.py`) takes binary-mixing phases only, so the three-species spinel needs
  the general solver (`gem`). The two-species periclase can be line-sampled.

## Write-up for Michael: a change to a shipped number, not made

The shipped MgAl2O4 (Navrotsky & Kleppa enthalpy, King entropy, oxide-sum heat capacity) carries
no cation-disorder (inversion) entropy. Two observations here point the same way: the model's
spinel melts 21-51 K low, and its formation energy at 1650-1850 K is 6 kJ less negative than
Fujii's mean. A spinel more stable at high temperature would move both toward the data.

Sensitivity test (`assessment/assess.py --spinel-entropy`, not shipped): an entropy added to the
shipped MgAl2O4 is freed, with Fujii's seven Gibbs energies of formation fitted at 4 kJ each, and
everything else refitted. It settles at +1.6 J/K, which makes spinel 2.7 kJ more stable at 1700 K
and 3.7 kJ at 2400 K. The spinel melting point rises about 9 K (still 12 K below Alper and 42 K
below Rankin & Merwin), the Fujii energies are met within their scatter, and the overall residual
moves from 1.53 to 1.50 on the same data. Held-out error barely changes (3.10 to 3.05).

Recommendation: keep the shipped spinel. The gain is small, well inside the spread of the measured
formation energies (Fujii against Rosen & Muan is 10 kJ), and a constant entropy is the wrong shape
for disorder that grows with temperature. The right change is an inversion model of MgAl2O4 fitted
to measured cation distributions (wanted list below), which would move the shipped
`data/spinel/endmembers.py` "spinel" and every file using it, so it is Michael's call.

## Wanted (not in Juno)

Citations as Fujii 2000 and McHale 1997 give them.

- A. Navrotsky, B. A. Wechsler, K. Geisinger, F. Seifert, J. Am. Ceram. Soc. 69 (1986) 418: the
  defect-spinel calorimetry, used here from McHale's replot.
- Spinel range and the corundum side at high temperature (Fujii's Fig. 8 plots them): D. M. Roy,
  R. Roy, E. F. Osborn, Am. J. Sci. 251 (1953) 337; A.-M. Lejus, Rev. Int. Hautes Temp. Refract. 1
  (1964) 53; W. P. Whitney, V. S. Stubican, J. Am. Ceram. Soc. 54 (1971) 349; K. Shirasuka, G.
  Yamaguchi, J. Ceram. Soc. Jpn. 82 (1974) 34; H. U. Viertel, F. Seifert, N. Jb. Miner. Abh. 140
  (1980) 89. None of these gives the spinel + corundum eutectic, which rests on Rankin & Merwin alone.
- Al2O3 in periclase: A. F. Henriksen, W. D. Kingery, Ceram. Int. 5 (1979) 11 (Alper is the only
  measurement here).
- Spinel formation energy: E. Rosen, A. Muan, J. Am. Ceram. Soc. 49 (1966) 107; Yu. D. Tretjakow,
  H. Schmalzried, Ber. Bunsenges. Phys. Chem. 69 (1965) 396.
- Cation distribution of MgAl2O4 (for an inversion model), as Klemme & Ahrens cite them: Wood,
  Kirkpatrick & Montez 1986, Am. Mineral. 71, 999; Millard, Peterson & Hunter 1992, Am. Mineral. 77,
  44; Chamberlin, Beckett & Stolper 1995, Am. Mineral. 80, 285.

## Reproduce

```
python build_dat.py                       # write MgO-Al2O3.dat from build_dat.ASSESSED
cd assessment && python assess.py         # fitted and held-out residuals of the stored values
python assess.py --fit                    # refit from the stored values
python validate.py                        # every number under Results, from the written file
python plot_diagram.py out.png            # the diagram from the written file over the data
```

The code here was written for this repository from its own modules; no other implementation's
source was opened while writing it.
