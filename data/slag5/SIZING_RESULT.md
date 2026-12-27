# Sizing a joint refit of the iron-free alumina faces, 2026-12-25

Diagnostic run on Michael's "Run the sizing check" (2026-12-21). Nothing was fitted, selected or
shipped; the shipped file and every face's stored terms are unchanged. Only fitted data were scored;
no held-out set was looked at.

Question: can the three iron-free alumina faces (MgO-Al2O3-SiO2, CaO-Al2O3-SiO2, CaO-MgO-Al2O3),
refitted together, keep the CaO-bearing liquid in one phase (condition S, iron-free lattice) without
giving up their own fits?

## How each term moves the split

Liquid energy on the iron-free 1/20 lattice at 1673 and 1873 K, each of the nine terms moved 20 kJ
alone (tabulated, hull heights; 33 split points today at 1673 K, total depth 3336 J).

| Term (face) | Points left of 33, best direction | Total depth, J |
|---|---|---|
| Ca-Si with Al (CAS), -20 kJ | 6 | 494 |
| Ca-Al with Si (CAS), -20 kJ | 13 | 1030 |
| Al-Si with Ca (CAS), -20 kJ | 19 | 1611 |
| Mg-Si with Al (MAS), +20 kJ | 24 | 2421 |
| Al-Si with Mg (MAS), -20 kJ | 25 | 2318 |
| any CMA term | 31 to 33 | about 3100 to 3600 |

CaO-MgO-Al2O3 hardly reaches the split, so a joint refit can leave it out. The strongest lever is
CaO-Al2O3-SiO2, which stage 1 held fixed.

## What closing it costs, real solver

Ca-Si with Al moved alone (the face's other two terms held), scored on the face's own fit and on
condition S over the iron-free lattice:

| Ca-Si with Al | +43 (today) | +23 | +13 | +3 kJ |
|---|---|---|---|---|
| Split points, 1673 / 1873 K | 33 / 2 | 6 / 0 | 6 / 0 | 2 / 0 |
| CAS fit cost | 459 | 726 | 1017 | 1399 |
| Primary phase right, of 84 | 63 | 57 | 55 | 53 |
| Ca2SiO4 liquidus, mean miss | -21 K | -99 K | -125 K | -149 K |
| Pseudowollastonite, mean miss | -13 K | -69 K | -97 K | -123 K |
| ln a(SiO2) Zaitsev, RMS | 0.90 | 1.21 | 1.38 | 1.58 |

Today's column reproduces the stored fit (cost 459.00, 63 of 84).

Moving mainly the MgO-Al2O3-SiO2 terms (Mg-Si with Al -88, Al-Si with Mg -67, Mg-Al with Si -84 kJ,
CAS nearly unchanged) cleared the original split family but opened a new one in lime-rich melts
(Ca 0.4 to 0.5, Al 0.15 to 0.2, Si 0.3): 9 split points at 1673 K, and the face's invariants missed
by 24 to 55 K (cost 1.9 to 30.9).

## Limits of the sizing

- Linear estimates of the MgO-Al2O3-SiO2 cost failed badly (13 to 17 K predicted, 134 to 164 K real),
  so no estimate for that face is trusted here; only real-solver rows are quoted above.
- Refitting the other two CAS terms alongside Ca-Si with Al was estimated, not run: about cost 660
  with 12 points still split. Those estimates have overpromised before.
- Melilite, absent from the file, removed 12 of the 33 iron-free points on its own (ideal mixing,
  nothing fitted; REGROUP_RESULT.md). It was not combined with the moves above.

## Reading

Within these three faces the split can be closed only from the CaO-Al2O3-SiO2 side, and only by
giving up most of that face's fit (the lime-silicate liquidus 100 to 150 K low, 6 to 10 fewer primary
phases right). A joint refit under each face's existing pass mark has a poor chance. The splits are
shallow (40 to 270 J per mole of cations), which points to a missing phase or a model limit near
the Ca-Mg-Al-Si melts rather than terms of the wrong size.
