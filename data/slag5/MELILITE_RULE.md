# Melilite as a solid solution: the rule, drafted 2026-12-25 before any fit

Approved by Michael on 2026-12-25 ("Approve the rule"), before any fit was run.

## Why

The five-oxide file carries gehlenite (Ca2Al2SiO7) and akermanite (Ca2MgSi2O7) as two separate
compounds. In nature and in the laboratory they form one solid solution, melilite, which has a
large primary field in CaO-MgO-Al2O3-SiO2. Leaving it out is an incomplete assessment. It also bears
on the split: added with ideal mixing and nothing fitted, melilite removed 12 of the 33 iron-free
split points at 1673 K (REGROUP_RESULT.md, SIZING_RESULT.md).

## What changes, and what does not

- In data/slag5/solids.py the compounds GEHLENITE and AKERMANITE are replaced by one phase,
  MELILITE, written as an RKMP species solution of CA2AL2SIO7 and CA2MGSI2O7 (the form the
  FeO-Al2O3 and MgO-Al2O3 solids already use, read by pycalphad).
- The end members keep their shipped Gibbs functions (gehlenite from the CaO-Al2O3-SiO2 builder,
  akermanite from Robie & Hemingway 1995). Charlu et al. give formation enthalpies a few kJ off
  some compilations; they are not used to move the end members.
- On every three-oxide face the solution reduces to one pure end member, so no face changes.
- Only the private five-oxide file changes. CaO-Al2O3-SiO2.dat (public) and the CaO-FeO-MgO-SiO2
  file keep their single compounds, since each holds only one end member.
- No liquid term changes. Iron-bearing melilite (Fe-akermanite) is not modelled.

## Model, fixed now

- Configurational entropy: ideal mixing of the two end members, one site per formula unit,
  -R[x ln x + (1-x) ln(1-x)]. Charlu et al. find the Gibbs energy of mixing at 1000 K close to this
  ideal binary form, and it needs no ordering parameters.
- Excess Gibbs energy: two Redlich-Kister enthalpy terms, L0 and L1, with no temperature
  dependence (no excess entropy), the same form as Charlu et al.'s own fit.

## Data, fixed now

- Fitted: Charlu, Newton & Kleppa 1981 (GCA 45, 1609), solution calorimetry at 970 K in molten
  Pb2B2O5, eleven synthetic melilites at seven compositions on the gehlenite-akermanite join. The
  measured solution enthalpies are fitted directly, as excess enthalpies relative to the two end
  members, with each point weighted by its printed uncertainty.
- Not used, and not opened: phase-equilibrium data on the join or in CaO-MgO-Al2O3-SiO2 (for example
  Osborn & Schairer 1941 on the akermanite-gehlenite liquidus and solidus, and Osborn et al. 1954).
  These are four-oxide data and likely Atlas sources, so they stay blind for the round.
- Not used: Neuvonen 1952 (HF calorimetry, not on the shelf). Charlu et al. discuss it and their
  later, more extensive measurements replace it.

## Pass marks, fixed now

1. Fit. The fitted L0 and L1 reproduce the measured excess enthalpies with a weighted RMS of 1 or
   less, that is, within the printed uncertainties.
2. Code. The engine and pycalphad give the same melilite Gibbs energy at 20 compositions and three
   temperatures, to 1 part in a million, and the file loads in pycalphad.
3. Faces unchanged. Each face score that holds one end member is identical to today's:
   CaO-Al2O3-SiO2 (cost 459.00, 63 of 84 primary phases), the CaO-MgO-SiO2 checks that use
   akermanite, and the five-oxide build's existing tests. Any change is a bug, not a result.

If 1 to 3 pass, the phase goes to Michael for approval to ship, whatever the split does: it is a real
phase the file lacks.

## Reported, not a pass mark

- Condition S on the iron-free lattice (1673 and 1873 K) and the full-lattice split count, against
  today's 33 and 232 points at 1673 K.
- Where melilite now appears on the computed four-oxide diagram, for the record. It is not compared
  with any measured diagram, because those stay blind.

Melilite is selected here on calorimetry alone, not on the split, so the split count cannot change
which model or terms are chosen.

## Effect on the blind round

Decision C in ROUND_ATLAS_DRAFT.md (how to score melilite) is settled by this phase: an Atlas
melilite field is matched when the file computes MELILITE. Charlu et al. 1981 goes on the fitted list
in USED_SOURCES before the round opens.

Outcome: pass marks 1 to 3 met (MELILITE_RESULT.md). Shipped 2026-12-26 on Michael's "Add melilite".
