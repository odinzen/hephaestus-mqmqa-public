# Held-out literature test, round1_2026-12-01: scores

Errors are calculated minus measured: K for temperatures, log10 units for activities, kJ/mol for enthalpies, absolute fractions for compositions. Phase identity is not blind (RULES.md).

## hephaestus

| System, quantity | n | RMS | median abs | mean | within unc. |
|---|---|---|---|---|---|
| CaO-Al2O3-SiO2 | activity | 151 | 0.3263 | 0.2612 | 0.08852 |  |
| CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | liquidus_T | 85 | 89.16 | 73.34 | 53.31 | 0.02 |
| CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | solidus_T | 15 | 84.97 | 54.88 | -72.78 | 0.00 |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | activity | 75 | 0.167 | 0.06594 | 0.04558 |  |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_T | 5 | 32.85 | 24.06 | 1.235 | 0.20 |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_liquid_composition | 15 | 0.01626 | 0.01049 | -2.313e-18 |  |
| CaO-SiO2 | activity | 24 | 0.1846 | 0.07815 | 0.1281 |  |
| FeO-SiO2 | enthalpy_of_mixing | 25 | 2.996 | 2.937 | 2.871 |  |
| MgO-SiO2 | activity | 4 | 0.09154 | 0.06678 | -0.07346 |  |
| NaCl-KCl-MgCl2 | solidus_T | 1 | 8.135 | 8.135 | -8.135 | 0.00 |

Classes of every point:

- CaO-Al2O3-SiO2 | activity: 151 computed
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | coexisting_solid_composition: 8 not_represented, 4 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | invariant_T: 8 not_represented, 3 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | invariant_liquid_composition: 18 not_represented, 9 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | liquidus_T: 85 computed
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | solidus_T: 15 computed
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | activity: 75 computed
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_T: 5 computed, 5 not_represented, 2 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_liquid_composition: 15 computed, 15 not_represented, 6 wrong_assemblage
- CaO-SiO2 | activity: 24 computed
- FeO-SiO2 | enthalpy_of_mixing: 25 computed
- MgO-SiO2 | activity: 4 computed
- NaCl-KCl-MgCl2 | solidus_T: 1 computed, 2 excluded

Primary phase as reported (not blind): 0.6352941176470588

## baseline

| System, quantity | n | RMS | median abs | mean | within unc. |
|---|---|---|---|---|---|
| CaO-Al2O3-SiO2 | activity | 151 | 0.3989 | 0.235 | 0.2624 |  |
| CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | liquidus_T | 85 | 83.71 | 69.87 | 64.01 | 0.04 |
| CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | solidus_T | 15 | 54.91 | 17.58 | -28.07 | 0.00 |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | activity | 75 | 0.1675 | 0.0611 | 0.04757 |  |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_T | 5 | 32.86 | 25.71 | 3.691 | 0.20 |
| CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_liquid_composition | 15 | 0.01699 | 0.01126 | -6.014e-18 |  |
| CaO-SiO2 | activity | 24 | 0.1846 | 0.07815 | 0.1281 |  |
| FeO-SiO2 | enthalpy_of_mixing | 25 | 2.996 | 2.937 | 2.871 |  |
| MgO-SiO2 | activity | 4 | 0.09154 | 0.06678 | -0.07346 |  |
| NaCl-KCl-MgCl2 | solidus_T | 1 | 28.88 | 28.88 | 28.88 | 0.00 |

Classes of every point:

- CaO-Al2O3-SiO2 | activity: 151 computed
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | coexisting_solid_composition: 8 not_represented, 4 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | invariant_T: 8 not_represented, 3 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | invariant_liquid_composition: 18 not_represented, 9 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | liquidus_T: 85 computed
- CaO-FeO-MgO-SiO2 (CaO-FeO-SiO2 face, iron-saturated) | solidus_T: 15 computed
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | activity: 75 computed
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_T: 5 computed, 5 not_represented, 2 wrong_assemblage
- CaO-FeO-MgO-SiO2 (CaO-MgO-SiO2 face) | invariant_liquid_composition: 15 computed, 15 not_represented, 6 wrong_assemblage
- CaO-SiO2 | activity: 24 computed
- FeO-SiO2 | enthalpy_of_mixing: 25 computed
- MgO-SiO2 | activity: 4 computed
- NaCl-KCl-MgCl2 | solidus_T: 1 computed, 2 excluded

Primary phase as reported (not blind): 0.6588235294117647

