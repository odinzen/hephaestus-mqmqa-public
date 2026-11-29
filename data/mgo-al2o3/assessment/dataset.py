"""The measured MgO-Al2O3 data, as read from the papers in Juno (literature/oxide-slag,
literature/Refractory-Oxides, literature/Spinels). Temperatures K as printed (+273.15), no scale
conversion. HELD marks data kept out of the fit and only predicted.

Alper, McNally, Ribbe & Doman 1962, J. Am. Ceram. Soc. 45, 263-268 (scan, read from the page
images). Liquidus Table I (p. 265, "corrected values", optical pyrometer, +-15 C stated, p. 264);
periclase and spinel solid solution from Table II and the text (pp. 265-268): periclase holds at
most 18 wt% Al2O3 ("region 82 to 83% MgO"), 6-7 wt% at 2365 C and 12.5 wt% at 2125 C (cell
dimensions of quenched 90 and 85% MgO), about 2 wt% after 6 h at 1680 C; spinel holds at most
39 wt% MgO, 31 wt% at 1680 C (refractive index). Eutectic 1995 C at 45 wt% MgO, spinel 2105 C.

Fujii, Nagasaka & Hino 2000, ISIJ Int. 40, 1059-1066, Table 4 (p. 1064): spinel boundaries by
diffusion couples, mol% Al2O3. Table 5: MgO and Al2O3 activities in spinel (held out).
Table 2: Gibbs energies of spinel formation from the oxides (held out, compared).

Rankin & Merwin 1916, J. Am. Chem. Soc. 38, 568-588, p. 572: spinel 2135 +- 20 C, MgO-spinel
eutectic 2030 +- 20 C at 45 wt% MgO, spinel-corundum eutectic 1925 +- 40 C. They call every
mixture's melting point unsatisfactory (dotted lines in their Fig. 2). Their eutectic liquid at
98 wt% Al2O3 is not used: 2 wt% MgO can lower the liquidus of corundum by about 20 K, not 125 K,
whatever the liquid's interactions, since a dilute solute lowers it by R T^2 x / dH_fus alone.

Fischer & Hoffmann 1955, Arch. Eisenhuttenw. 26, 63-69, Tafel 6 (p. 67): spinel saturated with
corundum at 1500 C holds 80.5 wt% Al2O3 (19.5 wt% MgO), from lattice constants. Their EMF is a
diffusion potential they interpret only qualitatively (p. 69), so it is not used. Held out.

Navrotsky et al. 1986 defect spinel calorimetry, (1-x)MgAl2O4-xAl8/3O4, heats of solution in
2PbO-B2O3 near 978 K, as replotted by McHale, Navrotsky & Perrotta 1997, J. Phys. Chem. B 101,
603, Fig. 6 (p. 608), digitized from the page image (+-0.3 kJ read error; error bars about +-1 kJ).
The original paper is not in Juno. McHale et al. give corundum's heat of solution in that solvent,
+30.9 +- 0.5 kJ/mol, and coarse gamma-Al2O3 at +13.4 +- 2.0 kJ/mol above corundum (p. 608).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase_diagram import x_from_mol_al2o3 as xm, x_from_wt_mgo as xw   # noqa: E402

K = 273.15

# Liquidus: (T_K, sigma_K, x_liquid, primary phase)
LIQUIDUS = [dict(src="Alper 1962 Table I", T=t + K, sig=20.0, x=xw(w), phase=p, held=False)
            for w, t, p in [(90, 2790, "PERICLASE"), (85, 2700, "PERICLASE"),
                            (75, 2515, "PERICLASE"), (70, 2450, "PERICLASE"),
                            (60, 2290, "PERICLASE"), (40, 2040, "SPINEL"), (33, 2075, "SPINEL")]]

# Eutectics: liquid composition (None = not used), the two solids, and their measured compositions
EUTECTICS = [
    dict(src="Alper 1962", T=1995 + K, sig=15.0, x=xw(45), solids=("PERICLASE", "SPINEL"),
         x_solid={"PERICLASE": (xw(82.0), xw(80.5)), "SPINEL": (xw(39.0), xw(37.5))}, held=False),
    dict(src="Rankin & Merwin 1916", T=2030 + K, sig=20.0, x=xw(45), solids=("PERICLASE", "SPINEL"),
         x_solid={}, held=True),
    dict(src="Rankin & Merwin 1916", T=1925 + K, sig=40.0, x=None, solids=("SPINEL", "CORUNDUM"),
         x_solid={}, held=False),
]
# x_solid values are (measured x, x one sigma away), so sigma is their difference

# Congruent melting of spinel
SPINEL_MELTING = [dict(src="Alper 1962", T=2105 + K, sig=15.0, held=False),
                  dict(src="Rankin & Merwin 1916", T=2135 + K, sig=20.0, held=True)]

# Solid-solid boundaries: phase, coexisting phase, T, measured x of `phase`, sigma in x
BOUNDARIES = []
for T, lo, hi in [(1700.0, 48.4, 57.5), (1800.0, 47.3, 61.1), (1873.0, 47.5, 62.3),
                  (1900.0, 46.5, 64.2)]:
    sig = xm(51.0) - xm(50.0)                       # 1 mol% Al2O3
    BOUNDARIES += [dict(src="Fujii 2000 Table 4", phase="SPINEL", other="PERICLASE", T=T,
                        x=xm(lo), sig=sig, held=T == 1873.0),
                   dict(src="Fujii 2000 Table 4", phase="SPINEL", other="CORUNDUM", T=T,
                        x=xm(hi), sig=sig, held=T == 1873.0)]
BOUNDARIES += [
    dict(src="Fischer & Hoffmann 1955", phase="SPINEL", other="CORUNDUM", T=1773.15, x=xw(19.5),
         sig=xw(17.5) - xw(19.5), held=True),
    dict(src="Alper 1962", phase="SPINEL", other="PERICLASE", T=1680 + K, x=xw(31.0),
         sig=xw(29.5) - xw(31.0), held=True),
    dict(src="Alper 1962", phase="PERICLASE", other="SPINEL", T=1680 + K, x=xw(98.0),
         sig=xw(97.0) - xw(98.0), held=False),
]

# Periclase solidus: periclase composition in equilibrium with the liquid
PERICLASE_SOLIDUS = [dict(src="Alper 1962", T=2365 + K, x=xw(93.5), sig=xw(92.5) - xw(93.5)),
                     dict(src="Alper 1962", T=2125 + K, x=xw(87.5), sig=xw(86.0) - xw(87.5))]

# Defect spinel calorimetry: (x of Al8/3O4, heat of solution kJ per 4 O)
DH_SOLN = [(0.0, 61.05), (0.1, 57.0), (0.2, 52.9), (0.3, 49.6), (0.4, 46.15), (0.5, 41.0),
           (0.55, 36.1), (0.6, 36.9), (0.65, 33.6)]
DH_SOLN_SIG = 1.0
DH_SOLN_CORUNDUM = 30.9          # kJ per Al2O3, McHale et al. 1997
GAMMA_AL2O3 = (13.4, 2.0)        # kJ per Al2O3 above corundum, coarse gamma (McHale et al. 1997)

# Held out. Fujii 2000 Table 5: (T, mol% Al2O3, a_Al2O3, a_MgO); * MgO and ** Al2O3 saturated
ACTIVITIES = [(1800, 47.3, 0.032, 0.917), (1801, 48.0, 0.257, 0.109), (1801, 48.1, 0.293, 0.076),
              (1802, 50.0, 0.416, 0.091), (1798, 52.5, 0.682, 0.052), (1799, 54.8, 0.786, 0.040),
              (1801, 57.3, 0.884, 0.023), (1800, 61.1, 1.020, 0.019),
              (1873, 47.0, 0.034, 0.954), (1874, 47.9, 0.218, 0.181), (1871, 53.8, 0.754, 0.048),
              (1874, 57.3, 0.852, 0.034), (1875, 58.5, 0.937, 0.029), (1873, 63.4, 0.991, 0.019)]
# Fujii 2000 Table 2, Gibbs energy of MgO + Al2O3 = MgAl2O4: (T, kJ)
DG_SPINEL = [(1700, -41.68), (1651, -43.91), (1850, -55.35), (1850, -47.52), (1749, -46.34),
             (1798, -44.86), (1798, -50.86)]
