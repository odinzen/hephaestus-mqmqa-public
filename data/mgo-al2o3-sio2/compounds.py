"""The ternary compounds of MgO-Al2O3-SiO2 at 1 atm: cordierite and sapphirine.

Cordierite Mg2Al4Si5O18 is Robie & Hemingway's (1995, p. 334) high-temperature table, read twice
from the page (rh1995_cordierite.csv), fitted to the same Cp form and with the same weights as
the shipped anorthite and calcium silicates (data/cao-sio2/silicates.py `fit`). Their formation
enthalpy rests on solution calorimetry (Charlu, Newton & Kleppa 1975 is one of the sources).

Sapphirine Mg7Al18Si3O40 (Keith & Schairer's 7:9:3) has a measured enthalpy but no measured
entropy or heat capacity. Charlu et al. (Table 2, read twice) give its formation from the oxides at
970 K and that of cordierite and spinel on the same calorimeter; taken as the reaction
0.6 cordierite + 5.8 spinel + 2 corundum = sapphirine they give +2.02 kcal (+8.43 kJ), which is
put on the shipped cordierite, spinel and corundum, so the calorimeter's oxide reference cancels.
The reaction's heat capacity is taken as zero (Neumann-Kopp on the reaction); its entropy is the
one parameter set by Keith & Schairer's invariants (assessment/RULE.md).
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_sil = _load("mas_ca_silicates", HERE.parent / "cao-sio2" / "silicates.py")
_sp = _load("mas_spinel", HERE.parent / "spinel" / "endmembers.py")
_ca = _load("mas_cao_al2o3", HERE.parent / "cao-al2o3" / "build_dat.py")

CORDIERITE = _sil.fit(_sil.read_table(HERE / "rh1995_cordierite.csv")["Mg2Al4Si5O18"])

KCAL = 4184.0
# Charlu, Newton & Kleppa 1975 Table 2, dH from the oxides at 970 K, kcal: sapphirine 7:9:3 from
# the 7:9:3 and 4:5:2 pellets (mean), cordierite synthetic, spinel synthetic
DH_OX = dict(sapphirine=(-38.84 + -38.58) / 2, cordierite=-15.87, spinel=-5.38)
SAPPH_RXN = (0.6, 5.8, 2.0)                    # cordierite, spinel, corundum
SAPPH_DH = (DH_OX["sapphirine"] - SAPPH_RXN[0] * DH_OX["cordierite"]
            - SAPPH_RXN[1] * DH_OX["spinel"]) * KCAL
# entropy of the reaction, J/K, set by invariants X and W (assessment/assess.py) on the liquid
# with the Mg-Si-with-Al term in data/slag5/liquid.py (X +131.70, W +131.47)
SAPPH_DS = 131.58


def sapphirine(ds=None):
    """Haas-Fisher dict of sapphirine for a reaction entropy ds (J/K)."""
    parts = ((SAPPH_RXN[0], dict(CORDIERITE)), (SAPPH_RXN[1], dict(_sp.ENDMEMBERS["spinel"], d=0.0)),
             (SAPPH_RXN[2], dict(_ca.AL2O3_SOLID, d=0.0)))
    out = {k: sum(n * p[k] for n, p in parts) for k in ("dHf", "S298", "a", "b", "c", "d")}
    out["dHf"] += SAPPH_DH
    out["S298"] += SAPPH_DS if ds is None else ds
    return out


# name: (element amounts, Haas-Fisher dict), the layout of data/slag5/solids.py COMPOUNDS
COMPOUNDS = {
    "CORDIERITE": (dict(MG=2.0, AL=4.0, SI=5.0, O=18.0), CORDIERITE),
    "SAPPHIRINE": (dict(MG=7.0, AL=18.0, SI=3.0, O=40.0), sapphirine()),
}
