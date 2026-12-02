#ifndef MQMQA_H
#define MQMQA_H

/* Public C API for the MQMQA core.
 *
 * The energy terms are a C translation of pycalphad's ModelMQMQA
 * (pycalphad/models/model_mqmqa.py, MIT License; notice in NOTICE and README.md),
 * which implements Pelton, Chartrand, Eriksson, Metall. Mater. Trans. A 32 (2001) 1409
 * and Poschmann, Bajpai, Fitzpatrick, Piro, Calphad 75 (2021) 102341.
 */

#ifdef _WIN32
#define MQMQA_API __declspec(dllexport)
#else
#define MQMQA_API
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* Engine version, recorded in the header of every file the writers produce. */
#define HEPHAESTUS_VERSION "0.8.1"
MQMQA_API const char *mqmqa_version(void);

/* Gas constant R (J/mol/K). Three values are in use, each matching the data it came
 * with: 8.3145 (CALPHAD: the ChemSage and TDB databases, Thermo-Calc, pycalphad),
 * 8.31451 (SGTE unary data and XTDB), 8.314462618 (exact SI, CODATA 2018: NASA and
 * Cantera gas data). Every calculation reads one engine-wide setting through
 * mqmqa_gas_constant: in the default MQMQA_R_AS_ASSESSED mode each database uses its
 * own value; the other modes force one value everywhere. The setting governs
 * calculations only; database building and the writers never depend on it. */
enum {
    MQMQA_R_AS_ASSESSED = 0,
    MQMQA_R_CALPHAD = 1,        /* 8.3145 */
    MQMQA_R_SGTE = 2,           /* 8.31451 */
    MQMQA_R_SI = 3              /* 8.314462618 */
};

/* Select the mode; returns 0, or -1 (and changes nothing) for an unknown mode. */
MQMQA_API int mqmqa_set_gas_constant(int mode);
MQMQA_API int mqmqa_gas_constant_mode(void);
/* The value of MQMQA_R_CALPHAD, _SGTE or _SI; NaN otherwise. */
MQMQA_API double mqmqa_gas_constant_choice(int choice);
/* The R a calculation uses for data whose own value is `own`: `own` itself in the
 * as-assessed mode, the forced value otherwise. */
MQMQA_API double mqmqa_gas_constant(double own);

/* How the G-code Chi variables of a reciprocal SUBQ phase weight the quadruplets that
 * pair the fixed ion with another ion of its sublattice. PUBLISHED, the default, is 0.5
 * (Lambotte and Chartrand, J. Chem. Thermodyn. 43 (2011) 1678, Eq A.9; Poschmann et
 * al., Calphad 75 (2021) 102341, Eq 22). PYCALPHAD is 1.0, as pycalphad's
 * ModelMQMQA._Chi_mix evaluates them, for comparing with pycalphad. Engine-wide, read
 * at every evaluation; no other phase type or term depends on it. */
enum {
    MQMQA_CHI_PUBLISHED = 0,
    MQMQA_CHI_PYCALPHAD = 1
};

/* Select the convention; returns 0, or -1 (and changes nothing) for an unknown one. */
MQMQA_API int mqmqa_set_chi_convention(int convention);
MQMQA_API int mqmqa_chi_convention(void);

/* Where a loaded database's R comes from. Each database (mqmqa_db_R_*, xtdb_R_*,
 * mqmqa_gas_R_*) reports its value and source:
 *   FILE        the file states R (a TDB FUNCTION R, an XTDB TPfun R, the gas-constant
 *               line a Hephaestus-written .dat carries in its title);
 *   INFERRED    R is not stated, but the expressions use one gas-constant literal
 *               (8.314...) consistently;
 *   CONVENTION  neither: the value the engine has always used for that format;
 *   DECLARED    the user declared the value for a database that does not state it;
 *   OVERRIDE    a forced mode is active and overrides the database's own value. */
enum {
    MQMQA_R_SRC_FILE = 0,
    MQMQA_R_SRC_INFERRED = 1,
    MQMQA_R_SRC_CONVENTION = 2,
    MQMQA_R_SRC_DECLARED = 3,
    MQMQA_R_SRC_OVERRIDE = 4
};

