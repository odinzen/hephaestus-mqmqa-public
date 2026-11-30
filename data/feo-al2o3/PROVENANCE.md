# FeO-Al2O3 under iron saturation v0.1 - provenance and limits

Built 2026-11-18. The first iron-aluminium edge of the open slag database: the join FeO-Al2O3 with
metallic iron present, Fe2+ only, as in FeO-SiO2. Liquid (MQMQA, Fe2+ and Al3+ on O) plus three solid
solutions: wustite, corundum and the hercynite spinel. Builder `build_dat.py`, fit
`assessment/assess.py` on `assessment/dataset.py`, every quoted number recomputed from the written
file by `validate.py`.

## Phases and where each Gibbs function comes from

| Phase | Gibbs function | Source |
|---|---|---|
| Liquid FeO, with its below-1650 K interval | imported | `data/feo-sio2/build_dat.py` (`OXIDES["FeO"]`, `FEO_LIQ_BETA`) |
| Liquid AlO1.5 | imported | `data/cao-al2o3/build_dat.py` (`ALO15`) |
| Wustite FeO | imported | the iron-saturated wustite of `data/feo-sio2` (Fe0.947O + 0.053 Fe per O) |
| Corundum | imported | `data/cao-al2o3/build_dat.py` (`AL2O3_SOLID`) |
| Hercynite FeAl2O4 | imported, TKV | `data/spinel/endmembers.py` |
| Al in rock salt (AL2_3O) and defect alumina in spinel (AL8_3O4) | shared, imported | `data/mgo-al2o3/build_dat.py` (`species_coeffs`), `data/spinel/endmembers.py` (`defect_alumina`) |
| Fe-Al terms in wustite and spinel, FeO in corundum | assessed here | `build_dat.py` |

The FeO and AlO1.5 liquid records in `FeO-Al2O3.dat` are the shipped FeO-SiO2 and CaO-Al2O3 records
character for character (`tests/test_feo_al2o3.py`), and the three solids equal the fit tool's at
800-2200 K (`tests/test_fit_tools_match_shipped.py`).

**Metallic iron and the gas.** Iron saturation is carried by the FeO component, whose Gibbs energy is
that of wustite in equilibrium with iron. Against real iron (SGTE, with its magnetic term) the shipped
function sits 0.5-0.8 kJ above Sjoden, Seetharaman & Staffansson 1986 (Metall. Trans. B 17, 179, doi
10.1007/bf02670831) at 1123-1340 K, where their data end, and 0.3-0.6 kJ above Elrefaie & Smeltzer's
eq. 2 at 900-1573 K. The shipped FeO was built on iron without that term, so a check on the same
non-magnetic iron read within 0.5 kJ; earlier versions of this note gave that as the agreement, and
then 0.2-0.7 kJ over a range that ran past Sjoden's data. data/fe-o finds 0.4-1.1 kJ over 866-1339 K.
Metallic Fe is therefore not a separate phase on this join; above 1811 K
the iron would be liquid, which leaves the oxide equilibria unchanged in this description.

**The gas is not modelled, and its neglect has not been tested.** Elrefaie & Smeltzer's Fe/wustite
equation (stated for 873-1600 K) gives an oxygen pressure of 4e-11 atm at 1603 K and, extrapolated,
2e-9 at 1773 K, 2e-8 at 1900 K and 5e-7 at 2100 K. The vapour of iron and of the suboxides was not
calculated. An earlier version said the oxygen pressure stays below 1e-8 bar to 2100 K and that no
vapour species carries measurable mass; neither had been calculated.

**Ferric iron is outside this file.** The spinel coexisting with wustite and iron holds some
magnetite (iron cation fraction 0.38-0.41 against 0.333 for FeAl2O4, Elrefaie & Smeltzer Table III),
and Fischer & Hoffmann saw a magnetite-rich spinel at grain boundaries above 25 wt% Al2O3. Both come
from the small Fe3+ content of real wustite. They belong to the Fe-Al-O system with Fe3+, which the
Fe-O redox assessment opens; here Fe is Fe2+.

