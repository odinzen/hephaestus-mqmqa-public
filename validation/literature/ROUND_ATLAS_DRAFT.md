# Round "atlas", the five-oxide slag: DRAFT for Michael's approval (2026-12-16)

Nothing is collected and nothing is fixed until Michael approves. On approval this text moves into
RULES.md as its own section, dated, and this file goes. Every point marked **Decision** needs his
answer first. Round 1's rules hold wherever this draft says nothing.

## Before the round opens

1. The five-oxide liquid no longer splits where no split is measured (its own rule, under
   data/slag5, approved and applied). A round spent on a known defect cannot be re-run blind.
2. The file is frozen at a named commit. Predictions are made on that commit and committed before
   unsealing.
3. Michael supplies the Slag Atlas (2nd edition, Verein Deutscher Eisenhuettenleute, 1995) as a file
   outside the repository and approves launching the collector. Only the collector opens it.

## Which systems

The private five-oxide file data/slag5/CaO-FeO-MgO-Al2O3-SiO2.dat, Fe2+ only, under iron saturation,
dry (no Ca12Al14O33). The round covers the systems with Al2O3 together with FeO or MgO, which no
earlier round tests:

- faces CaO-MgO-Al2O3, MgO-Al2O3-SiO2, CaO-FeO-Al2O3, FeO-Al2O3-SiO2, FeO-MgO-Al2O3;
- four oxides CaO-MgO-Al2O3-SiO2, CaO-FeO-Al2O3-SiO2, FeO-MgO-Al2O3-SiO2, CaO-FeO-MgO-Al2O3;
- all five.

Four- and five-oxide points come first, because no term was fitted there.

**Decision A.** Leave the faces round 1 covers (CaO-Al2O3-SiO2, CaO-MgO-SiO2, CaO-FeO-SiO2, the
binaries) out of this round, as drafted, or take them too? The CaO-FeO-SiO2 face has carried
new terms since 1 December, but its likely Atlas sources are not blind: Allen & Snow 1955 was
opened and scored on 18 November (data/cao-feo), and Bowen, Schairer & Posnjak 1933 is round 1.

Out of scope, with the reason recorded per figure: FeO-bearing melts equilibrated in air or under
oxidizing gas (ferric iron, which the file lacks); properties that are not thermodynamic
(viscosity, surface tension, sulfide capacity); diagrams the Atlas marks as calculated or assessed.

**Decision B.** Fe-free melts measured in air, where Ca12Al14O33 can form: predict them on the air
file (`build_dat.build(air=True)`), as the CaO-MgO-Al2O3 fit did, or leave them out?

## Which sources

- The Atlas reprints figures from primary papers. Each row names the primary source the figure
  cites, and a row is eligible only if that source is in neither the fitted nor the opened list of
  the five-oxide file (USED_SOURCES, updated for this round before collection). Opened held-out
  sources such as Rankin & Merwin 1916 and Keith & Schairer are not blind and stay out.
- Sources sealed for their own tests (Ohta & Suito 1996, Fujisawa & Sakao 1977) stay out of this
  round and keep their seals; the collector flags any figure that reprints them. Allen & Snow 1955
  and Bowen, Schairer & Posnjak 1933 are already open and go on the opened list.
- Every eligible figure in scope is taken, no selection. The book is the round, so there is no
  stopping count.
- How a figure becomes points, fixed before anything is read: every printed invariant point
  (temperature and composition); each liquidus isotherm where it crosses the figure's composition
  grid lines; every tie line or measured point drawn. All marked `digitized = yes`, each figure read
  twice and only agreed values kept, as the fits do.

## How each quantity is read (to be fixed on approval, before predicting)

- Database: the five-oxide file at the frozen commit, for every row.
- Iron saturation: the bulk carries 1% of its iron as metal, so FE_FCC or FE_LIQUID is present.
  Metallic iron is not counted as a solid or as the liquid for liquidus, solidus or primary phase;
  the slag liquid is SLAG-LIQUID. Fe2O3 and FetO count as FeO by their iron, as in round 1.
- Compositions of an invariant liquid are mass fractions over every oxide whose cation the liquid
  holds, Al2O3 included. (`predict.py` today sums CaO, FeO, MgO and SiO2 only; round 1 had no
  alumina-bearing invariant compositions, so its results are untouched.)
- Named solids map to the file's phases. Lime, periclase, wustite and magnesiowustite to HALITE;
  spinel, hercynite and MgAl2O4 to SPINEL; corundum; mullite; CaAl2O4, CaAl4O7, CaAl12O19
  (hibonite), Ca3Al2O6; gehlenite, akermanite and melilite to MELILITE; anorthite; merwinite; monticellite; cordierite;
  sapphirine; Ca3MgAl4O10; forsterite, fayalite and olivine to OLIVINE; enstatite and
  protoenstatite to ORTHOPYROXENE; diopside to CLINOPYROXENE; silica polymorphs to CRISTOBALITE;
  the calcium silicates as in round 1. Not represented: Ca12Al14O33 (dry file),
  Fe-cordierite, kirschsteinite, any ferrite.
- **Decision C (settled 2026-12-26).** Melilite is in the file as a gehlenite-akermanite solid
  solution (MELILITE_RULE.md, data/slag5), so a melilite primary phase is matched when MELILITE
  is computed, whatever its composition.
- A point where the file gives two liquids is computed as usual, and the split is listed beside it.
- Baseline as in round 1: every ternary term of the liquid set to zero.

## Scoring

As round 1, reported for the faces, the four-oxide systems and the five-oxide interior separately
and together.
