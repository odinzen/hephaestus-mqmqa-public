"""The measured CaO-FeO data under iron saturation, read from the scans in
juno/literature/oxide-slag (figures digitized on a pixel grid, tables typed from the page).

Compositions are x = x_FeO on the CaO-FeO join with total iron counted as FeO, the convention of
data/feo-sio2: a melt holding n FeO and m Fe2O3 counts n + 2m FeO. Iron-saturated melts rich in
lime carry some ferric iron (about 6 mol% Fe2O3 at lime saturation, 1550 degC); the model has
none, so that iron is folded into FeO.

FIT marks what the assessment fits, HELD what it predicts and reports.
"""
M_CAO, M_FEO, M_FE2O3 = 56.077, 71.844, 159.688


def x_feo_wt(w_cao, w_feo, w_fe2o3=0.0):
    n_ca = w_cao / M_CAO
    n_fe = w_feo / M_FEO + 2.0 * w_fe2o3 / M_FE2O3
    return n_fe / (n_ca + n_fe)


def x_feo_mol(x_cao, x_feo, x_fe2o3):
    return (x_feo + 2.0 * x_fe2o3) / (x_cao + x_feo + 2.0 * x_fe2o3)


# Larson & Chipman 1954, JOM 6, 759, Fig. 5 (p. 761): CaO-FeO-Fe2O3 at 1550 degC, lines of
# constant a(FeO) where they meet the boundary of slags in equilibrium with liquid iron.
# a(FeO) is referred to hypothetical stoichiometric FeO (their text, p. 761), so the set is
# fitted up to one offset in ln a; the composition dependence is the data. Mole fractions
# (CaO, FeO, Fe2O3) from the crossing points; sigma 0.05 in ln a (reading and drawing).
T_LC = 1823.15
# The fitted offset ln a(stoichiometric FeO reference) - ln a(model, iron-saturated melt); a
# property of the data's reference state, not of the database (assess.py fits it).
DLNA_LC = 0.1734   # refitted 2026-11-28 (was -0.0085)
LC_AFEO = [(0.9, x_feo_mol(0.1238, 0.8384, 0.0378)),
           (0.8, x_feo_mol(0.2246, 0.7222, 0.0532)),
           (0.7, x_feo_mol(0.3060, 0.6376, 0.0564)),
           (0.6, x_feo_mol(0.3775, 0.5597, 0.0628)),
           (0.5, x_feo_mol(0.4732, 0.4627, 0.0641))]
SIG_LN_A = 0.05

# Same figure: the slag saturated with both lime and liquid iron (the corner of the
# CaO + liquid iron + slag field), mole fractions 0.478 CaO, 0.461 FeO, 0.061 Fe2O3.
LIME_LIQUIDUS_FIT = [dict(src="Larson & Chipman 1954 Fig. 5", T=T_LC,
                          x=x_feo_mol(0.4783, 0.4605, 0.0612), sig=0.02)]

# Timucin & Morris 1970, ASTM STP 472, 25, Fig. 5 (p. 28): solubility of FeO in lime. The
# lime solid solution in equilibrium with liquid and metallic iron sits where each isotherm
# ends on the dashed liquid-Fe-CaOss line: 7.39, 9.00 and 11.27 wt% FeO(total) at 1400, 1300
# and 1200 degC (read +-0.2 wt%; sigma 0.005 in x also covers its ferric iron).
LIME_SOLIDUS_FIT = [dict(src="Timucin & Morris 1970 Fig. 5", T=T + 273.15,
                         x=x_feo_wt(100.0 - w, w), sig=0.005)
                    for T, w in ((1400.0, 7.39), (1300.0, 9.00), (1200.0, 11.27))]

# Tiberg & Muan 1970, Metall. Trans. 1, 435, Fig. 1 (p. 437): the solid miscibility gap at
# 1100 degC with metallic iron, its heavy outline meeting the CaO-"FeO" join at 11.8 and 67.4
# mol% FeO (Hahn's binary limits plotted on it agree). Sigma 0.015.
T_TM = 1373.15
GAP_FIT = dict(src="Tiberg & Muan 1970 Fig. 1", T=T_TM, x_lo=0.118, x_hi=0.674, sig=0.015)

# Tiberg & Muan 1970, Table III (p. 438), mixture 22: 20.1 CaO, 79.9 FeO mol%, a(FeO) =
# 0.884 +- 0.016 against the Fe/wustite equilibrium in the same furnace, i.e. relative to
# iron-saturated wustite, the solid FeO of the model. Sigma 0.03 in ln a.
SOLID_AFEO_FIT = [dict(src="Tiberg & Muan 1970 Table III no. 22", T=T_TM, x=0.799, a=0.884,
                       sig=0.03)]

# Tiberg & Muan 1970, p. 437: "A very small area of existence of a liquid phase near the
# CaO-'FeO' join at 1100 degC", so the lime-wustite-liquid eutectic lies below 1373 K.
EUTECTIC_BELOW = T_TM

# ---- held out, never fitted ----

# Gurry & Darken 1950, JACS 72, 3906, Fig. 1 (p. 3908): CaO-FeO-Fe2O3 at 1600 degC; the liquid
# saturated with lime and iron (from Fetters & Chipman 1940) at 46.0 CaO, 40.1 FeO, 13.9 Fe2O3
# wt%.
LIME_LIQUIDUS_HELD = [dict(src="Gurry & Darken 1950 Fig. 1", T=1873.15,
                           x=x_feo_wt(46.0, 40.07, 13.93), sig=0.02)]

# Timucin & Morris 1970, Fig. 6 (p. 29), the 1090 degC curve, which they take from the
# literature (Johnson & Muan 1967): lime saturated with wustite at N(FeO) = 0.098 with
# a(FeO) 0.79 and a(CaO) 0.94.
LIME_LIMIT_HELD = dict(src="Timucin & Morris 1970 Fig. 6 (1090 degC)", T=1363.15, x=0.098,
                       a_feo=0.79, a_cao=0.94)

# Schurmann and Kraume 1976, Arch. Eisenhuettenwes. 47, 327, Fig. 2a: the liquidus of the
# iron-saturated FeOn-CaO section by thermal analysis (cooling curves, pure iron crucible, argon),
# their own points only. Digitized by the round-2 collector of the held-out literature test
# (validation/literature/fit_round2.csv, fit data, not sealed). Mass fractions, total iron as
# FeO. (wt fraction CaO, T in K, primary solid). Sigma 15 K (assessment/RULE.md).
SCHURMANN_LIQUIDUS = [(w, T, "lime" if w > 0.28 else "calciowustite") for w, T in (
    (0.000, 1643.78), (0.000, 1638.02), (0.049, 1593.88), (0.049, 1584.77), (0.054, 1589.60),
    (0.088, 1554.17), (0.088, 1548.89), (0.087, 1574.08), (0.122, 1521.39), (0.123, 1514.17),
    (0.167, 1477.68), (0.168, 1470.54), (0.169, 1464.51), (0.208, 1425.94), (0.215, 1415.53),
    (0.215, 1411.16), (0.215, 1431.15), (0.223, 1434.12), (0.230, 1398.06), (0.230, 1389.51),
    (0.230, 1403.63), (0.230, 1425.56), (0.231, 1418.22), (0.230, 1410.61), (0.217, 1423.34),
    (0.290, 1607.72), (0.290, 1597.31))]
SIG_LIQUIDUS_K = 15.0