/* The R the condensed engine uses for data on the CALPHAD convention (8.3145 unless a
 * forced mode says otherwise). */
MQMQA_API double mqmqa_R(void);

/* Ideal binary configurational entropy, -R (x ln x + (1-x) ln(1-x)), J/mol/K.
 * Placeholder quantity used to check the toolchain against a hand value. */
MQMQA_API double mqmqa_ideal_entropy_binary(double x);

/* MQMQA reference (pair) energy, J per mole of quadruplets, following Poschmann
 * 2021 / Pelton 2001:
 *
 *   G_ref = sum over MQMG pairs (a/x) of  (G_ax / stoich_ax) *
 *             sum over quadruplets q of  X[q] * n_a(q) * n_x(q) / (2 Z(a, q))
 *
 * where n_a(q) is how many of the quadruplet's two cation slots hold cation a
 * (0, 1, or 2), n_x(q) likewise for anion x, and Z(a, q) is the reference
 * coordination of pair a/x in quadruplet q, mqmqa_reference_z.
 *
 * Cations and anions are referred to by integer index. Quadruplet q holds cation
 * indices (quad_ca[q], quad_cb[q]) and anion indices (quad_ax[q], quad_ay[q]).
 * Z is a row-major [n_pairs][n_quads] table: Z[p*n_quads + q] = Z(pair p, q).
 */
MQMQA_API double mqmqa_reference_energy(
    int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *X,
    int n_pairs,
    const int *pair_c, const int *pair_a,
    const double *Gax, const double *stoich,
    const double *Z);

/* MQMQA ideal-mixing (configurational entropy) energy, J per mole of quadruplets,
 * following Poschmann 2021 eqs 5-14. Returns Sid * T * R, with R =
 * mqmqa_gas_constant(R_own) and R_own the database's own gas constant.
 *
 * Za,Zb,Zx,Zy give the coordination number of each of quadruplet q's four
 * constituents (cation a, cation b, anion x, anion y). zeta is the row-major
 * [n_cat*n_an] table of pair coordination-equivalence factors. soln_type is
 * 0 for SUBG, 1 for SUBQ (which uses the 0.75 / 0.5 exponents and starred pairs).
 */
MQMQA_API double mqmqa_ideal_mixing_energy(
    double T,
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *X,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    const double *zeta,
    int soln_type, double R_own);

/* Gradient of mqmqa_ideal_mixing_energy with respect to each quadruplet fraction
 * (grad has n_quads entries, J per mole of quadruplets); X must be strictly positive. */
MQMQA_API void mqmqa_ideal_mixing_gradient(
    double T,
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *X,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    const double *zeta,
    int soln_type, double R_own, double *grad);

/* MQMQA excess energy for a set of MQMX interaction parameters, J per mole of
 * quadruplets (Poschmann eqs 19,20,24 mixing term, eq 17 assembly). Handles the Q
 * code (Xi, any exponents) and the G code (Chi, any exponents) for cation and anion
 * mixing, with their chemical-group interpolation, an additional (ternary) cation
 * with exponent r >= 1, an additional anion on a cation-mixing term with r = 1 (MQM
 * Part IV eq 46, last term), and the R code (Part IV eqs 37 and 49: a constant, or a
 * power of one pure quadruplet's fraction). Unsupported cases return NaN rather than a
 * wrong number: Bragg-Williams B/H, other R forms, reciprocal Q/G mixing, an addition to
 * an anion-mixing term, and, where the other sublattice holds more than one species,
 * r > 1 and the group interpolation of a Q term or of a term with an additional cation.
 *
 * soln_type is 0 for SUBG, 1 for SUBQ, as in mqmqa_ideal_mixing_energy; in a SUBQ
 * phase whose other sublattice holds more than one species the G-code Chi variables
 * also count the reciprocal quadruplets.
 *
 * cat_group[i] and an_group[k] are the chemical groups of the cations and anions
 * (the ChemSage group numbers); NULL means every species of that sublattice is in
 * one group.
 *
 * Per parameter k: par_mix 0 = cation mixing (A != B, X = Y), 1 = anion mixing
 * (A = B, X != Y), -1 = reciprocal (an R term). par_code 0 = Q, 1 = G, 3 = R.
 * par_A,par_B cations; par_X,par_Y anions; par_p,par_q exponents; par_L interaction
 * coefficient at T. par_r the additional constituent's exponent. par_addcat -1 for none;
 * on a Q or G term the additional cation (0..n_cat-1) or n_cat plus the additional anion;
 * on an R term c * n_an + a for the pure quadruplet c2/a2 whose fraction carries par_p.
 * Za..Zy are the per-quadruplet slot coordination numbers, as in
 * mqmqa_ideal_mixing_energy. */
