# CaO-MgO v0.1: liquid and lime-periclase

Built 2026-11-26, the lime-magnesia edge of the CaO-MgO-Al2O3 ternary and the five-oxide slag.

## Phases and where each Gibbs function comes from

| Phase | Model | Source |
|---|---|---|
| liquid | MQMQA (Ca, Mg / O), default coordination | CaO liquid from data/cao-sio2, MgO liquid (with its assessed heat capacity) from data/mgo-sio2 through data/mgo-al2o3; excess assessed here |
| LIME_PERICLASE | one-site (Ca,Mg)O species solution, L0 = a + b T, L1 | lime from data/cao-sio2, periclase from data/mgo-sio2; interaction assessed here |

`lime_periclase.py` holds the solid, `build_dat.py` the file, `assessment/assess.py` the fit.

## Data

Doman, Barr, McNally & Alper 1963, J. Am. Ceram. Soc. 46, 313 (Juno, oxide-slag). Read twice
independently from the scan on 2026-11-26; every value used was read the same way both times
(`assessment/dataset.py`).

| Data | Where | Role | Sigma |
|---|---|---|---|
| subsolidus gap, both solid solutions, 1620 / 1820 / 2015 degC | text p. 316 (lattice parameters) | fitted | 1 wt% |
| solidus solubilities: MgO in lime at 2430 degC, CaO in periclase at 2530 and 2630 degC | text p. 316 | fitted | 1 wt% |
| eutectic 2370 degC at 33 wt% MgO; maximum solubilities there (17 wt% MgO in lime, 7.8 wt% CaO in periclase) | p. 315-316 | fitted | 15 K, 1 wt% |
| liquidus at 80, 40, 20 wt% CaO (2470, 2620, 2730 degC) | Table II, p. 314 | held out | 15 K |

Not used: Rankin & Merwin 1916 give the CaO-MgO eutectic as 2300 +- 50 degC extrapolated from the
ternary, not measured on the join.

## Assessment

No calorimetry of CaO-MgO solids or melts is on the shelf, so every term rests on phase boundaries.

1. The quaternary's term first, as a prediction. The shipped CaO-FeO-MgO-SiO2 liquid carries a
   CaO-MgO interaction of +11.52 kJ, assessed on Bowen's 1914 CaO-MgO-SiO2 liquidus. With the solid
   fitted to the subsolidus gap alone, it puts Doman's eutectic 53 K low with the liquid at
   x_Mg 0.50 against 0.41 (and 123 K low with a solid without a temperature term). So that term does
   not describe the binary.
2. First design: solid on the subsolidus gap (3 parameters), then liquid (two enthalpy terms) on the
   liquidus and eutectic, the solidus solubilities held out. The solid's temperature term, fixed only
   between 1893 and 2288 K, carried the solubilities at melting badly (held-out RMS 6.4 sigma; lime at
   the eutectic x_Mg 0.36 against 0.22).
3. Adopted design, chosen after step 2 was seen: solid and liquid fitted together on every solubility
   and the eutectic; the three liquidus points held out. Because the design was chosen after a
   held-out failure, the error below is a left-out check, not a clean prediction.

Result, recomputed from the written CaO-MgO.dat with every phase (general solver):

| Quantity | Model | Measured |
|---|---|---|
| L0 (J per mole of (Ca,Mg)O) | 98882.3 - 16.975 T | |
| L1 | -14867.6 | |
| liquid (0,0), (1,0) on (Ca,Mg/O,O) | +51495.9, -36825.9 J | |
| eutectic | 2641.4 K, x_Mg 0.410 | 2643 K, 0.407 |
| lime and periclase at the eutectic, x_Mg | 0.229 / 0.942 | 0.222 / 0.943 |
| fitted residuals | RMS 0.36 sigma over 7, gap RMS 0.74 sigma | |
| left out: liquidus at 80 / 40 / 20 wt% CaO | -27, +12, +8 K | RMS 1.18 sigma |
| CaO and MgO melting (end members, not fitted here) | 2845 / 3105 K | 2898 / 3098 K (Doman) |

The fitting code reads the same end members as the file; the written file's gap at 1900 and 2300 K
equals the fit tool's to four digits (printed by `assess.py`).

## Limits

- Doman's CaO melting point (2625 degC) is 53 K above the shipped CaO's (2845 K, CRC); the lime side
  of the liquidus inherits that.
- The solid's L0 carries -17 J/K, set by phase boundaries over 1893-2643 K only.
- The shipped CaO-FeO-MgO-SiO2 liquid keeps its own +11.52 kJ CaO-MgO term; which one the
  higher-order files use is Michael's decision.

## Code provenance

Written 2026-11-26 in a Claude Code session from this repository's own modules (dbbuild, gem,
data/cao-feo/lime_wustite.py as the pattern). No other thermodynamic code's source was opened.