## Data and weights

| Source | Data | Use | Weight |
|---|---|---|---|
| Fischer & Hoffmann 1956, Arch. Eisenhuettenwes. 27, 343, doi 10.1002/srin.195601412 | Tafel 1 liquidus (thermal analysis, p. 344); eutectics 1330 C / 5-6 wt% and 1750 C / 65.0 wt%, hercynite melting 1780 C, spinel to 64.2 wt% Al2O3 at 1750 C, none at 1500 C; FeO in corundum 1.5 wt% (1500 C), 6.5 wt% (1750 C) | fit, except samples 14, 16, 18, 20, 22 (left out of every fit, but looked at in choosing between fits) | 5 K to 1500 C, 10 K above; invariants 5-10 K |
| Elrefaie & Smeltzer 1983, Metall. Trans. B 14, 85, doi 10.1007/bf02670873 | cell C (Table II): dG of FeO + Al2O3 = FeAl2O4, 1123-1423 K; Al2O3 in wustite 0.35/0.45/0.55 mol% at 1273/1423/1573 K (p. 90); iron in alumina xi_Fe 0.011 (Table III) | solubilities, 1573 K left out of the fit; the EMF compared, not fitted (Michael 2026-11-23) | 1 kJ; 30% of each solubility |
| Atlas & Sumida 1958, J. Am. Ceram. Soc. 41, 150, doi 10.1111/j.1151-2916.1958.tb13532.x | Table VII: first liquid at 1330 C for 5, 10, 15 wt% Al2O3 | not fitted; a second measurement of the 1330 C eutectic that is fitted | - |
| Fischer & Hoffmann 1955, Arch. Eisenhuettenwes. 26, 43, doi 10.1002/srin.195502017 | dG(1773 K) -7500 to -15000 cal/mol from a 0.27 V cell with an estimated transference-number difference (p. 50) | check only, never fitted (Michael 2026-11-18) | - |

Cell B of Elrefaie & Smeltzer (Fe + wustite + spinel against Fe + wustite, 6-12 mV) would put the FeO
activity of alumina-saturated wustite near 0.83 at 1273 K. The measured 0.35 mol% Al2O3 in that
wustite cannot lower it that far in any ideal or near-ideal solution; the cell more likely records the
wustite's changed Fe/O ratio. It is reported, not used.

## How it was assessed (order of the predictive-assessment rule)

1. **Hercynite** keeps TKV's enthalpy, imported from `data/spinel/endmembers.py`. From 2026-11-18 to
   2026-11-23 the private branch carried it +13.45 kJ, on Elrefaie & Smeltzer's EMF. Part of the case
   for that was wrong. The "+11.7 kJ the phase diagram asks for on its own" came from a fit that
   contained the EMF points, and the 7 K against 15 K error on left-out points came from an early
   version and was used to choose between fits. Michael took the change out on 2026-11-23.
   **The evidence as it stands.** The EMF (and, by Elrefaie & Smeltzer's remark, Chan et al., a paper not
   seen) puts hercynite 13.3-13.6 kJ above TKV. Fischer & Hoffmann's 1955 range at 1773 K contains
   TKV's value. The 1956 diagram alone, tested 2026-11-23 under a rule written before any run (no EMF
   point, solids and liquid refitted for every value, 19 liquidus points and the two eutectics), prefers
   +7.7 +- 4.0 and +7.8 +- 4.0 kJ (two and three independent liquid parameters) with the FeO(l)
   correction on, and +8.0 +- 2.6 and +7.0 +- 1.8 with it off; by the rule it cannot tell 0 from +13.45 in
   either case. With the correction off, 0 is 3.0 and 3.9 sigma from the preferred value and +13.45 is 2.1
   and 3.7. So neither value is settled. Wanted are Chan et al. and Klemme & van Miltenburg 2003.
