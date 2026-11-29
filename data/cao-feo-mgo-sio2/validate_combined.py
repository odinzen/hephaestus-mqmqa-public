"""Validate the combined CaO-FeO-MgO-SiO2 multiphase file.

What is validated is the MACHINERY: the combined file assembles the shipped liquid and
CEF-solid databases verbatim, pycalphad reads all eight phases, and a full multi-phase
equilibrium runs and crystallizes a silicate from the slag melt. What is NOT claimed is a
quantitative liquidus: the R&H solid minerals and the MQMQA liquid oxide endmembers are
assessed on independent absolute scales, so absolute melting temperatures and primary-phase
fields are uncalibrated (documented in PROVENANCE.md; the reference-consistency calibration
is the v0.2 step).
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))


def _load(rel, nm):
    s = importlib.util.spec_from_file_location(nm, HERE.parents[1] / "data" / rel)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def main():
    import mqmqa
    from pycalphad import Database, calculate, equilibrium, variables as v

    bc = _load("cao-feo-mgo-sio2/build_combined_dat.py", "bc")
    path = bc.build()
    db = mqmqa.Database.read(str(path))
    pdb = Database(str(path))
    phases = sorted(pdb.phases.keys())
    print("1) phases read:", phases)
    assert len(phases) == 4 + len(bc.STOICH)    # liquid, ol, opx, cpx + stoichiometric

    # 2) splice is verbatim: the liquid is the standalone file's, pair for pair and term for
    # term, and the CEF phase Gibbs equals the standalone solids database.
    liq = mqmqa.Database.read(str(HERE / "CaO-FeO-MgO-SiO2-liquid.dat"))
    pc, pl = db.phase_index("CAO-FEO-MGO-SIO2-LIQUID"), liq.phase_index("CAO-FEO-MGO-SIO2-LIQUID")
    same = all(db.pairs(pc, T) == liq.pairs(pl, T) and db.mqmx(pc, T) == liq.mqmx(pl, T)
               for T in (1000.0, 1800.0, 2400.0))
    print(f"2) liquid identical to standalone: {same}")
    s = mqmqa.Database.read(str(HERE.parents[0] / "olivine-opx-cpx" / "Olivine-Opx-Cpx-CEF.dat"))
    gc = db.cef_gibbs(db.phase_index("CLINOPYROXENE"), [1, 0.3, 0.7, 1, 1], 1800.0, per_mole_atoms=True)
    gcs = s.cef_gibbs(s.phase_index("CLINOPYROXENE"), [1, 0.3, 0.7, 1, 1], 1800.0, per_mole_atoms=True)
    print(f"   combined cpx vs standalone solids db: {abs(gc - gcs):.2e} J/mol-atom")

    # 3) primary-phase fields
    def prim(ca, fe, mg, si, Tlo=1400, Thi=2200):
        el = {"CA": ca, "FE": fe, "MG": mg, "SI": si, "O": ca + fe + mg + 2 * si}
        tot = sum(el.values())
        for Tt in np.arange(Thi, Tlo, -20.0):
            r = equilibrium(pdb, ["CA", "FE", "MG", "SI", "O"], list(pdb.phases.keys()),
                            {v.T: float(Tt), v.P: 101325, v.N: 1, v.X("CA"): el["CA"] / tot,
                             v.X("FE"): el["FE"] / tot, v.X("MG"): el["MG"] / tot,
                             v.X("SI"): el["SI"] / tot})
            sol = sorted(set(str(x) for x in r.Phase.values.ravel()
                             if x and str(x) != "CAO-FEO-MGO-SIO2-LIQUID"))
            if sol:
                return float(Tt), sol[0]
        return None, None
    print("3) crystallization (primary-phase fields):")
    for name, (ca, fe, mg, si) in [("mafic (CaO10/FeO15/MgO35/SiO40)", (.10, .15, .35, .40)),
                                   ("Ca-rich (CaO40/FeO5/MgO10/SiO45)", (.40, .05, .10, .45)),
                                   ("Fe-rich (CaO10/FeO40/MgO10/SiO40)", (.10, .40, .10, .40))]:
        T, ph = prim(ca, fe, mg, si)
        print(f"   {name}: liquidus ~{T:.0f} K, primary {ph}")


if __name__ == "__main__":
    main()
