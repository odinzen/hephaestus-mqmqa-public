# Thermochimica reads the shipped .dat files

Every shipped .dat is laid out by Hephaestus's .dat writer on its way to disk (`dbbuild.factsage_layout`,
called by each builder), in the line layout FactSage writes. `run.py` loads each one in Thermochimica
unchanged and compares energies at Thermochimica's own state; the table is `RESULTS.md`. `run.py --rewrite`
loads what `Database.write_dat` writes from each file instead, the check made before the shipped files
were laid out.

Run 27 November 2026, Thermochimica as built in `validation/thermochimica/PROTOCOL.md`, on the files as
checked out on Windows (CRLF line ends; Thermochimica reads LF copies the same).

- Every file that Thermochimica solves agrees with Hephaestus to 3e-16 or better at Thermochimica's
  own state. Its dual estimate (last column) differs by up to 5e-7; that is its convergence, not the model.
- `CaO-Al2O3-SiO2.dat`'s builder lists its four Al-Si terms Si first (`Q 3 2 ...`). Written that way,
  Thermochimica disagreed by +5.1e-5; written with the pair increasing and its two exponents swapped (as
  the writer does), the difference is 0. Thermochimica therefore misreads a record whose pair decreases,
  as FactSage is said to skip one.
- `Fe-O.dat` is not read: its iron carries four additional Gibbs terms in some ranges, and Thermochimica
  reads three. No FactSage-made file seen holds more than three.
- `Olivine-CEF`, `Clinopyroxene-CEF` and `Spinel-CEF` load (the error comes from the solver, after
  reading), but Thermochimica's solver does not converge with a single solution phase at the conditions
  tried. The olivine and clinopyroxene blocks solve and agree inside `Olivine-Opx-Cpx-CEF`.
- Each file now lists a zero-data `#` species for every element no compound holds alone, as FactSage
  does; Thermochimica refuses a file without one. Hephaestus never forms them, and its TDB, uTDB and
  XTDB writers leave them out. pycalphad keeps a `#` species as a phase.
