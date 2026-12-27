"""Assemble ONE ChemSage .dat holding every candidate phase of the FeO-MgO-SiO2 diagram -
the MQMQA liquid (SUBQ), the olivine, orthopyroxene and magnesiowustite (Fe,Mg)O CEF solid
solutions (SUBL), and stoichiometric cristobalite SiO2 - so that
pycalphad can run a full multi-phase `equilibrium` on the same model our 2-D minimizer uses.
This closes the one remaining validation gap: an end-to-end check of the minimizer's stable
assemblages against an independent global solver.

The liquid and CEF blocks are spliced verbatim from the text the builders of the shipped single-
and two-phase .dat files assemble (so the energetics are identical by construction), and the .dat
writer then lays the file out as FactSage does; the stoichiometric blocks are generated from
the same solid-oxide Gibbs coefficients the minimizer uses (`solid_gibbs_coeffs`). The opx block
carries the assessed enstatite high-T entropy correction as a second Gibbs interval (see
data/olivine-opx/build_dat.py), so the file and the minimizer share identical full energetics.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
from mqmqa.dbbuild import factsage_layout  # noqa: E402

LIQ = None    # a liquid .dat in the builder's own layout to splice instead (the assessments set it)
OUT = HERE / "FeO-MgO-SiO2-combined.dat"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, HERE.parents[0] / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_feo = _load("bd_feo_comb", "feo-sio2/build_dat.py")
_mw = _load("mw_comb", "magnesiowustite/magnesiowustite.py")

# per-element stoichiometry (Fe, Mg, Si, O order) of each stoichiometric oxide solid; wustite
# and periclase are the ends of the magnesiowustite solution
STOICH = [
    ("CRISTOBALITE", _feo.OXIDES["SiO2"], [0.0, 0.0, 1.0, 2.0]),
]


def _stoich_block(name, ox, elems):
    """One ChemSage stoichiometric-phase block, Gibbs eq. type 1 (single interval, six
    coefficients on the (1, T, T*lnT, T^2, T^3, 1/T) basis, no additional terms)."""
    A, B, C, D, E, F = _feo.solid_gibbs_coeffs(ox["dHf"], ox["S298"], ox["a"], ox["b"], ox["c"])
    lines = [f" {name}"]
    lines.append("   1   1   " + "   ".join(f"{e:.6f}" for e in elems))
    lines.append(f"  6000.0000   " + "   ".join(f"{v:.12E}" for v in (A, B, C, D, E, F)))
    return lines


def text():
    """The combined file as assembled here, before the .dat writer lays it out."""
    liq = (LIQ.read_text() if LIQ else _load("fms_liq_comb", "feo-mgo-sio2/build_dat.py").build()).splitlines()
    opx = _load("oo_comb", "olivine-opx/build_dat.py").build().splitlines()
    # both carry a 6-line header (name, counts, elements, masses, gibbs, excess)
    liq_block = liq[6:]
    cef_blocks = opx[6:]  # OLIVINE + ORTHOPYROXENE SUBL blocks

    out = [
        " System FeO-MgO-SiO2 combined liquid + olivine + opx + magnesiowustite + cristobalite"
        " (iron saturated; provenance data/feo-mgo-sio2/PROVENANCE.md)",
        f"    4    4    3    2    4    2    {len(STOICH)}",  # 4 el, 4 soln (liquid 3, ol 2, opx 4, mw 2), stoich
        liq[2],  # elements  Fe Mg Si O
        liq[3],  # masses
        liq[4],  # gibbs coeff idxs   6 1 2 3 4 5 6
        liq[5],  # excess coeff idxs  6 1 2 3 4 5 6
    ]
    out += liq_block
    out += cef_blocks
    out += _mw.subl_block(["FE", "MG", "SI", "O"])
    for name, ox, elems in STOICH:
        out += _stoich_block(name, ox, elems)
    return "\n".join(out) + "\n"


def build():
    OUT.write_text(factsage_layout(text()), encoding="ascii")
    print(f"wrote {OUT}")
    return OUT


if __name__ == "__main__":
    build()
