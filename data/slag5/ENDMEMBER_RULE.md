# FeO(l) and CaO(l) end-member refit, rule written 2026-11-28 before any fit

Michael, 2026-11-28: move the FeO(l) correction and fit the CaO(l) slope in the same batch.

Why. The supercooled FeO(l) correction (`FEO_LIQ_BETA`, data/feo-sio2, -27.26 J/K below 1650 K)
was fitted in FeO-SiO2 but sits in the shared FeO liquid. In CaO-FeO it holds the calciowustite
liquidus up to 190 K above Schürmann and Kraume 1976, and the CaO-FeO refit under its rule
(data/cao-feo/assessment/RULE.md) failed: cost 435, a held-out point at 10 sigma. With the
correction at zero, the same refit reaches cost 38.9 with every Schürmann point within about
1 sigma. A diagnosis also showed CaO(l) a little too unstable: +8 J/K on `CAO_LIQ_BETA` takes that
cost to 15.6 (data/cao-feo/PROVENANCE.md will record both).

## Stage A, FeO(l)

1. `FEO_LIQ_BETA` becomes 0 everywhere. FeO-SiO2 is refitted on its own data (its dataset.py, the
   same residuals and weights) with the existing terms, then, one at a time and the best first,
   T coefficients on [1,0], [0,3] and [0,5], each kept only if it lowers the cost by more than 2.
   Pass: its total cost no worse than the shipped 27.44 by more than 10, and no liquidus field
   lost (fayalite congruent, wustite and silica fields where measured). A miss goes to Michael.
2. CaO-FeO is refitted under its RULE.md with the new FeO(l).
3. Every other file that reads FeO(l) is rebuilt and its own rule rerun where it fitted against
   the old FeO(l): FeO-Al2O3, Fe-O (its FeO(l) carries a further correction of its own),
   FeO-MgO-SiO2, CaO-FeO-MgO-SiO2 and the five-oxide file.

## Stage B, CaO(l)

CaO(l) is profiled through its fusion enthalpy, the estimated number (79.5 kJ, the MgO analogue,
data/cao-sio2), with the melting point kept at 2845 K. Below the melting point a lower fusion
enthalpy is the same as a positive CAO_LIQ_BETA (79.5 kJ - 2845 K times beta), and it stays one
consistent function above it. Values: 79.5, 74.0, 68.0, 62.0 and 56.7 kJ (beta 0 to 8 J/K), the
last an entropy of fusion of 19.9 J/K; lower ones are not tried, since oxides like MgO melt with
about 25 J/K. At each value every CaO edge (CaO-SiO2 `--fit`, CaO-Al2O3 `--fit`, CaO-MgO
`--fit-joint`, CaO-FeO `--select`) is refitted under its own rule. The value with the lowest
summed cost is kept, provided each edge stays within its own pass mark; a tie within 2 keeps the
higher, measured-analogue value. The ternaries on these edges (CaO-Al2O3-SiO2, CaO-MgO-SiO2,
CaO-MgO-Al2O3) are then refitted under their rules.

The fits run on Sol as one array job (scripts/sol_slag), together with the stage A refits of
FeO-Al2O3 (liquid stage), Fe-O (liquid stage) and FeO-MgO-SiO2, which do not depend on CaO(l).

## Held out

Every held-out set stays held out, and every sealed paper (the slag blind test, round 1 and
round 2) stays sealed. A held-out score that gets worse is reported beside the old one, not
fitted.

## Outcome, 2026-11-29

Stage A passed. FeO-SiO2 refitted with the FeO(l) correction at zero and T coefficients on [0,5] and
[1,0] (kept one at a time; [0,3] bought nothing): cost 23.74 against 27.44, every liquidus field
kept, no new liquid split. The other FeO files were refitted on Sol (23-task array job,
scripts/sol_slag, 2026-11-28) and stored:

| File | Before | After |
|---|---|---|
| FeO-SiO2 | cost 27.44 | 23.74 |
| CaO-FeO | Schürmann liquidus up to 190 K high | cost 38.91 with Schürmann fitted, every point within about 15 K |
| FeO-Al2O3 | liquidus RMS 14.8 K fitted, 8.0 K held out | 12.5 K fitted, 6.3 K held out |
| FeO-MgO-SiO2 ternary | cost 231.5 on the new FeO(l) | 73.3; no basic two-liquid split at 1700-2073 K |
| Fe-O liquid | refitted locally (`assess.py liquid --write`) | see data/fe-o/PROVENANCE.md |

CaO-FeO's held-out lime liquidus at 1873 K (Gurry and Darken) moves from +2.0 to +6.5 sigma, past
its rule's 3 sigma. Those melts hold about a quarter of their iron as Fe3+, which this file does
not model; the lime side waits for the ferric-iron step.

Stage B was inconclusive and nothing changed. Summed over the four edges, the profile would pick
the lowest value tried, 56.7 kJ, but CaO-SiO2's fit tool scores the design Michael set aside on
2026-10-07 (its shipped liquid is a deliberate compromise, data/cao-sio2/PROVENANCE.md), CaO-FeO's
result depends on where the optimizer starts (38.9 and 50.3 at the same 79.5 kJ), and CaO-Al2O3
(60.6 to 58.8) and CaO-MgO (1.65 to 1.75) are flat. Michael, 2026-11-29: keep 79.5 kJ. The CaO end
member (its melting point, 2845 K against Doman's 2898 K, and its fusion enthalpy) needs its own
assessment from primary data.
