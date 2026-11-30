"""The Ca-Fe-Mg-Si silicate solid-solution system: olivine + orthopyroxene +
clinopyroxene in one ChemSage SUBL .dat (three CEF phases sharing Fe-Mg).

  OLIVINE        (Mg,Fe)2 (Si)1 (O)4          forsterite / fayalite
  ORTHOPYROXENE  (Mg,Fe)[M1] (Mg,Fe)[M2] Si2 O6   two-site, data/olivine-opx/orthopyroxene.py
  CLINOPYROXENE  (Ca)1 (Mg,Fe)1 (Si)2 (O)6    diopside / hedenbergite

Every endmember, and every excess, is imported verbatim from the shipped single-phase
databases (data/olivine, data/olivine-opx, data/clinopyroxene): forsterite/fayalite from
Robie-Hemingway; the two-site orthopyroxene as data/olivine-opx writes it;
diopside/hedenbergite from Robie-Hemingway with the MLIP-triangulated (Fe,Mg) excess.
Nothing is refit here; the assembly only lets the three phases coexist so their Fe-Mg
exchange (K_D) can be computed. Constituents are name-sorted [Fe, Mg]. See PROVENANCE.md.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
from mqmqa.dbbuild import factsage_layout  # noqa: E402  (Thermochimica reads FactSage's layout)
D = HERE.parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# Endmember modules and the cpx excess load cleanly by unique path (no bare imports).
_ol_em = _load("oox_ol_em", D / "olivine" / "endmembers.py")
_cpx_em = _load("oox_cpx_em", D / "clinopyroxene" / "endmembers.py")
_cpx = _load("oox_cpx", D / "clinopyroxene" / "build_dat.py")
_opx = _load("oox_opx", D / "olivine-opx" / "orthopyroxene.py")

# Olivine and orthopyroxene excesses, verbatim from the shipped single-phase databases.
# (data/olivine/olivine.py and data/olivine-opx/build_dat.py rely on bare imports, so their
# constants are carried here explicitly; keep in sync with those files.)
CAL = 4.184
OL_L0, OL_L1 = 3000.0 * CAL, 1000.0 * CAL           # Wood & Kleppa 1981 subregular (J/mol)

ELEMENTS = [("CA", 40.078), ("FE", 55.845), ("MG", 24.305), ("SI", 28.085), ("O", 15.9994)]


def _fmt(x):
    return f"{x:.10E}"


def _endmember_lines(name, coeffs, stoich, ht_break=None, ht_dA=0.0, ht_dB=0.0):
    std, sqrt_c = coeffs[:6], coeffs[6]
    eq_type = 4 if sqrt_c != 0.0 else 1
    intervals = ([(6000.0, std)] if ht_break is None else
                 [(ht_break, std),
                  (6000.0, [std[0] + ht_dA, std[1] + ht_dB] + list(std[2:]))])
    lines = [f" {name}",
             f"   {eq_type}   {len(intervals)}   " + "   ".join(f"{s:.1f}" for s in stoich)]
    for t_max, cf in intervals:
        lines.append(f"   {t_max:.4f}   " + "   ".join(_fmt(v) for v in cf))
        if eq_type == 4:
            lines.append(f"   1   {_fmt(sqrt_c)}   {_fmt(0.5)}")
    return lines


def _phase_block(name, endmembers, site_ratios, constituents, em_con_idx, excess_L):
    """One SUBL phase; the mixing sublattice may sit at any position (its constituent
    list has two entries). The excess index line lists every constituent's global index;
    the reader finds the sublattice with two listed and pins the rest."""
    L = [f" {name}", " SUBL"]
    for sp, coeffs, stoich, *kw in endmembers:
        L += _endmember_lines(sp, coeffs, stoich, **(kw[0] if kw else {}))
    L.append(f"   {len(site_ratios)}")
    L.append("   " + "   ".join(f"{r:.6f}" for r in site_ratios))
    L.append("   " + "   ".join(str(len(c)) for c in constituents))
    for con in constituents:
        L.append("   " + "   ".join(con))
    for row in em_con_idx:
        L.append("   " + "   ".join(str(i) for i in row))
    n_con = sum(len(c) for c in constituents)
    L.append("   " + "   ".join(str(i) for i in [n_con] + list(range(1, n_con + 1))))
    L.append(f"   {len(excess_L)}")
    for Lv in excess_L:
        L.append("   " + "   ".join(_fmt(v) for v in (Lv, 0, 0, 0, 0, 0)))
    L.append("   0")
    return L


def phase_blocks(elements=None):
    """The OLIVINE, ORTHOPYROXENE and CLINOPYROXENE blocks for a file whose element order is
    `elements` (upper case symbols, a superset of CA, FE, MG, SI, O); ELEMENTS by default."""
    elements = elements or [e for e, _ in ELEMENTS]
    base = [e for e, _ in ELEMENTS]

    def st(v):
        amounts = dict(zip(base, v))
        return [amounts.get(e, 0.0) for e in elements]

    fo = _ol_em.gibbs_coeffs("forsterite")
    fa = _ol_em.gibbs_coeffs("fayalite")
    di = _cpx_em.gibbs_coeffs("diopside")
    hd = _cpx_em.gibbs_coeffs("hedenbergite")
    out_lines = _phase_block(
        "OLIVINE",
        [("FAYALITE", fa, st([0.0, 2.0, 0.0, 1.0, 4.0])),
         ("FORSTERITE", fo, st([0.0, 0.0, 2.0, 1.0, 4.0]))],
        [2.0, 1.0, 4.0], [["FE", "MG"], ["SI"], ["O"]],
        [[1, 2], [1, 1], [1, 1]],
        [OL_L0, OL_L1])
    out_lines += _opx.subl_block(elements)
    out_lines += _phase_block(
        "CLINOPYROXENE",
        [("HEDENBERGITE", hd, st([1.0, 1.0, 0.0, 2.0, 6.0])),
         ("DIOPSIDE", di, st([1.0, 0.0, 1.0, 2.0, 6.0]))],
        [1.0, 1.0, 2.0, 6.0], [["CA"], ["FE", "MG"], ["SI"], ["O"]],
        [[1, 1], [1, 2], [1, 1], [1, 1]],
        _cpx.EXCESS)
    return out_lines


def text():
    """The file as assembled here, before the .dat writer lays it out (the combined
    CaO-FeO-MgO-SiO2 builder splices these lines)."""
    out_lines = [" Ca-Fe-Mg-Si silicate solid solutions (olivine + opx + cpx) - open CEF "
                 "model, provenance data/olivine-opx-cpx/PROVENANCE.md",
                 f"   {len(ELEMENTS)}   3   2   4   2   0",   # n_el, n_soln=3, counts [ol, opx, cpx], n_stoich=0
                 "   " + "   ".join(e[0] for e in ELEMENTS),
                 "   " + "   ".join(f"{m:.6f}" for _, m in ELEMENTS),
                 "   6   1   2   3   4   5   6",
                 "   6   1   2   3   4   5   6"]
    out_lines += phase_blocks()
    return "\n".join(out_lines) + "\n"


def build(out=None):
    path = out or (HERE / "Olivine-Opx-Cpx-CEF.dat")
    Path(path).write_text(factsage_layout(text()), encoding="ascii")
    return path


if __name__ == "__main__":
    print("wrote", build())
