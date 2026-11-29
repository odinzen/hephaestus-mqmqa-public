"""The measured FeO-Al2O3 data the assessment is scored against, with the held-out split.

Fischer & Hoffmann 1956, Arch. Eisenhuettenwes. 27, 343-346, doi 10.1002/srin.195601412.
  Tafel 1 (p. 344): thermal analysis, two heating and two cooling curves per sample, under argon;
  iron crucibles to 10 wt% Al2O3 (iron saturated, metallic Fe seen in the sections), pure alumina
  crucibles above. Pt/PtRh thermocouples to 1500 C, PtRh18 above, calibrated before and after each
  run. Invariants from the text (p. 344 and Zusammenfassung p. 346): wustite + hercynite eutectic at
  1330 C and about 5 wt% (abstract) or 6 wt% (summary) Al2O3; hercynite melts at 1780 C; spinel
  solid solution + corundum eutectic at 65.0 wt% Al2O3 and 1750 C, the spinel there holding up to
  64.2 wt% Al2O3. Corundum dissolves 1.5 wt% FeO at 1500 C and 6.5 wt% at 1750 C.
  Uncertainty assigned here: 5 K to 1500 C, 10 K above (rhodium/molybdenum furnace, PtRh18).

Fischer & Hoffmann 1955, Arch. Eisenhuettenwes. 26, 43-50, doi 10.1002/srin.195502017, p. 50:
  dG(FeO + Al2O3 = FeAl2O4, 1773 K) = -7500 to -15000 cal/mol from E = 0.27 V with an estimated
  transference-number difference of 0.2 to 0.4. A bound, used only as a check (Michael 2026-11-18).

Elrefaie & Smeltzer 1983, Metall. Trans. B 14, 85-93, doi 10.1007/bf02670873.
  Table II (p. 87): cell C, Fe + hercynite + alumina against Fe + wustite, E(mV) = 142 - 0.016 T,
  1123-1423 K, standard deviation 1 mV, so dG(FeO + Al2O3 = FeAl2O4) = -2 F E against the iron-
  saturated wustite this database's FeO is. Cell B (Fe + wustite + spinel against Fe + wustite):
  E = -13 + 0.018 T mV. Table III (p. 89): EPMA iron cation fractions of coexisting phases; text p. 90:
  wustite of the Fe + wustite + spinel coexistence holds 0.35, 0.45 and 0.55 mol% Al2O3 at 1273,
  1423 and 1573 K; alumina coexisting with spinel and Fe holds xi_Fe = 0.011 at 1273-1573 K; the
  spinel against alumina is stoichiometric below about 1600 K.

Atlas & Sumida 1958, J. Am. Ceram. Soc. 41, 150-160, doi 10.1111/j.1151-2916.1958.tb13532.x.
  Table VII (p. 160): first liquid at 1330 C for FeO + 5, 10 and 15 wt% Al2O3 (no Fe3O4), the
  wustite + spinel solidus, from another laboratory. Not fitted, but the same temperature as the
  Fischer & Hoffmann eutectic, which is.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase_diagram import x_of_wt   # noqa: E402

K = 273.15
F = 96485.33212


def _sig(t_c):
    return 5.0 if t_c <= 1500.0 else 10.0


# Tafel 1 liquidus points: (sample, wt% Al2O3, liquidus C, primary solid). The primary solid is
# read from Bild 1: wustite to 4.8 wt%, spinel to 62.6 wt%, corundum beyond the 65 wt% eutectic.
_T1 = [(1, 0.0, 1371, "WUSTITE"), (5, 2.1, 1361, "WUSTITE"), (6, 2.4, 1358, "WUSTITE"),
       (7, 2.6, 1355, "WUSTITE"), (8, 3.5, 1349, "WUSTITE"), (9, 4.4, 1344, "WUSTITE"),
       (10, 4.8, 1336, "WUSTITE"), (12, 5.7, 1354, "SPINEL"), (14, 7.5, 1393, "SPINEL"),
       (15, 10.0, 1451, "SPINEL"), (16, 23.6, 1600, "SPINEL"), (17, 30.5, 1648, "SPINEL"),
       (18, 33.1, 1670, "SPINEL"), (19, 39.7, 1710, "SPINEL"), (20, 47.2, 1740, "SPINEL"),
       (21, 54.4, 1765, "SPINEL"), (22, 57.2, 1770, "SPINEL"), (23, 58.7, 1780, "SPINEL"),
       (26, 62.6, 1765, "SPINEL"), (28, 66.5, 1780, "CORUNDUM")]

# Left out of every fit: every other spinel-field liquidus point. Looked at in choosing between fits, so
# not a clean held-out set (PROVENANCE.md).
HELD_OUT_SAMPLES = {14, 16, 18, 20, 22}

LIQUIDUS = [dict(id=f"fischer_hoffmann1956:T1:{n}", wt=w, x=x_of_wt(w), T=t + K, sigT=_sig(t),
                 solid=s, held_out=n in HELD_OUT_SAMPLES) for n, w, t, s in _T1]

# Invariants (Fischer & Hoffmann 1956 text). The eutectic composition carries the 5 vs 6 wt% spread.
INVARIANTS = [
    dict(id="fh1956:eutectic_wus_sp", kind="eutectic", solids=("WUSTITE", "SPINEL"),
         T=1330 + K, sigT=5.0, x=x_of_wt(5.5), sigx=x_of_wt(6.5) - x_of_wt(5.5)),
    dict(id="fh1956:hercynite_melting", kind="congruent", solids=("SPINEL",),
         T=1780 + K, sigT=10.0, x=x_of_wt(58.65)),
    dict(id="fh1956:eutectic_sp_cor", kind="eutectic", solids=("SPINEL", "CORUNDUM"),
         T=1750 + K, sigT=10.0, x=x_of_wt(65.0), sigx=x_of_wt(66.0) - x_of_wt(65.0)),
]


def dg_hercynite_e83(T):
    """dG(FeO + Al2O3 = FeAl2O4), J/mol, Elrefaie & Smeltzer cell C."""
    return -2.0 * F * (0.142 - 0.016e-3 * T)


# The cell's 1 mV scatter is 0.19 kJ; 1 kJ is assigned for the systematic error of a 120 mV cell.
HERCYNITE_DG = [dict(id=f"elrefaie_smeltzer1983:cellC:{T:.0f}", T=T, dG=dg_hercynite_e83(T),
                     sig=1000.0, held_out=False) for T in (1123.0, 1273.0, 1423.0)]

CAL = 4.184
FH1955_BOUND = dict(id="fischer_hoffmann1955:dG_1773", T=1773.0,
                    lo=-15000.0 * CAL, hi=-7500.0 * CAL)

# Solubilities, as AlO1.5 cation fraction x in the saturated phase.
# Al2O3 in wustite of Fe + wustite + spinel: mol% Al2O3 -> cation fraction 2m / (100 + m).
_WUS = [(1273.0, 0.35, False), (1423.0, 0.45, False), (1573.0, 0.55, True)]
WUSTITE_SOL = [dict(id=f"elrefaie_smeltzer1983:wustite:{T:.0f}", T=T, x=2 * m / (100.0 + m),
                    sigx=0.3 * 2 * m / (100.0 + m), held_out=h) for T, m, h in _WUS]
# Iron in alumina coexisting with spinel: xi_Fe = 0.011 (Elrefaie & Smeltzer, 1273-1573 K) and the
# FeO solubility of Fischer & Hoffmann 1956 (1.5 wt% at 1773 K, 6.5 wt% at 2023 K).
CORUNDUM_SOL = [
    dict(id="elrefaie_smeltzer1983:alumina:1273", T=1273.0, x=1 - 0.011, sigx=0.004, held_out=False),
    dict(id="elrefaie_smeltzer1983:alumina:1573", T=1573.0, x=1 - 0.011, sigx=0.004, held_out=True),
    dict(id="fh1956:alumina:1773", T=1773.0, x=x_of_wt(98.5), sigx=0.006, held_out=False),
    dict(id="fh1956:alumina:2023", T=2023.0, x=x_of_wt(93.5), sigx=0.012, held_out=False),
]
# Spinel against corundum: 64.2 wt% Al2O3 at 2023 K; at 1773 K "within measuring accuracy zero"
# (X-ray lattice constant, Fischer & Hoffmann 1956 p. 346), scored as an upper bound of 3 wt% excess.
SPINEL_SOL = [dict(id="fh1956:spinel:1773", T=1773.0, x=2.0 / 3.0, sigx=0.005, held_out=False,
                   upper=x_of_wt(61.65)),
              dict(id="fh1956:spinel:2023", T=2023.0, x=x_of_wt(64.2), sigx=0.01, held_out=False)]

# Solidus of the wustite + spinel eutectic, Atlas & Sumida Table VII. Not fitted; the fitted Fischer &
# Hoffmann eutectic has the same temperature.
ATLAS_SUMIDA_SOLIDUS = [dict(id=f"atlas_sumida1958:T7:{w}wt", wt=w, x=x_of_wt(w), T=1330 + K,
                             sigT=5.0) for w in (5.0, 10.0, 15.0)]
