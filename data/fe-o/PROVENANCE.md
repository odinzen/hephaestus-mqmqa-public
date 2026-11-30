# Fe-O.dat provenance

Open Fe-O database with ferric iron, **v0.1**: the iron oxides from iron saturation to 1 atm O2
(and the 16 atm O2 of the magnetite-hematite-liquid eutectic), solid and liquid. The first
file in the repository with Fe3+. Not shipped in the browser yet (no card); the owner of the
slag program decides that. No shipped iron-saturated file changes with it.

**The shipped file has no gas phase.** The format writers (every tracked .dat is converted to
.dat, .utdb and .tdb in the test suite) do not carry ChemSage ideal gases yet. With the
condensed phases alone the oxygen potential is an output of any closed calculation (the
chemical potential of O). For a fixed oxygen pressure, `build_dat.build(gas=True)` writes the
same file plus O2; `validate.py`, the fit and `tests/test_fe_o.py` use that copy and check that
its other phases are the shipped ones. Every oxygen potential and oxygen pressure quoted here
comes from that gas-inclusive build. Shipping the gas needs IDMX support in the writers and the
RTLNP pressure term in the TDB reader; the slag program owner decided (2026-11-18) to ship this
file condensed-only and add the gas at the five-oxide/browser integration, as the browser
already keeps its gas in `nasa_gas.dat`.

**One O2.** The O2 here is the O2 of `data/gas/nasa_gas.dat`, read from that file at build time
with `mqmqa.gas.read_nasa_thermo` and written as the exact ChemSage form of its NASA
polynomials (G/RT times R = 8.314462618, the T^4 and T^5 terms as additional terms), not
refitted; the only change is R T ln(1 bar / 1 atm) to move it from the NASA 1 atm standard state
to the 1 bar of ChemSage gas data. It reproduces `mqmqa.gas` to 1e-4 J (`python
data/fe-o/endmembers.py`).

Built by `build_dat.py` from `endmembers.py` (data read from sources) and `PARAMS` (assessed),
fitted by `assessment/assess.py` against `assessment/dataset.py`, checked by `validate.py`:

    python data/fe-o/assessment/assess.py magnetite|hematite|wustite|liquid [--write]
    python data/fe-o/validate.py

## Phases

| Phase | Model | Gibbs energy from |
|---|---|---|
| GAS (only with `gas=True`) | ideal, O2 only | `data/gas/nasa_gas.dat` (GRI-Mech 3.0), moved from 1 atm to the 1 bar of ChemSage gas data |
| FE-O-LIQUID | MQMQA, Fe+2 and Fe+3 on O | FeO: imported from `data/feo-sio2/build_dat.py` with its `FEO_LIQ_BETA`, plus an assessed a + bT correction in this file only; FeO1.5: half of R&H hematite + assessed a + bT; Q terms [0,0] a + bT, [1,0] a |
| WUSTITE | (Fe+2, Fe+3, Va)1(O-2)1 with charge balance, written as RKMP of FEO and FE2_3O (Fe2/3O); species in name order, so the odd RK terms are written with the opposite sign | FEO: R&H Fe0.947O + 0.053 Fe + assessed a + bT; FE2/3O: R&H hematite / 3 + assessed a + bT; RK L0, L1 |
| MAGNETITE | (Fe,Va)3(Va,Fe)1(O)4 | Fe3O4: R&H; vacancy and interstitial endmembers assessed against Fe |
| HEMATITE | stoichiometric Fe2O3 | R&H + assessed a + bT (the phase only; wustite and liquid use R&H unshifted) |
| BCC_A2, FCC_A1 | pure Fe as compounds, the Inden-Hillert-Jarl magnetism expanded exactly into power terms (`endmembers.magnetic_intervals`, equal to the series within 3e-12 J) | SGTE (Dinsdale 1991) via `espei.refdata`; Tc, moment from `data/fe-c/FeC.tdb` |
| FE_LIQUID | stoichiometric liquid Fe, no dissolved O | SGTE via `espei.refdata` |

