# Reciprocal R terms and an additional anion in the engine

Added 1 December 2026 on Michael's go, after the unsealing. Lambotte and Chartrand's liquid has two
terms the engine refused in a file: Eq. 21, the reciprocal Delta g of NaSi/FO expanded in
quadruplet fractions (MQM Part IV eq 49), and Eq. 22, the effect of F on the Na-Si-O term (the
last term of Part IV eq 46). The engine now reads and evaluates both from a ChemSage .dat.

## What each term does

- **R term** on the quadruplet AB/XY. With no pure quadruplet named it is a constant, added in
  full to that quadruplet's energy, as Part IV eq 37 is printed (the reading FactSage matched in
  RESULTS.md). With a pure quadruplet c2/a2 named it is c X(c2/a2)^p, entering by Part IV eq 38 as
  1/2 n(AB/XY) times the term.
- **Additional anion** on a cation-mixing Q or G term. The term is multiplied by the anion's
  coordination-equivalent fraction Y (exponent 1 only).

## How a file writes them

The two integers before a term's coefficients name a cation and an anion, anions numbered after the
cations, 0 for none. On an R term both or neither are given. On a Q or G term at most one is given:
the additional constituent, its exponent in the third exponent slot.

What fixed that:

- The R layout comes from a published FactSage-format file, the Na-K-Cl-I liquid of
  doi 10.1080/00295639.2026.2653362, shipped as test data with pycalphad
  (`2026-Dixon-Na-K-Cl-I.dat`). pycalphad 0.11.2, run as a black box (energies at given
  quadruplet fractions, with the term's coefficient on and set to zero), reads its "R 1 2 3 4 /
  1 3" term as 1/2 X(NaK/ClI) c X(Na2/Cl2)^1 (relative spread 7e-11 over random points). The engine now gives the same energies
  as pycalphad on that liquid, to 1e-10 J/mol of atoms (at pycalphad's chi weight).
- The constant R term is confirmed against a primary paper. Piao, Lee and Kang, Acta Mater. 61
  (2013) 683 (doi 10.1016/j.actamat.2012.10.018), Table 1, print Delta g(CaSi/OS) = -7113 J; the
  Al-Ca-O-S-Si slag in pycalphad's test data writes it "R 2 3 4 5 0 0 0 0", tail 0 0, -7112.8 J
  (-1700 cal). Their Ca-Al and Ca-Si oxide terms match the file line for line.
- No published file pairs the additional-anion field with a printed term. Piao et al. state that
  binary terms of the ij/SS and ii/OS kinds "were not necessary", and the model they build on, Kang
  and Pelton, Metall. Mater. Trans. B 40 (2009) 979 (doi 10.1007/s11663-009-9283-6), sets every
  sulfur interaction to zero and uses no ternary parameters. Yet the same slag file carries "0 2"
  on an Al-Si/O2 term taken from a sulfur-free oxide assessment, so in another program's file that
  integer need not mean an additional anion at all. The engine therefore reads it as one only in a
  .dat Hephaestus wrote (its title line says so) and refuses it, with a message, in any other file.
- pycalphad and Thermochimica both drop an additional anion silently: the term contributes
  nothing in pycalphad, and Thermochimica gives the energy of the same term without it
  (ClAlNa.dat with test terms added, Thermochimica run as a black box). Thermochimica also
  crashed on the slag-style tail. Neither can check this term.

Only data files of those projects and their behavior as programs were used. No program source of
pycalphad, Thermochimica or FactSage was opened.

## Checks

- The physics is checked by FactSage. Dropping Eq. 22 moves L19 and L20 by 6 and 10 K, and
  dropping Eq. 21's composition terms moves them by 35 and 33 K, against precision bars of 0.1 K
  (`side_term_sensitivity.py`, `side_term_sensitivity.json`). Several other targets moved too far
  for the solver to follow. The paper model with both terms reproduces those values within the
  print, so the forms above are the ones FactSage uses.
- `data/lambotte2011_full.dat` (`build_full_dat.py`) holds the case with both terms. The engine
  reading it equals the paper model with Eqs. 21 and 22 to 7e-16 relative over 240 mixtures at
  both weights.
- With nothing added from outside, every interior target solves on the engine reading that file
  and equals the paper model's result within 0.0005 K and 2.5e-7 in mole fraction
  (`engine_after_fix.py --file`, `engine_from_file.json`).
- Exact gradients equal central differences on both liquids (`tests/test_energy_gradients.py`).
- `tests/test_reciprocal_terms.py`: the full file against the paper model, the Na-K-Cl-I liquid
  against pycalphad, refusals of the forms outside the model, the unreadable tails, a .dat round
  trip, and uTDB refusing both terms (it has no slot for them).
