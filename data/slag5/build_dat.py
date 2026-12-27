"""Write the CaO-FeO-MgO-Al2O3-SiO2 slag database under iron saturation (ChemSage .dat): the MQMQA
liquid of liquid.py and every solid of solids.py, element order Ca, Fe, Mg, Al, Si, O.

The same file serves every subsystem: an equilibrium with some oxides absent runs on it with those
elements at zero, so a ternary is computed with exactly the functions the five-oxide file ships.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "python"))

from mqmqa import dbbuild      # noqa: E402
import liquid                  # noqa: E402
import solids                  # noqa: E402

OUT = HERE / "CaO-FeO-MgO-Al2O3-SiO2.dat"


def build(out=None, si_group=2, new=None, oxides=None, air=False):
    """`new` adds trial ternary terms (the assessments); `oxides` writes a liquid of fewer oxides
    with the same six elements and every solid; `air` adds Ca12Al14O33, stable only with water,
    for experiments run in air."""
    lq = dbbuild.write_dat(liquid.spec(oxides or liquid.ORDER, si_group=si_group, new=new)).splitlines()
    head = lq[1].split()
    elements = [e.upper() for e in lq[2].split()]
    if oxides:
        # keep the five-oxide element list even when the liquid has fewer cations
        full = dbbuild.write_dat(liquid.spec(liquid.ORDER)).splitlines()
        lq[2], lq[3] = full[2], full[3]
        elements = [e.upper() for e in full[2].split()]
        lq = _pad_liquid(lq, elements)
    sols = solids.solution_blocks(elements)
    comp_lines, n_comp = solids.compound_lines(elements, air=air)
    counts = [head[2]] + [str(n) for _, n, _ in sols]
    lines = [lq[0].replace("open oxide-slag database", "iron-saturated slag database"),
             f"    {len(elements)}    {1 + len(sols)}    " + "    ".join(counts) + f"    {n_comp}"]
    lines += lq[2:]
    for _, _, block in sols:
        lines += block
    lines += comp_lines
    path = out or OUT
    Path(path).write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def _pad_liquid(lq, elements):
    raise NotImplementedError("subset liquids are written as five-oxide files with absent elements")


if __name__ == "__main__":
    print("wrote", build())