MQMQA_API double mqmqa_excess_energy(
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *X,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    int soln_type,
    int n_params,
    const int *par_mix, const int *par_code,
    const int *par_A, const int *par_B, const int *par_X, const int *par_Y,
    const double *par_p, const double *par_q, const double *par_L,
    const double *par_r, const int *par_addcat,
    const int *cat_group, const int *an_group);

/* Gradient of mqmqa_excess_energy with respect to each quadruplet fraction (grad has
 * n_quads entries); X must be strictly positive. All NaN for a refused term. */
MQMQA_API void mqmqa_excess_gradient(
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *X,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    int soln_type,
    int n_params,
    const int *par_mix, const int *par_code,
    const int *par_A, const int *par_B, const int *par_X, const int *par_Y,
    const double *par_p, const double *par_q, const double *par_L,
    const double *par_r, const int *par_addcat,
    const int *cat_group, const int *an_group, double *grad);

/* Coordination number Z of a species in a quadruplet (Pelton 2001 eqs 23-24).
 * sp_is_cation selects the sublattice; sp_idx, A, B, X, Y are cation/anion indices
 * (A,B cations; X,Y anions). Pure-pair coordinations come from the MQMZ table:
 * n_mqmz entries with canonical indices mz_A<=mz_B, mz_X<=mz_Y and mz_Z holding the
 * four slot coordinations [A,B,X,Y] per entry. q_cat/q_an are absolute charges. */
MQMQA_API double mqmqa_coordination(
    int sp_is_cation, int sp_idx,
    int A, int B, int X, int Y,
    int n_cat, int n_an,
    const double *q_cat, const double *q_an,
    int n_mqmz,
    const int *mz_A, const int *mz_B, const int *mz_X, const int *mz_Y,
    const double *mz_Z);

/* Reference coordination of pair a/x (pair_cat, pair_an) in quadruplet A,B,X,Y, the Z of
 * mqmqa_reference_energy's table. It makes the quadruplet's standard energy that of MQM Part IV
 * (Pelton 2001 eqs 33, 35, 37), the pure quadruplets mixed at the quadruplet's own composition.
 * With one anion it is Z of a. 1 when the pair is not in the quadruplet. Arguments past the
 * quadruplet as mqmqa_coordination. */
MQMQA_API double mqmqa_reference_z(
    int pair_cat, int pair_an,
    int A, int B, int X, int Y,
    int n_cat, int n_an,
    const double *q_cat, const double *q_an,
    int n_mqmz,
    const int *mz_A, const int *mz_B, const int *mz_X, const int *mz_Y,
    const double *mz_Z);

