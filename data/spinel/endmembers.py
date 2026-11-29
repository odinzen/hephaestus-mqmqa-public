"""Spinel MgAl2O4 and hercynite FeAl2O4 endmember Gibbs energies.

Assembled the project's way, from open reference data:
 - MgAl2O4 formation enthalpy from the binary oxides, Navrotsky & Kleppa 1968 (oxide-melt
   solution calorimetry, dHf_ox = -36.4845 kJ/mol), plus MgO and Al2O3 from CODATA/the
   shipped builders: dHf(MgAl2O4) = dHf(MgO) + dHf(Al2O3) + dHf_ox.
 - FeAl2O4 (hercynite) dHf, S298 from the TKV evaluation (-1982.38 kJ, 106.27 J/K).
 - MgAl2O4 S298 = 80.63 J/K (measured third-law value).
 - Cp(T) of both by Neumann-Kopp from the shipped oxide Cp models (MgO/FeO + Al2O3), the
   Maier-Kelley form Cp = a + b*T + c*T^-2. (NK reproduces the TKV FeAl2O4 Cp298 to ~5 J/K.)

Standalone module (its own gibbs_coeffs) to keep the shared build_dat sys.modules collision
out of the test process; self-test in __main__.
"""
import math

T0 = 298.15

# Neumann-Kopp Cp = component-oxide Cp sums (from data/mgo-sio2, feo-sio2, cao-al2o3 builders)
_MGO = dict(a=48.2425, b=0.003906019, c=-1108200.0)
_FEO = dict(a=50.663, b=0.008711283, c=-313381.0)
_AL2O3 = dict(a=115.0182, b=0.01179888, c=-3506190.0)

# Hercynite keeps TKV's enthalpy. Elrefaie & Smeltzer's EMF (Metall. Trans. B 14 (1983) 85, cell C,
# 1123-1423 K) makes it 13.3-13.6 kJ less stable against iron-saturated wustite + corundum. A shift of
# +13.45 kJ onto that EMF was on the private branch from 2026-11-18 and taken out on Michael's word on
# 2026-11-23, after part of its support proved wrong. The FeO-Al2O3 diagram alone prefers +7 to +8 kJ
# (data/feo-al2o3/PROVENANCE.md).
ENDMEMBERS = {
    "spinel": dict(  # MgAl2O4
        dHf=-601500.0 + -1675692.0 + -36484.5, S298=80.63,
        a=_MGO["a"] + _AL2O3["a"], b=_MGO["b"] + _AL2O3["b"], c=_MGO["c"] + _AL2O3["c"]),
    "hercynite": dict(  # FeAl2O4
        dHf=-1982380.0, S298=106.27,
        a=_FEO["a"] + _AL2O3["a"], b=_FEO["b"] + _AL2O3["b"], c=_FEO["c"] + _AL2O3["c"]),
}

# The spinel solid solution's nonstoichiometry (species AL8_3O4 and MG4O4 of the RKMP SPINEL
# phase), assessed in data/mgo-al2o3 (PROVENANCE.md there), shared by every file with a spinel.
# Defect alumina Al8/3O4, the 3 Mg = 2 Al + vacancy end of spinel (gamma-alumina composition):
# 4/3 corundum plus DEFECT_ALUMINA_DH, and DEFECT_ALUMINA_DS beyond S_INT, the entropy of random
# Al and vacancies on its one A site. The enthalpy rests on the defect-spinel calorimetry
# (Navrotsky et al. 1986; McHale et al. 1997, coarse gamma-Al2O3 13.4 +- 2.0 kJ per Al2O3).
# MG4O4 is 4 periclase in the spinel lattice, the MgO-rich range.
R = 8.3145                        # the ChemSage value the .dat files are written on
S_INT = -R * (2.0 / 3.0 * math.log(2.0 / 3.0) + 1.0 / 3.0 * math.log(1.0 / 3.0))
_COR = dict(dHf=-1675692.0, S298=50.92, **_AL2O3)       # corundum, data/cao-al2o3 AL2O3_SOLID
_PER = dict(dHf=-601500.0, S298=26.95, **_MGO)          # periclase, data/mgo-sio2 OXIDES["MgO"]
DEFECT_ALUMINA_DH, DEFECT_ALUMINA_DS = 19922.0, 1.95518
MGO_EXCESS_DH, MGO_EXCESS_DS = 119280.0, 39.3281
# MGAL2O4-AL8_3O4 interaction, a + b T (J); the Fe-defect term belongs to data/feo-al2o3
SPINEL_MG_DEFECT_L = (4362.65, 10.4209)
ENDMEMBERS["defect_alumina"] = dict(
    dHf=4.0 / 3.0 * _COR["dHf"] + DEFECT_ALUMINA_DH,
    S298=4.0 / 3.0 * _COR["S298"] + S_INT + DEFECT_ALUMINA_DS,
    **{k: 4.0 / 3.0 * _COR[k] for k in ("a", "b", "c")})
ENDMEMBERS["mgo_excess"] = dict(
    dHf=4.0 * _PER["dHf"] + MGO_EXCESS_DH, S298=4.0 * _PER["S298"] + MGO_EXCESS_DS,
    **{k: 4.0 * _PER[k] for k in ("a", "b", "c")})


def cp(name, T):
    d = ENDMEMBERS[name]
    return d["a"] + d["b"] * T + d["c"] * T ** -2


def gibbs_coeffs(name):
    """Term-basis coefficients [c0..c6] on (1, T, T*lnT, T^2, T^3, 1/T, T^0.5); the T^3 and
    T^0.5 terms are zero for a three-term Maier-Kelley Cp."""
    d = ENDMEMBERS[name]
    a, b, c, dHf, S = d["a"], d["b"], d["c"], d["dHf"], d["S298"]
    c0 = dHf - a * T0 - 0.5 * b * T0 ** 2 + c / T0
    c1 = a - S + a * math.log(T0) + b * T0 - 0.5 * c / T0 ** 2
    return [c0, c1, -a, -0.5 * b, 0.0, -0.5 * c, 0.0]


def gibbs(name, T):
    c = gibbs_coeffs(name)
    return c[0] + c[1] * T + c[2] * T * math.log(T) + c[3] * T * T + c[5] / T


def _gibbs_direct(name, T):
    d = ENDMEMBERS[name]
    a, b, c = d["a"], d["b"], d["c"]
    H = lambda t: a * t + 0.5 * b * t * t - c / t
    Sf = lambda t: a * math.log(t) + b * t - 0.5 * c * t ** -2
    return d["dHf"] + H(T) - H(T0) - T * (d["S298"] + Sf(T) - Sf(T0))


if __name__ == "__main__":
    print("Cp(298):", {n: round(cp(n, T0), 2) for n in ENDMEMBERS},
          "(TKV FeAl2O4 123.55)")
    print("dHf kJ:", {n: round(ENDMEMBERS[n]["dHf"] / 1000, 1) for n in ENDMEMBERS})
    worst = max(abs(gibbs(n, T) - _gibbs_direct(n, T))
                for n in ENDMEMBERS for T in (400.0, 900.0, 1500.0, 2000.0))
    print(f"gibbs coeff vs direct: {worst:.2e} J -> {'PASS' if worst < 1e-6 else 'FAIL'}")