2. **Solids** from the measured solubilities, with hercynite fixed and the two shared aluminium
   species as data/mgo-al2o3 set them (Al2/3O in rock salt with the entropy of its cation vacancy,
   the defect alumina Al8/3O4 in spinel from the defect-spinel calorimetry). Fitted here: the
   wustite Fe-Al interaction 26.87 kJ, FeO in corundum -7.95 kJ + 16.63 J/K above wustite, and the
   spinel FeAl2O4-Al8/3O4 interaction 24.50 kJ + 4.91 J/K. Until 2026-11-18 (branch
   feo-al2o3-assessment) this file used its own AlO1.5 species in wustite and a provisional defect
   energy; the shared species keep one Gibbs function for the merged rock salt and spinel.
3. **Liquid** from the 1956 liquidus and invariants, enthalpy terms only (no mixing-enthalpy data
   exist for this melt), all solids fixed: (a) chi_Fe^p chi_Al^q with (p, q, a) = (0, 0, -10622),
   (1, 0, 12165), (0, 3, -25440) J, three independent parameters (refitted 2026-11-26 on the
   refitted FeO-SiO2 liquid, whose FeO(l) slope moved from -28.34 to -27.26 J/K; was -10569, 12074,
   -25424). A (0, 1) term, written in earlier
   versions, equals (0, 0) minus (1, 0) exactly and is left out. The (0, 3) term was added for
   the alumina side:
   on the earlier solids, without it, the corundum liquidus sat 44 K high and the spinel + corundum invariant was a clear
   peritectic. On the earlier solids a chi_Al^2 term instead fitted slightly better (14.4 against 14.8 K)
   but left the peritectic; adding chi_Fe^2 to it changed the cost by 0.1. Weighting
   that invariant at 5 K instead of 10 K gave a fitted RMS of 18.8 K against 17.6 K and was not adopted;
   its written file was never checked, so whether it restores the eutectic is not known.

## Results, recomputed from FeO-Al2O3.dat with all phases (`validate.py`)

| Quantity | File | Measured |
|---|---|---|
| wustite + spinel eutectic | 1613.6 K since the 2026-11-28 refit (1634.1 K, 6.4 wt% Al2O3 before) | 1603 K, 5-6 wt% |
| hercynite melting (congruent) | 2053.7 K | 2053 K |
| spinel + corundum eutectic | 2045.3 K, liquid 68.9 wt%, spinel 64.4 wt% | 2023 K, liquid 65.0 wt%, spinel 64.2 wt% |
| dG(FeO + Al2O3 = FeAl2O4) 1123 / 1273 / 1423 K | -37.27 / -36.93 / -36.58 kJ | -23.93 / -23.47 / -23.01 kJ (EMF, not fitted) |
| dG at 1773 K | -35.7 kJ | Fischer & Hoffmann 1955 range -31.4 to -62.8 kJ |
| Al2O3 in wustite (x_Al) 1273 / 1423 K | 0.0051 / 0.0106 | 0.0070 / 0.0090 |
| iron in alumina (1 - x_Al) 1273 / 1773 / 2023 K | 0.009 / 0.020 / 0.025 | 0.011 / 0.011 / 0.047 |
| spinel against corundum (x_Al) 1773 / 2023 K | 0.694 / 0.716 | stoichiometric within X-ray, bound 0.694 / 0.7165 |
| fitted liquidus, 14 points | RMS 14.8 K | |

**Left out of the fit, but not a clean held-out test.** The five liquidus points were compared between
candidate fits while choosing among them, so their error is not an independent measure of prediction. The
Atlas & Sumida solidus is the same eutectic temperature fitted from Fischer & Hoffmann. No clean held-out
set remains for this system.

