# The .dat writer's files in Thermochimica

Written by `run.py` (see its docstring). Relative differences against Thermochimica's
energy at its own converged state (moles times chemical potential, summed).

| file | T (K) | stable in Thermochimica | Hephaestus at that state | Thermochimica's dual estimate |
|---|---|---|---|---|
| `data/al2o3-sio2/Al2O3-SiO2.dat` | 1900 | AL6SI2O13, SIO2-ALO1.5-LIQUID | -2.2e-16 | +5.9e-14 |
| `data/cao-al2o3-sio2/CaO-Al2O3-SiO2.dat` | 1900 | CAO-ALO1.5-SIO2-LIQUID | +0.0e+00 | +2.3e-07 |
| `data/cao-al2o3/CaO-Al2O3.dat` | 1900 | CAO-ALO1.5-LIQUID | +0.0e+00 | +1.5e-11 |
| `data/cao-feo-mgo-sio2/CaO-FeO-MgO-SiO2-combined.dat` | 1900 | CAO-FEO-MGO-SIO2-LIQUID | +0.0e+00 | -1.3e-07 |
| `data/cao-feo-mgo-sio2/CaO-FeO-MgO-SiO2-liquid.dat` | 1900 | CAO-FEO-MGO-SIO2-LIQUID | -1.4e-16 | +9.5e-09 |
| `data/cao-feo/CaO-FeO.dat` | 1900 | CAO-FEO-LIQUID, FE_LIQUID, LIME_WUSTITE | +0.0e+00 | +1.1e-14 |
| `data/cao-sio2/CaO-SiO2-liquid.dat` | 1900 | CAO-SIO2-LIQUID | +1.2e-16 | +1.2e-12 |
| `data/clinopyroxene/Clinopyroxene-CEF.dat` | 1300 | not solved: DEBUG: The GEMSolver subroutine failed to converge. | | |
| `data/fe-o/Fe-O.dat` | 1900 | not solved: DEBUG: Error in reading "entry  5" of solution phase  0 of the data-block section of the data-file. | | |
| `data/feo-al2o3/FeO-Al2O3.dat` | 1900 | FEO-ALO1.5-LIQUID, SPINEL | +3.1e-16 | +8.5e-13 |
| `data/feo-mgo-sio2/FeO-MgO-SiO2-combined.dat` | 1900 | FEO-MGO-SIO2-LIQUID | +1.9e-16 | +1.5e-08 |
| `data/feo-mgo-sio2/FeO-MgO-SiO2-liquid.dat` | 1900 | FEO-MGO-SIO2-LIQUID | +0.0e+00 | +4.5e-10 |
| `data/feo-sio2/FeO-SiO2-liquid.dat` | 1900 | FEO-SIO2-LIQUID | -1.4e-16 | +3.7e-11 |
| `data/kcl-mgcl2/KCl-MgCl2.dat` | 1100 | KCL-MGCL2-LIQUID | +1.7e-16 | +8.1e-08 |
| `data/licl-kcl/LiCl-KCl.dat` | 1100 | LICL-KCL-LIQUID | -2.1e-16 | +7.6e-13 |
| `data/mgo-al2o3/MgO-Al2O3.dat` | 1900 | PERICLASE, SPINEL | -2.7e-16 | +6.0e-14 |
| `data/mgo-sio2/MgO-SiO2-liquid.dat` | 1900 | MGO-SIO2-LIQUID | +0.0e+00 | +6.0e-10 |
| `data/nacl-kcl-mgcl2/NaCl-KCl-MgCl2.dat` | 1100 | NACL-KCL-MGCL2-LIQUID | +0.0e+00 | +2.0e-08 |
| `data/nacl-kcl/NaCl-KCl.dat` | 1100 | NACL-KCL-LIQUID | -2.1e-16 | +1.7e-10 |
| `data/nacl-mgcl2/NaCl-MgCl2.dat` | 1100 | NACL-MGCL2-LIQUID | +1.7e-16 | +1.4e-09 |
| `data/olivine-opx-cpx/Olivine-Opx-Cpx-CEF.dat` | 1400 | CLINOPYROXENE, OLIVINE, ORTHOPYROXENE | +1.6e-16 | +3.7e-12 |
| `data/olivine-opx/Olivine-Opx-CEF.dat` | 1500 | OLIVINE, ORTHOPYROXENE | +0.0e+00 | +5.1e-07 |
| `data/olivine/Olivine-CEF.dat` | 1200 | not solved: DEBUG: The GEMSolver subroutine failed to converge. | | |
| `data/spinel/Spinel-CEF.dat` | 1300 | not solved: DEBUG: The GEMSolver subroutine failed to converge. | | |