**Wustite as two species.** On one cation site with charge balance the ferric ions and the
vacancies come in a fixed 2:1 ratio, y(Fe3+) = 2x/3 and y(Va) = x/3 for a fraction x of
Fe2/3O units (species FE2_3O). The site entropy -R[(1-x)ln(1-x) + (2x/3)ln(2x/3) + (x/3)ln(x/3)] is exactly the
two-species entropy -R[(1-x)ln(1-x) + x ln x] plus R x [(2/3)ln(2/3) + (1/3)ln(1/3)], a term
linear in x. So the ionic model is the RKMP solution of FEO and FE2/3O with that linear term in
the FE2/3O endmember, which its assessed a + bT carries. The engine needs no charge-balance
constraint for it.

**Magnetite defects.** Removing iron from the three normal cation sites (vacancies) and adding
it on one interstitial site gives the oxygen-pressure exponents Dieckmann measured, +2/3 for
vacancies and -2/3 for interstitials, from ideal site mixing alone. Fe2+ and Fe3+ are not told
apart on the sites (the engine's sublattice phases carry no charge balance), so Dieckmann's
Fe2+/Fe3+ activity factors are not in the model. Their effect, vacancies forming less readily
as Fe2+ is used up, is carried by an attractive Fe-Va interaction on the normal sites (below).

## Data read from sources (`endmembers.py`)

Robie & Hemingway 1995 (USGS Bull. 2131), Cp equations p. 48, formation data from the phase
tables:

| | dHf(298) kJ | S298 J/K | Cp pieces | Table page |
|---|---|---|---|---|
| Wustite Fe0.947O | -266.3 | 56.60 | 298-1652 K | p. 190 |
| Hematite Fe2O3 | -826.2 | 87.40 | 298-950, 950-1800 K; S steps 0.67 J/K at the Neel point as the table does | p. 192 |
| Magnetite Fe3O4 | -1115.7 | 146.14 | 298-800, 900-1800 K; 800-900 K (Curie peak) a linear Cp reaching the tabulated H and S at 900 K | p. 193 |

Integrated Cp reproduces the tabulated -(G - H298)/T within 20 J (60 J at the 845.5 K Curie
peak of magnetite); the self-test is `python data/fe-o/endmembers.py`. R&H build on Gronvold &
Sveen 1974 (magnetite Cp), Gronvold & Samuelsen 1975 (hematite) and Coughlin et al. 1951 (heat
contents), all on the shelf. Above 1800 K (1652 K for wustite) the last range is carried on.

SGTE iron is read symbolically from `espei.refdata` (exact coefficients, no fitting) and agrees
with espei's own expressions to 1e-10 J. O2 agrees with `mqmqa.gas` to 1e-4 J.

## Measured data (`assessment/dataset.py`, tables in `data/`)

Tables were transcribed by Claude sessions from page renders of the scanned papers (read, not OCR'd; the OCR text
layer is wrong in places, e.g. 3.73 for 3.78). Spot checks against the scans: D&G 1946 Table I
rows A-F and Table IV, every value. Furnace atmospheres are converted to oxygen potentials
with `data/gas` (`phase_diagram.mu_o_of_atmosphere`), including the water-gas shift of the
CO2-H2 starting mixtures; this reproduces D&G's own log pO2 to 0.03.

Fitted, in three stages (`assess.py`), each with the parameters the data control. Sigmas are
the weights; "RMS" is the misfit of the final fit, from the fitting code (the same numbers as
the written file, checked in `validate.py`).

**Magnetite** (vacancies a + bT, interstitials a + bT, Fe-Va interaction a; 5 parameters):

| Data | Where | n | Sigma | RMS |
|---|---|---|---|---|
| delta of Fe(3-delta)O4 from Dieckmann's fitted K_V, K_I (Eq. 13), 9 oxygen activities per temperature across the field his Eqs. 23, 24 bound, 900-1400 C | Dieckmann 1982, Fig. 2a-f legends, pp. 115-116 | 54 | 10 % (>= 0.0005) | 0.0002-0.0015 |
| magnetite O/Fe in six atmospheres, 1128-1593 C | Darken & Gurry 1946, Table II, pp. 802-803 | 46 | 0.004 in delta | 0.0051 |
| magnetite at the fixed points Y, R', S, V | D&G 1946, Fig. 1 table, p. 799 | 4 | 0.004 | 0.010 |
| hematite beats magnetite at 50 atm O2 (400-1800 K) and 1 atm (to 1650 K) | Phillips & Muan 1960 | 18 | 2 kJ margin | met |

The Fe-Va interaction is strongly attractive (-1077 kJ); Dieckmann's own defect model, where
vacancy formation slows as Fe2+ is used up (his factor (1-3 delta)^3/(2+2 delta)^2), implies
about -0.8 MJ in this form. Unconstrained, it let vacancy-rich magnetite (O/Fe up to 2, past
the maghemite limit of 1.5) beat hematite at 700 K and 1 atm, where no measurement looks; the
stability rows keep it out, and a 400-1900 K, 1e-25 to 45 atm sweep of the written file finds
magnetite nowhere above O/Fe 1.42.

**Wustite** (FEO a + bT, FE2/3O a + bT, L0 a + bT, L1 a + bT; 8 parameters):

| Data | Where | n | Sigma | RMS |
|---|---|---|---|---|
| wustite O/Fe in CO2/CO 0.377, 1.00, 3.78, 7.41, 1101-1409 C | D&G 1945, Table V A, B, D, E, p. 1404 | 33 | 0.002 | 0.0006-0.0025 |
| wustite O/Fe near the iron boundary, 1100-1350 C | D&G 1945, Table VI, p. 1405 | 35 | 0.002 | 0.0038 |
| wustite O/Fe near magnetite, 1400 C | D&G 1945, Table VII, p. 1406 | 7 | 0.002 | 0.0007 |
| CO2/CO of iron + wustite, 1038-1365 C ("definitive") | D&G 1945, Table II, p. 1401 | 8 | 0.005 in log | 0.008 (1.9 %) |
| gas of wustite + magnetite, 1096-1388 C | D&G 1945, Table III, p. 1402 | 5 | 0.01 in log | 0.006 |
| boundary O/Fe, 1100-1400 C | D&G 1945, Table VIII, p. 1406 | 8 | 0.002 | 0.0011-0.0018 |
| boundaries 600-1000 C, gas and O/Fe (D&G's selected values, partly Emmett & Schultz and Schenck) | D&G 1945, Table XII, p. 1410 | 20 | 0.004; 0.01 in log | 0.001-0.004; 0.003-0.011 |
| eutectoid Fe + wustite + magnetite, 560 C (adopted by D&G from Emmett & Schultz) | D&G 1945 p. 1411; 1946 point Q | 1 | 10 K | +2.6 K |
| G of Fe0.947O (calorimetric table) at 900-1500 K | R&H 1995 p. 190 | 4 | 1.5 kJ | 0.69 kJ (model 0.6 kJ lower) |

The FEO correction came out small (20 J + 0.18 J/K) but not negligible; held at zero the fit
worsened from 1.29 to 1.71 weighted RMS.

**Hematite** (a + bT on the HEMATITE phase; 2 parameters). With R&H energies and magnetite's
measured nonstoichiometry in place, the magnetite/hematite boundary came out 6-19 K low in the
O2-bearing gases. Fitted to D&G 1946 Table IV C (p. 805) in O2, air and 3.9 % O2 (sigma 3 K):
+3956 - 2.75 T J per Fe2O3, that is +1.2 kJ at 1000 K and -0.7 kJ at 1700 K, inside R&H's
uncertainty. D&G's pure-CO2 point (1130 +- 10 C) is left out: its oxygen pressure is CO2's own
dissociation, which rises with temperature almost as steeply as the boundary, and Bryant &
Smeltzer's boundary equation puts that pressure at 1084 C, not 1130 C.

**Liquid** (FeO1.5 a + bT, Fe2+/Fe3+ Q terms [0,0] a + bT and [1,0] a, FeO-liquid correction
a + bT; 7 parameters, the solids held), through the engine on scratch copies of the file:

| Data | Where | n | Sigma | RMS |
|---|---|---|---|---|
| liquid O/Fe in 11 atmospheres (CO2/CO, CO2-H2, H2O-H2, steam, CO2, 3.9 % O2, air, O2), 1383-1636 C; residual in log pO2 at the measured composition | D&G 1946, Table I, p. 800 | 76 | 0.05 (0.10 for O2-bearing gases, whose water quench may lose oxygen, p. 800) | 0.02-0.14 by series |
| liquid O/Fe in an iron crucible, 1390-1502 C | D&G 1946, Table III A, p. 803 | 13 | 0.003 | 0.0063 |
| CO2/CO of iron + liquid oxide, 1376-1493 C | D&G 1946, Table III B, p. 803 | 3 | 0.005 in log | 0.017 |
| wustite melting in 6 atmospheres (iron crucible to CO2-H2 13.6), 1371-1421 C | D&G 1946, Table IV A, p. 805 | 6 | +-1-2 K as stated, >= 3 K | 2.4 K |
| magnetite melting in 6 atmospheres (CO2-H2 to 1 atm O2), 1443-1596 C | D&G 1946, Table IV B, p. 805 | 6 | >= 3 K | 5.7 K |
| peritectic liquid + wustite + magnetite, 1424 C at CO2/CO 16.22 | D&G 1946, p. 805 | 2 | 3 K | 2.3, 2.5 K |

**The FeO liquid needs a correction.** Imported unchanged from `data/feo-sio2`, the best the
other five parameters could do left every melting point 6-18 K high, the iron-saturated melt
0.017 too oxygen-rich in O/Fe, and the oxygen pressures low (weighted RMS 4.5). Freeing a
correction a + bT on that endmember, in this file only, brought it to 1.5: +9463 - 6.17 T J,
that is -0.7 kJ at 1650 K, -1.6 kJ at 1800 K, -2.3 kJ at 1900 K (FeO liquid more stable). It is
a finding for `data/feo-sio2`, not carried there; see the design note.

**Refit 2026-11-26.** `data/feo-sio2` was refitted after two Bowen & Schairer rows were corrected,
and its FeO liquid's slope below 1650 K (`FEO_LIQ_BETA`) went from -28.34 to -27.26 J/K. The
liquid stage was rerun on it (`assess.py liquid --write`): cost 124.91, unchanged, and the held-out
results below are identical. The parameters moved by under 15 J (correction now +9468 - 6.17 T J),
because nearly all the liquid data lie above 1650 K, where that slope does not act.

## Held out (never fitted)

| Held-out data | Where | n | Model minus measured |
|---|---|---|---|
| x Fe + 1/2 O2 = FexO at iron saturation from the raw EMF (NiO/Ni reference as the authors took it, their Eq. 7), 867-1339 K | Sjoden et al. 1986, Table I, p. 181 | 91 | mean +29 J, RMS 137 J, max 409 J (stated +-210 J) |
| the same, their segmented fit (raw data unpublished), 850-1600 K | Holmes et al. 1986, Table 3, p. 2448 | 16 | mean -240 J, RMS 318 J; -0.5 kJ above 1400 K |
| wustite O/Fe in the CO2-H2 2.23 mixture, 1100-1390 C | D&G 1945, Table V C, p. 1404 | 8 | RMS 0.0010 (fit sets: 0.0025) |
| wustite and liquid O/Fe at wustite melting in 5 atmospheres | D&G 1946, Table VII, p. 809 | 5 + 5 | RMS 0.0020 solid, 0.0023 liquid |
| wustite/magnetite log a(O2), 900-1400 C, Giddings & Gordon 1973 as Dieckmann adopted it (his Eq. 23) | Dieckmann 1982, p. 118 | 6 | mean -0.02, RMS 0.07 |
| magnetite/hematite log a(O2), 900-1400 C, Bryant & Smeltzer 1969 (his Eq. 24) | Dieckmann 1982, p. 118 | 6 | mean -0.01, RMS 0.03 |
| magnetite + hematite + liquid at ~16 atm O2 (18 atm by their tube failures) | Phillips & Muan 1960, p. 1452 | 1 | 1581.7 C against 1566 C, +16 K |

The held-out error, in short: the iron/wustite oxygen potential within 0.14 kJ RMS of independent
electrochemistry (0.012 in log pO2 at 1200 K), wustite compositions within 0.001-0.002 in O/Fe,
the two solid-solid boundaries within 0.03-0.07 in log a(O2), and the high-pressure eutectic
16 K high.

## Results from the written file

All from the written `Fe-O.dat` by the engine's general equilibrium, every phase present
(`validate.py` on the shipped phases plus O2, run 2026-11-18):

| Quantity | Model | Measured |
|---|---|---|
| eutectoid Fe + wustite + magnetite | 562.5 C | 560 C (Emmett & Schultz, adopted by D&G) |
| iron + wustite + liquid | 1372.8 C | 1371 +- 1 C (D&G 1946) |
| wustite + magnetite + liquid | 1426.6 C | 1424 +- 1 C at CO2/CO 16.22 |
| highest melting point of magnetite | 1594.0 C at log pO2 -1.0 | 1597 +- 2 C at log pO2 -1.24 |
| magnetite/hematite in O2, air, 3.9 % O2 | 1459.1, 1387.3, 1315.6 C | 1457, 1392, 1313 +- 2 C |
| magnetite/hematite in pure CO2 (not fitted) | 1060 C | 1130 +- 10 C |
| Fe(delta) + Fe(liquid) + oxide liquid | 1537.8 C | 1524 C (needs oxygen in liquid iron, not modelled) |
| Fe/wustite CO2/CO, 1038-1365 C | RMS 0.008 in log (1.9 %) | D&G 1945 Table II |
| wustite/magnetite gas, 1096-1388 C | RMS 0.006 in log | D&G 1945 Table III |
| wustite O/Fe in CO2/CO (72 points) | RMS 0.0025 | D&G 1945 Tables V-VII |
| wustite boundary O/Fe, 600-1400 C | RMS 0.0023 | D&G 1945 Tables VIII, XII |
| liquid O/Fe in 11 atmospheres (76 points) | RMS 0.0033, max 0.009 | D&G 1946 Table I |
| magnetite O/Fe in 6 atmospheres (44 points) | RMS 0.0023 | D&G 1946 Table II |
| wustite and magnetite melting in 11 atmospheres | mean -1.7 K, RMS 4.5 K, max 10.5 K (CO2-H2 28.3) | D&G 1946 Table IV A, B |

The oxygen potentials, as log pO2 (atm) from the written file:

| T (K) | Fe/wustite | wustite/magnetite | magnetite/hematite |
|---|---|---|---|
| 900 | -23.86 | -23.43 | -13.79 |
| 1000 | -20.81 | -19.82 | -10.93 |
| 1100 | -18.31 | -16.85 | -8.61 |
| 1200 | -16.22 | -14.36 | -6.69 |
| 1300 | -14.45 | -12.23 | -5.05 |
| 1400 | -12.94 | -10.38 | -3.64 |
| 1500 | -11.63 | -8.74 | -2.40 |
| 1600 | -10.49 | -7.26 | -1.29 |
| 1700 | - | - | -0.30 |

(At 1700 K iron + wustite and wustite + magnetite have melted.)

## Limits

- **Liquid iron carries no oxygen.** The metal side (Distin et al. 1971, Fischer & Schumacher
  1978, on the shelf) is not modelled, so the delta-iron + liquid iron + oxide point sits at
  iron's own melting point, 14 K above D&G's 1524 C, and the oxide liquid's iron-rich limit is
  only right where iron is solid.
- **The FeO liquid is corrected in this file only** (design note). Until Michael decides, Fe-O
  and FeO-SiO2 carry different FeO liquids; a ternary must not combine them as they are.
- **Magnetite's defects are lumped.** Fe2+ and Fe3+ share the sites; the Fe-Va interaction is
  large (-1.08 MJ) and only held physical by the stability rows (margin 0.49 kJ per Fe at 400 K
  and 50 atm). It describes 900-1600 C; below 900 C nothing measured constrains it.
- **Dieckmann's points are his fitted curves**, not his measured symbols (figures only).
- **Magnetite melting in the CO2-H2 28.3 gas is 10.5 K low**; the other five within 5 K.
- **The high-pressure eutectic (Phillips & Muan) is 16 K high**, at the edge of the range
  measured; the hematite term is fitted at 1 atm and below.
- **The wustite FEO correction (+21 J, +0.18 J/K)** is small but not removable (held at zero
  the fit worsened from 1.29 to 1.71).
- **Engine observation, no change made:** with wustite alone the general equilibrium does not
  always finish exactly (Result.exact False), leaving mu_O 10-17 J off (0.001 in log pO2); the
  two-phase sets finish exactly. Fixed oxygen pressure is done with an O2 gas phase at that
  pressure and oxygen in excess; there is no fixed-potential mode, and none was needed.
- Temperatures are on the scales of the papers (1945-1960), not converted to ITS-90 (under
  1-2 K at these temperatures).

## Design note: ferric iron in FeO-SiO2 and the other iron-bearing files

Nothing shipped changes with this file. This is what adding Fe3+ to the iron-saturated family
would involve, for Michael to decide.

**What the iron-saturated files carry today.** `data/feo-sio2` (and through it FeO-MgO-SiO2,
CaO-FeO-MgO-SiO2, magnesiowustite, the CaO-FeO edge, the FeC-FeOMgOSiO2 .utdb, the
crystallization map) has one iron cation, Fe2+. Its solid FeO is R&H Fe0.947O plus 0.053 Fe, and
its FeO liquid is that solid plus the JANAF fusion at 1650 K plus `FEO_LIQ_BETA` below. The few
percent of ferric iron an iron-saturated melt holds is folded into those two endmembers. This
assessment puts it at Fe3+/total Fe = 7.4 % in pure iron oxide melt at 1650 K, 5.9 % at 1800 K.

**Against this assessment** (iron saturation, J per mole of O):

| T (K) | shipped FeO solid minus this wustite + iron | shipped FeO liquid minus this iron-saturated melt | FeO-liquid correction fitted here |
|---|---|---|---|
| 1650 | +1503 | +1680 | -721 |
| 1700 | +1582 | +1941 | -1029 |
| 1800 | +1745 | +2479 | -1647 |
| 1900 | +1949 | +3052 | -2264 |

(1000 K: +440, 1200 K: +781, 1400 K: +1112 for the solid.) Both shipped FeO endmembers sit
1.5-3 kJ above the iron-saturated phases here. This assessment's iron/wustite potential is the
one the held-out electrochemistry confirms (Sjoden 1986, RMS 0.14 kJ over 866-1339 K); the
shipped one is 0.4-1.1 kJ off it there. Solid and liquid move nearly together at the melting
point (1.50 and 1.68 kJ at 1650 K), so the FeO melting point itself barely moves; what moves is
how stable FeO is against silica, magnesia, lime, iron and oxygen.

**How Fe3+ would enter.**
1. Liquid: Fe+3 joins the cation list with this file's FeO1.5 pair and Fe2+/Fe3+ terms. The
   Fe3+/Si4+ terms need new data: Muan 1955 and Schuhmann et al. 1953 (FeO-Fe2O3-SiO2, on the
   shelf), Michal & Schuhmann 1952 (silica-saturated). Fe3+ with Mg and Ca later (Phillips &
   Muan 1958, 1959; Gurry & Darken 1950; Timucin & Morris 1970; Larson & Chipman 1954).
2. The FeO liquid becomes the Fe2+-only one of this file (the import plus the correction), and
   `FEO_LIQ_BETA` and the four FeO-SiO2 Q terms are refitted to Bowen & Schairer 1932 and the
   Bjorkman activities with the ferric iron their iron-crucible melts actually held (their
   analyses report all iron as FeO).
3. Solids: wustite becomes this WUSTITE. Magnesiowustite and the CaO-FeO halite take FE2/3O as
   a third species (the equivalence above holds with Mg or Ca on the cation site). Magnetite and
   hematite join as solids; magnetite later belongs in the spinel solution with hercynite and
   MgAl2O4 (the FeO-Al2O3 and MgO-Al2O3 sessions' phase).

**What would move.** Every validated FeO-SiO2 number would be refitted, not just shifted: the
wustite-fayalite eutectic (1456 K), fayalite congruent melting (1475 K), the fayalite-silica
eutectic (1460 K), the monotectic (1937 K) and the a(FeO) fit. Fayalite keeps its R&H energy
while FeO moves, so before a refit the liquid at the fayalite composition gains about 3.4 kJ per
Fe2SiO4 relative to fayalite; with fayalite's entropy of fusion near 60 J/K that alone would
lower its melting by roughly 55 K, which the refit has to take back through the excess (an
estimate, not a calculation). The ternary and quaternary files, the crystallization map, the
Fig. 4a comparison and the FactSage check cases are generated from FeO-SiO2 and would follow.
The JORS release (v0.8.1) is frozen and stays as it is.

**Options.**
- A. Keep two families: the iron-saturated files unchanged (they describe iron saturation, as
  published), and a ferric family built from this file for the five-oxide slag with Fe3+.
  Nothing validated moves; the repository carries two FeO definitions, and the ferric file would
  not reproduce the shipped FeO-SiO2 numbers exactly.
- B. Migrate: refit FeO-SiO2 on this file's liquid and wustite, regenerate the ternaries and the
  quaternary, re-verify every iron-bearing number. A release-level change.
- C. Only the correction: carry the FeO solid and liquid offsets into `data/feo-sio2` without
  Fe3+ and refit its excess. Brings the iron-saturated family onto the electrochemistry, still
  without ferric iron.

My recommendation is A now, B when the five-oxide ferric slag is assembled, since B's refit needs
the Fe3+/Si4+ data anyway.

## Code provenance

Written 2026-11-18 in a Claude Code session against this repository's own engine and data
modules (`src/cs_dat.c` read for the .dat layouts, `data/feo-sio2`, `data/gas`, `python/mqmqa`).
No other thermodynamic code's source was opened. The JANAF web tables in Juno were read with
Juno's own `mine_janaf2.py` to look at them; nothing from them is used.

## Wanted papers

- Larson & Chipman 1953 Tables I-III (liquid iron oxide and lime-iron oxide melts): omitted from
  the printed paper (p. 1092), "available on request" from Chipman then. Their curves give the
  pure-oxide ends only as figures.
- Holmes, O'Neill & Arculus 1986, Appendix II (NAPS document 04428): the raw Fe/FexO EMF data.
- Phillips & Muan 1960 may continue past journal p. 1453 (the PDF ends mid-discussion).
- Giddings & Gordon 1973 (J. Am. Ceram. Soc. 56, 111) and Bryant & Smeltzer 1969
  (J. Electrochem. Soc. 116, 1409), the wustite/magnetite and magnetite/hematite boundaries
  Dieckmann used.
- Distin et al. 1971 and Fischer & Schumacher 1978 are on the shelf for oxygen in liquid iron;
  the metal side is not modelled in v0.1 (liquid Fe carries no oxygen).
- A direct calorimetric heat of fusion of magnetite (D&G's 33 +- 2 kcal is from their equilibria).
- Dieckmann's measured points (Figs. 2a-f) digitized; v0.1 uses his fitted K_V, K_I.

## Refit of 2026-11-28 on the uncorrected FeO(l)

The FeO(l) this file imports from data/feo-sio2 lost its below-melting correction
(data/slag5/ENDMEMBER_RULE.md). The liquid stage was refitted (`assessment/assess.py liquid
--write`, on Sol and again here with the same result): cost 126.5 on the new FeO(l) with the old
parameters, 125.6 after. The wustite and magnetite liquidus of Darken and Gurry 1946 stay within
1-10 K and the oxygen pressures inside their stated error.