/* Single-phase equilibrium: minimize the molar Gibbs energy over the quadruplet
 * fractions X at a fixed bulk composition and temperature T. Ports the Python
 * reference solver (python/mqmqa/equilibrium.py) to C for the browser build.
 *
 * The objective is G_per_quad = reference + ideal-mixing + excess (the three
 * energy routines above, evaluated on the same inputs). The constraints are all
 * linear in X: normalization sum(X) = 1 plus one row per element fixing that
 * element's mole fraction to the target. Charge neutrality is automatic. Working
 * on the constraints' feasible affine subspace X = x0 + N t (x0 a particular
 * solution, N a null-space basis), the reduced coordinates t are minimized with
 * Nelder-Mead, keeping every X >= 0.
 *
 * Inputs mirror the three energy routines (R_own as in mqmqa_ideal_mixing_energy),
 * plus mass balance (an excess term the energy routine refuses makes this return NaN
 * without minimizing):
 *   cat_elem[i]  element id (0..n_elem-1) of cation i,
 *   an_elem[k]   element id of anion k,
 *   target[e]    target mole fraction of element e (normalized to sum 1).
 *
 * On success writes the equilibrium quadruplet fractions to X_out (length
 * n_quads), the largest element mole-fraction error to comp_err_out (may be
 * NULL), and returns GM, the molar Gibbs energy per mole of atoms (J/mol).
 * Returns NaN if the linear system or the minimization fails. */
MQMQA_API double mqmqa_equilibrate(
    double T,
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    const double *zeta,
    int soln_type,
    int n_pairs,
    const int *pair_c, const int *pair_a,
    const double *Gax, const double *stoich,
    const double *Zref,
    int n_params,
    const int *par_mix, const int *par_code,
    const int *par_A, const int *par_B, const int *par_X, const int *par_Y,
    const double *par_p, const double *par_q, const double *par_L,
    const double *par_r, const int *par_addcat,
    const int *cat_group, const int *an_group,
    double R_own,
    int n_elem,
    const int *cat_elem, const int *an_elem,
    const double *target,
    double *X_out, double *comp_err_out);

/* Local minima of the driving force F(X) = G(X) - sum_e mu[e] n_e(X) over every
 * quadruplet distribution (sum X = 1, X >= 0), the composition left free. This is the
 * phase subproblem of a multiphase equilibrium. With mu the chemical potentials of the
 * current hull, a minimum below zero is a liquid state below the hull. Each minimum is
 * reached from several starts (the centre, one per quadruplet corner, the lowest points
 * of a random walk) by Newton steps on the exact gradients.
 *
 * Arguments as mqmqa_equilibrate, with mu[e] (J/mol, per element id) in place of the
 * target. Writes up to max_out distinct minima, lowest first: quadruplet fractions to
 * X_out (max_out * n_quads) and F per mole of atoms to df_out. Returns how many were
 * written, or -1 when an excess term cannot be evaluated or memory runs out. */
MQMQA_API int mqmqa_driving_force_minima(
    double T,
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    const double *zeta,
    int soln_type,
    int n_pairs,
    const int *pair_c, const int *pair_a,
    const double *Gax, const double *stoich,
    const double *Zref,
    int n_params,
    const int *par_mix, const int *par_code,
    const int *par_A, const int *par_B, const int *par_X, const int *par_Y,
    const double *par_p, const double *par_q, const double *par_L,
    const double *par_r, const int *par_addcat,
    const int *cat_group, const int *an_group,
    double R_own,
    int n_elem,
    const int *cat_elem, const int *an_elem,
    const double *mu,
    int max_out, double *X_out, double *df_out);

/* Exact gradient of the Gibbs energy per mole of quadruplets (reference, configurational
 * entropy and excess terms) with respect to each quadruplet fraction, at X strictly
 * positive. Arguments as mqmqa_equilibrate; writes n_quads values to grad. */
MQMQA_API void mqmqa_gibbs_gradient(
    double T,
    int n_cat, int n_an, int n_quads,
    const int *quad_ca, const int *quad_cb,
    const int *quad_ax, const int *quad_ay,
    const double *Za, const double *Zb, const double *Zx, const double *Zy,
    const double *zeta,
    int soln_type,
    int n_pairs,
    const int *pair_c, const int *pair_a,
    const double *Gax, const double *stoich,
    const double *Zref,
    int n_params,
    const int *par_mix, const int *par_code,
    const int *par_A, const int *par_B, const int *par_X, const int *par_Y,
    const double *par_p, const double *par_q, const double *par_L,
    const double *par_r, const int *par_addcat,
    const int *cat_group, const int *an_group,
    double R_own,
    const double *X, double *grad);

#ifdef __cplusplus
}
#endif

#endif /* MQMQA_H */