| Data left out of the fit | Error |
|---|---|
| Fischer & Hoffmann liquidus, samples 14, 16, 18, 20, 22 | -6.2, +8.2, +5.0, +10.5, +8.9 K; RMS 8.0 K |
| Atlas & Sumida 1958 wustite + spinel solidus (1603 K) | +31.1 K |
| Al2O3 in wustite at 1573 K (Elrefaie & Smeltzer) | 0.0194 against 0.0109 |
| iron in alumina at 1573 K | 0.0153 against 0.011 |

## Known limits

- **Hercynite against the EMF.** TKV's hercynite is 13.1-13.6 kJ more stable against wustite + corundum than
  Elrefaie & Smeltzer measured at 1123-1423 K. Carried as an expected test failure.
- **Spinel + corundum eutectic.** A eutectic, as Fischer & Hoffmann's partial melting shows, but 22 K high and with
  its liquid at 68.9 wt% Al2O3 (measured 65.0). Both are expected test failures. With hercynite +13.45 kJ
  (private branch until 2026-11-23) it was a peritectic, 2031 K and 63.4 wt%.
- **Wustite side 12-31 K high.** The wustite liquidus and the eutectic sit up to 31 K above both
  measurements; the eutectic is an expected test failure. The shared FeO(l) below-1650 K correction (`FEO_LIQ_BETA`) is a main cause. The test of 2026-11-23, on these
  solids, puts the eutectic at 1623 and 1614 K without it and 1640 and 1635 K with it, at TKV's hercynite (two and
  three liquid parameters). Two
  early pairs of fits, three liquid terms and no solubilities, differing only in that correction, moved
  the misses at 2.1-4.8 wt% from +8..+25 K with it to -7..-5 K without it (hercynite as shipped) and from
  +8..+23 K to -7..-6 K (hercynite free, EMF in the fit); the fitted RMS went 14.1 to 9.9 K and 16.3 to
  13.4 K. The correction belongs to FeO-SiO2, whose own fit needs it, and nothing is changed here. Earlier versions of this note said a `--no-beta`
  refit ruled the correction out. That was wrong. The flag had been dropped from `assess.py` when it was
  rewritten, so that run was the ordinary fit.
- **Corundum liquidus.** The fourth term was needed because the corundum liquidus came out 44 K high
  with three. CaO-Al2O3 shows the same sign at its corundum invariant (65 K high). Both read the same
  AlO1.5 liquid and corundum, so a shared cause is possible and is flagged, not acted on.
- **Iron in corundum at 2023 K** (6.5 wt% FeO) is not reproduced (2.5 mol% iron against 4.7). It is
  the only point off the flat 0.011 of the other three, from samples held over three hours in alumina
  crucibles and coloured grey-green, which suggests ferric iron.

## Wanted (not on the shelf)

Klemme & van Miltenburg 2003, Am. Mineral. 88, 68 (hercynite low-temperature heat capacity, its
measured entropy); Chan et al. (hercynite EMF to 1809 K, cited by Elrefaie & Smeltzer as ref. 27);
Oelsen & Heynert 1955, Arch. Eisenhuettenwes. 26, 567 (liquidus to 45 wt% Al2O3, an independent
held-out set); McIntosh, Rait & Hay 1937.

## Reproduce

```
python data/feo-al2o3/assessment/assess.py --stage=herc            # the hercynite shift onto the EMF
python data/feo-al2o3/assessment/assess.py --stage=solids --fit    # solubility energies
python data/feo-al2o3/assessment/assess.py --stage=liquid --fit    # liquid terms
python data/feo-al2o3/build_dat.py                                 # writes FeO-Al2O3.dat
python data/feo-al2o3/validate.py                                  # every number above, from the file
```

## Refit of 2026-11-28 on the uncorrected FeO(l)

The liquid stage was refitted on Sol (`assess.py --stage=liquid --fit`) after the FeO(l)
below-melting correction went to 0 (data/slag5/ENDMEMBER_RULE.md): fitted liquidus RMS 12.5 K over
14 (was 14.8 K), held-out RMS 6.3 K over 5 (was 8.0 K). Solids and hercynite unchanged.
