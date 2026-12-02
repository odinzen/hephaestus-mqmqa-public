#include "cs_dat.h"
#include "cs_dat_priv.h"
#include "cef.h"
#include "fmtbuf.h"
#include "mqmqa_priv.h"

#include <ctype.h>
#include <math.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ------------------------------------------------------------------ *
 * Term basis, shared by Gibbs and excess expressions.
 *
 * ChemApp numbers the temperature functions from 1; index 0 is a pad so the
 * file's 1-based coefficient indices need no shifting. Indices 7,8 are the
 * pressure terms, which the isobaric energy here evaluates to zero.
 * ------------------------------------------------------------------ */
static double term_value(int idx, double T)
{
    switch (idx) {
    case 0: return 0.0;
    case 1: return 1.0;
    case 2: return T;
    case 3: return T * log(T);
    case 4: return T * T;
    case 5: return T * T * T;
    case 6: return 1.0 / T;
    case 7: return 0.0;  /* P   */
    case 8: return 0.0;  /* P^2 */
    default: return 0.0;
    }
}

/* ------------------------------------------------------------------ *
 * Lexer. A whitespace-tokenized view over an owned, uppercased copy of the
 * file. Parse errors longjmp back to the read entry point with a message, so
 * the recursive-descent code below stays free of error plumbing.
 * ------------------------------------------------------------------ */
typedef struct {
    char *buf;
    char *cur;
    int line;
    char *tok_end;      /* where the last tok() wrote its terminator, or NULL */
    char tok_end_ch;    /* the byte it overwrote, so a peek can restore it */
    char peekbuf[NAME_MAX];
    jmp_buf jb;
    char err[256];
    char lossy[256];    /* first source content read past without modeling */
    int own_layout;     /* a .dat Hephaestus wrote, whose additional-anion field is known */
} Lexer;

/* Message buffers and parse flags are plain statics, not _Thread_local. Linked by lld
 * against the mingw-w64 5.3 CRT, the DLL's TLS directory covers only 8 bytes of .tls, so
 * thread-local writes went past an 8-byte heap block and corrupted the heap. The engine
 * already keeps process-wide state (gas-constant mode, live-database registry). */
static char g_error[512] = "";

void mqmqa_db_set_error(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    fmt_vmsg(g_error, sizeof g_error, fmt, ap);
    va_end(ap);
}

/* Keep the first note only: one named example is enough to refuse a conversion. */
static void note_lossy(char *dst, size_t cap, const char *fmt, ...) FMT_PRINTF(3, 4);
static void note_lossy(char *dst, size_t cap, const char *fmt, ...)
{
    va_list ap;
    if (dst[0]) return;
    va_start(ap, fmt);
    fmt_vmsg(dst, cap, fmt, ap);
    va_end(ap);
}

static void lex_fail(Lexer *lx, const char *what)
{
    fmt_msg(lx->err, sizeof lx->err, "line %d: %s", lx->line, what);
    longjmp(lx->jb, 1);
}

/* "name AB...YZ is longer than N characters": a name cut to fit could merge with
 * another, so a reader refuses it. */
static void long_name_msg(char *msg, size_t cap, const char *what, const char *s, size_t len,
                          size_t max)
{
    fmt_msg(msg, cap, "%s %.*s%s is longer than %d characters", what,
            (int)(len < 40 ? len : 40), s, len > 40 ? "..." : "", (int)max);
}

/* Next whitespace-delimited token, null-terminated in place. NULL only at EOF. */
static char *tok(Lexer *lx)
{
    char *p = lx->cur;
    for (;;) {
        while (*p == ' ' || *p == '\t' || *p == '\r') p++;
        if (*p == '\n') { lx->line++; p++; continue; }
        if (*p == '\0') { lx->cur = p; return NULL; }
        break;
    }
    char *start = p;
    while (*p && *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') p++;
    if (*p) { lx->tok_end = p; lx->tok_end_ch = *p; *p = '\0'; p++; }
    else { lx->tok_end = NULL; }
    lx->cur = p;
    return start;
}

static char *tok_req(Lexer *lx)
{
    char *t = tok(lx);
    if (!t) lex_fail(lx, "unexpected end of file");
    return t;
}

/* Peek the next token without consuming it. Returns a stable copy (the buffer's
 * injected terminator is undone so the stream is untouched). NULL at EOF. */
static const char *tok_peek(Lexer *lx)
{
    char *save = lx->cur;
    int saveline = lx->line;
    char *t = tok(lx);
    if (!t) { lx->cur = save; lx->line = saveline; return NULL; }
    size_t n = strlen(t);
    if (n >= sizeof lx->peekbuf) n = sizeof lx->peekbuf - 1;
    memcpy(lx->peekbuf, t, n);
    lx->peekbuf[n] = '\0';
    if (lx->tok_end) *lx->tok_end = lx->tok_end_ch;  /* undo the terminator */
    lx->cur = save;
    lx->line = saveline;
    return lx->peekbuf;
}

static int is_int_token(const char *s)
{
    if (!s) return 0;
    if (*s == '+' || *s == '-') s++;
    if (!*s) return 0;
    for (; *s; ++s)
        if (!isdigit((unsigned char)*s)) return 0;
    return 1;
}

static int tok_int(Lexer *lx)
{
    char *t = tok_req(lx);
    char *end;
    long v = strtol(t, &end, 10);
    if (*end != '\0') lex_fail(lx, "expected an integer");
    return (int)v;
}

static double tok_dbl(Lexer *lx)
{
    char *t = tok_req(lx);
    char *end;
    double v = strtod(t, &end);
    if (*end != '\0') lex_fail(lx, "expected a number");
    return v;
}

static void tok_name(Lexer *lx, char out[NAME_MAX])
{
    char *t = tok_req(lx);
    size_t n = strlen(t);
    if (n >= NAME_MAX) {
        char msg[128];
        long_name_msg(msg, sizeof msg, "name", t, n, NAME_MAX - 1);
        lex_fail(lx, msg);
    }
    memcpy(out, t, n + 1);
}

/* Checked allocation: longjmp on failure rather than returning NULL upward. */
static void *xalloc(Lexer *lx, size_t n)
{
    void *p = calloc(n ? n : 1, 1);
    if (!p) lex_fail(lx, "out of memory");
    return p;
}

/* ------------------------------------------------------------------ *
 * Endmember (Gibbs energy) parsing, following the ChemApp thermodynamic
 * data options. Only the plain Gibbs intervals (options 1-6) are handled;
 * heat-capacity and molar-volume options are rejected, matching the target
 * SUBQ slag/salt databases.
 * ------------------------------------------------------------------ */
static Interval parse_interval(Lexer *lx, int n_gibbs, int has_additional)
{
    Interval iv;
    memset(&iv, 0, sizeof iv);
    iv.t_max = tok_dbl(lx);
    for (int i = 0; i < n_gibbs; ++i) iv.coeff[i] = tok_dbl(lx);
    if (has_additional) {
        iv.n_add = tok_int(lx);
        if (iv.n_add < 0) lex_fail(lx, "negative additional-term count");
        iv.add_c = xalloc(lx, (size_t)iv.n_add * sizeof(double));
        iv.add_e = xalloc(lx, (size_t)iv.n_add * sizeof(double));
        for (int i = 0; i < iv.n_add; ++i) {
            iv.add_c[i] = tok_dbl(lx);
            iv.add_e[i] = tok_dbl(lx);
        }
    }
    return iv;
}

/* FactSage 8 files annotate some lines after their data ("GAS = MIXTURE PHASE = 1",
 * "CSTE = COMPOUND PHASE = 1.0000", "0 = end of magnetic excess parameters"). From an '='
 * that follows the last token on its line, the rest of the line is skipped. Returns the
 * number the annotation ends with, NAN when there is none. */
static double skip_annotation(Lexer *lx)
{
    if (lx->tok_end && lx->tok_end_ch == '\n') return NAN;     /* already on the next line */
    char *p = lx->cur;
    while (*p == ' ' || *p == '\t' || *p == '\r') p++;
    if (*p != '=') return NAN;
    char *eol = p;
    while (*eol && *eol != '\n') eol++;
    char *last = eol;
    while (last > p && isspace((unsigned char)last[-1])) last--;
    char *num = last;
    while (num > p && !isspace((unsigned char)num[-1]) && num[-1] != '=') num--;
    char *end;
    double v = strtod(num, &end);
    lx->cur = eol;
    return (end == last && end > num) ? v : NAN;
}

static void parse_endmember_body(Lexer *lx, Endmember *em, int n_el, int n_gibbs);

/* Parse one endmember into `em`. n_el pure-element stoichiometries are read.
 * `is_stoich` allows the trailing "#" dummy-species marker of stoichiometric
 * phases. The five quadruplet-stoichiometry values and zeta of SUBQ pairs are
 * NOT read here; parse_subq_phase does that after this returns. */
static void parse_endmember(Lexer *lx, Endmember *em, int n_el, int n_gibbs)
{
    memset(em, 0, sizeof *em);
    tok_name(lx, em->name);
    const double note = skip_annotation(lx);
    if (!isnan(note) && note != 1.0)
        lex_fail(lx, "a compound annotated with a value other than 1 (= COMPOUND PHASE = x)");
    const char *pk = tok_peek(lx);
    if (pk && strcmp(pk, "#") == 0) { tok_req(lx); em->dummy = 1; }
    parse_endmember_body(lx, em, n_el, n_gibbs);
}

/* An endmember record after its name: equation type, intervals, element amounts. */
static void parse_endmember_body(Lexer *lx, Endmember *em, int n_el, int n_gibbs)
{

    /* Gibbs equation type. A species line may carry two (usually zero) floats
     * before the type; tolerate and discard them when they are zero. */
    int eq_type;
    if (is_int_token(tok_peek(lx))) {
        eq_type = tok_int(lx);
    } else {
        double f1 = tok_dbl(lx), f2 = tok_dbl(lx);
        if (f1 != 0.0 || f2 != 0.0)
            lex_fail(lx, "non-zero pre-type floats on species line not supported");
        eq_type = tok_int(lx);
    }

    int magnetic = eq_type > 12;
    em->magnetic = magnetic;
    int reduced = magnetic ? eq_type - 12 : eq_type;
    if (reduced < 1 || reduced > 6)
        lex_fail(lx, "only Gibbs-energy data options (1-6) are supported");
    int has_additional = (reduced == 4 || reduced == 5 || reduced == 6);
    if (reduced == 2 || reduced == 5)
        lex_fail(lx, "constant molar-volume options are not supported");
    if (reduced == 3 || reduced == 6)
        lex_fail(lx, "P-T molar-volume options are not supported");

    em->n_intervals = tok_int(lx);
    if (em->n_intervals < 1) lex_fail(lx, "endmember with no intervals");
    em->stoich_el = xalloc(lx, (size_t)n_el * sizeof(double));
    for (int i = 0; i < n_el; ++i) em->stoich_el[i] = tok_dbl(lx);

    em->intervals = xalloc(lx, (size_t)em->n_intervals * sizeof(Interval));
    for (int i = 0; i < em->n_intervals; ++i)
        em->intervals[i] = parse_interval(lx, n_gibbs, has_additional);
    em->t_lo = NAN;
    em->t_top = NAN;

    if (magnetic) {   /* Tc, moment; modeled in SUBLM and RKMPM phases, noted elsewhere */
        em->mag_tc = tok_dbl(lx);
        em->mag_beta = tok_dbl(lx);
    }
}

/* the reader keeps a magnetic record only where the phase models it */
static void note_unmodeled_magnetic(Lexer *lx, const Endmember *em, int n)
{
    for (int i = 0; i < n; ++i)
        if (em[i].magnetic)
            note_lossy(lx->lossy, sizeof lx->lossy,
                       "the ChemSage magnetic record (Tc, moment) of %s", em[i].name);
}

/* Slot of the constant term in the excess basis, where a ChemSage magnetic constant goes.
 * The magnetic arrays are six wide (the ChemSage basis). */
static int magnetic_const_slot(Lexer *lx, const Db *db)
{
    if (db->n_excess > 6) lex_fail(lx, "magnetic phase with an excess basis wider than six terms");
    for (int i = 0; i < db->n_excess; ++i) if (db->excess_idx[i] == 1) return i;
    lex_fail(lx, "magnetic phase with no constant term in the excess basis");
    return -1;
}

/* A magnetic interaction term holding the constant v in the constant slot */
static void magnetic_term(Lexer *lx, const Db *db, CefExcess *xe, int subl, int i, int j,
                          int order, int n_subl, const int *listed, double v)
{
    memset(xe, 0, sizeof *xe);
    xe->t_lo = xe->t_hi = NAN;
    xe->subl = subl;
    xe->i = i;
    xe->j = j;
    xe->order = order;
    xe->other = xalloc(lx, (size_t)n_subl * sizeof(int));
    for (int s = 0; s < n_subl; ++s) xe->other[s] = (s == subl) ? 0 : (listed ? listed[s] : 0);
    xe->coeff = xalloc(lx, 6 * sizeof(double));
    xe->coeff[magnetic_const_slot(lx, db)] = v;
}

static void grow_excess(Lexer *lx, CefExcess **arr, int n, int *cap)
{
    if (n < *cap) return;
    *cap = *cap ? 2 * *cap : 8;
    CefExcess *g = xalloc(lx, (size_t)*cap * sizeof(CefExcess));
    if (n) memcpy(g, *arr, (size_t)n * sizeof(CefExcess));
    free(*arr);
    *arr = g;
}

/* The magnetic part of a SUBLM or RKMPM phase: the factors read after the type
 * (-1/AFM, as 1 for BCC and 1/3 for FCC, and the structure factor p) and each species'
 * Curie or Neel temperature and moment, as constants. */
static void set_magnetic(Lexer *lx, const Db *db, SublPhase *cf, const double *mag)
{
    if (!(mag[0] != 0.0)) lex_fail(lx, "magnetic phase with a zero antiferromagnetic factor");
    cf->magnetic = 1;
    cf->mag_afm = -1.0 / mag[0];
    cf->mag_p = mag[1];
    const int k = magnetic_const_slot(lx, db);
    cf->tc_em = xalloc(lx, (size_t)cf->n_em * 6 * sizeof(double));
    cf->bm_em = xalloc(lx, (size_t)cf->n_em * 6 * sizeof(double));
    for (int e = 0; e < cf->n_em; ++e) {
        cf->tc_em[e * 6 + k] = cf->em[e].mag_tc;
        cf->bm_em[e * 6 + k] = cf->em[e].mag_beta;
    }
}

/* Where a species' data end: the last upper limit as a TDB wrote it, else the ChemSage
 * file's last range bound. */
static double data_top(const Endmember *em)
{
    if (isfinite(em->t_top)) return em->t_top;
    return em->n_intervals ? em->intervals[em->n_intervals - 1].t_max : INFINITY;
}

static void note_beyond(const Db *db, const Endmember *em, double T)
{
    Db *d = (Db *)db;           /* the log is bookkeeping kept beside the model */
    BeyondLog *L = d->beyond;
    if (!L && !(L = d->beyond = calloc(1, sizeof *L))) return;
    for (int i = 0; i < L->n; ++i)
        if (L->em[i] == em) { if (T > L->T[i]) L->T[i] = T; return; }
    if (L->n == L->cap) {
        const int cap = L->cap ? 2 * L->cap : 16;
        const Endmember **e = realloc(L->em, (size_t)cap * sizeof *e);
        if (!e) return;
        L->em = e;
        double *t = realloc(L->T, (size_t)cap * sizeof *t);
        if (!t) return;
        L->T = t;
        L->cap = cap;
    }
    L->em[L->n] = em;
    L->T[L->n++] = T;
}

static double endmember_gibbs(const Db *db, const Endmember *em, double T)
{
    /* Piecewise in T: the first interval whose upper bound exceeds T. Above the last
     * bound the last range is carried on, as Thermochimica does (pycalphad does in TDB and
     * one-lattice ChemSage phases, takes zero in its MQMQA liquid), and the species is logged
     * so the result can say so. */
    const Interval *iv = NULL;
    for (int i = 0; i < em->n_intervals; ++i) {
        if (T < em->intervals[i].t_max) { iv = &em->intervals[i]; break; }
    }
    if (!iv) {
        if (!em->n_intervals) return 0.0;
        iv = &em->intervals[em->n_intervals - 1];
    }
    if (T > data_top(em)) note_beyond(db, em, T);

    double g = 0.0;
    for (int i = 0; i < db->n_gibbs; ++i)
        g += iv->coeff[i] * term_value(db->gibbs_idx[i], T);
    for (int i = 0; i < iv->n_add; ++i) {
        double e = iv->add_e[i];
        g += (e == 99.0) ? iv->add_c[i] * log(T) : iv->add_c[i] * pow(T, e);
    }
    return g;
}

static double excess_coeff_gibbs(const Db *db, const double *coeff, double T)
{
    double g = 0.0;
    for (int i = 0; i < db->n_excess; ++i)
        g += coeff[i] * term_value(db->excess_idx[i], T);
    return g;
}

/* ------------------------------------------------------------------ *
 * SUBQ / SUBG phase
 * ------------------------------------------------------------------ */
static void parse_subq_phase(Lexer *lx, Db *db, Phase *ph, const char *type)
{
    ph->soln_type = strcmp(type, "SUBQ") == 0 ? 1 : 0;

    if (ph->soln_type == 0) ph->subg_zeta = tok_dbl(lx); /* SUBG: one global zeta */

    ph->n_pairs = tok_int(lx);
    ph->n_quads = tok_int(lx);
    if (ph->n_pairs < 1 || ph->n_quads < 1) lex_fail(lx, "bad pair/quadruplet count");

    ph->pairs = xalloc(lx, (size_t)ph->n_pairs * sizeof(Endmember));
    for (int k = 0; k < ph->n_pairs; ++k) {
        Endmember *em = &ph->pairs[k];
        parse_endmember(lx, em, db->n_el, db->n_gibbs);
        note_unmodeled_magnetic(lx, em, 1);
        for (int i = 0; i < 5; ++i) em->stoich_quad[i] = tok_dbl(lx);
        em->zeta = (ph->soln_type == 1) ? tok_dbl(lx) : ph->subg_zeta;
    }

    ph->n_cat = tok_int(lx);
    ph->n_an = tok_int(lx);
    if (ph->n_cat < 1 || ph->n_an < 1) lex_fail(lx, "bad sublattice size");
    if (ph->n_pairs != ph->n_cat * ph->n_an)
        lex_fail(lx, "pair count does not equal n_cat * n_an");

    ph->cat_name = xalloc(lx, (size_t)ph->n_cat * sizeof(*ph->cat_name));
    ph->an_name = xalloc(lx, (size_t)ph->n_an * sizeof(*ph->an_name));
    ph->cat_charge = xalloc(lx, (size_t)ph->n_cat * sizeof(double));
    ph->an_charge = xalloc(lx, (size_t)ph->n_an * sizeof(double));
    ph->cat_group = xalloc(lx, (size_t)ph->n_cat * sizeof(int));
    ph->an_group = xalloc(lx, (size_t)ph->n_an * sizeof(int));

    for (int i = 0; i < ph->n_cat; ++i) tok_name(lx, ph->cat_name[i]);
    for (int k = 0; k < ph->n_an; ++k) tok_name(lx, ph->an_name[k]);
    for (int i = 0; i < ph->n_cat; ++i) ph->cat_charge[i] = tok_dbl(lx);
    for (int i = 0; i < ph->n_cat; ++i) ph->cat_group[i] = tok_int(lx);
    /* the file stores anion charges unsigned, and the engine keeps charge magnitudes throughout */
    for (int k = 0; k < ph->n_an; ++k) ph->an_charge[k] = tok_dbl(lx);
    for (int k = 0; k < ph->n_an; ++k) ph->an_group[k] = tok_int(lx);

    /* The pair endmembers came in the order of these (cation, anion) index
     * labels; attach them so each pair knows its sublattice position. */
    int npair = ph->n_cat * ph->n_an;
    int *cat_of = xalloc(lx, (size_t)npair * sizeof(int));
    int *an_of = xalloc(lx, (size_t)npair * sizeof(int));
    for (int k = 0; k < npair; ++k) cat_of[k] = tok_int(lx);
    for (int k = 0; k < npair; ++k) an_of[k] = tok_int(lx);
    for (int k = 0; k < ph->n_pairs; ++k) {
        ph->pairs[k].cat_idx = cat_of[k] - 1;   /* file is 1-based */
        ph->pairs[k].an_idx = an_of[k] - 1;
    }
    free(cat_of);
    free(an_of);

    /* Coordination (MQMZ) entries. The four linear indices span cations then
     * anions; convert to sublattice-local 0-based and canonicalize A<=B, X<=Y,
     * carrying the coordinations with them. */
    ph->mqmz = xalloc(lx, (size_t)ph->n_quads * sizeof(Mqmz));
    for (int q = 0; q < ph->n_quads; ++q) {
        int li[4];
        double z[4];
        for (int i = 0; i < 4; ++i) li[i] = tok_int(lx);
        for (int i = 0; i < 4; ++i) z[i] = tok_dbl(lx);
        int a = li[0] - 1, b = li[1] - 1;                 /* cation locals */
        int x = li[2] - 1 - ph->n_cat, y = li[3] - 1 - ph->n_cat; /* anion locals */
        double za = z[0], zb = z[1], zx = z[2], zy = z[3];
        if (a > b) { int t = a; a = b; b = t; double tz = za; za = zb; zb = tz; }
        if (x > y) { int t = x; x = y; y = t; double tz = zx; zx = zy; zy = tz; }
        Mqmz *m = &ph->mqmz[q];
        m->A = a; m->B = b; m->X = x; m->Y = y;
        m->Z[0] = za; m->Z[1] = zb; m->Z[2] = zx; m->Z[3] = zy;
    }

    /* Excess (MQMX) parameters, terminated by a 0 mixing type. A negative type
     * introduces chemical-group override strings; they are consumed and counted so
     * the phase's energy is refused (mqmqa_ph_excess_unsupported) rather than
     * evaluated without them. */
    int cap = 8, n = 0;
    ph->mqmx = xalloc(lx, (size_t)cap * sizeof(Mqmx));
    for (;;) {
        int mixing_type = tok_int(lx);
        if (mixing_type == 0) break;
        if (mixing_type < 0) {
            for (int i = 0; i < -mixing_type; ++i)
                for (int j = 0; j < 10; ++j) (void)tok_req(lx);
            note_lossy(lx->lossy, sizeof lx->lossy,
                       "the chemical-group override strings of %s", ph->name);
            ph->n_group_override = -mixing_type;
            break;
        }
        if (n == cap) {
            cap *= 2;
            Mqmx *grown = xalloc(lx, (size_t)cap * sizeof(Mqmx));
            memcpy(grown, ph->mqmx, (size_t)n * sizeof(Mqmx));
            free(ph->mqmx);
            ph->mqmx = grown;
        }
        Mqmx *mx = &ph->mqmx[n++];
        memset(mx, 0, sizeof *mx);
        mx->t_lo = mx->t_hi = NAN;
        char code[NAME_MAX];
        tok_name(lx, code);
        mx->code = code[0];
        mx->mix_type = mixing_type;
        int li[4];
        for (int i = 0; i < 4; ++i) li[i] = tok_int(lx);
        for (int i = 0; i < 4; ++i) mx->exp[i] = tok_int(lx);
        for (int i = 0; i < 12; ++i) mx->meta[i] = tok_dbl(lx);   /* not modeled; kept */
        {
            /* The two integers before the coefficients name a cation and an anion, anions
             * counted after the cations as in the term's own indices (0: none). On a Q or G
             * term they are its additional constituent (Poschmann Eq 25-26; an anion is the
             * last term of MQM Part IV eq 46). On an R term both or neither are given: the
             * pure quadruplet whose fraction carries exp[0] (Part IV eq 49), or a constant. */
            const int addc = tok_int(lx), adda = tok_int(lx);
            if (addc < 0 || addc > ph->n_cat)
                lex_fail(lx, "additional cation mixing constituent out of range");
            if (adda != 0 && (adda <= ph->n_cat || adda > ph->n_cat + ph->n_an))
                lex_fail(lx, "additional anion mixing constituent is not an anion of the phase "
                             "(anions are numbered after the cations)");
            if (mx->code == 'R' && (addc == 0) != (adda == 0))
                lex_fail(lx, "a reciprocal (R) term names a cation without an anion, or the reverse");
            if (mx->code != 'R' && addc != 0 && adda != 0)
                lex_fail(lx, "an excess term names both an additional cation and an additional anion");
            /* No published file pairs this field with a printed additional-anion term, and in
             * one FactSage-format file it is nonzero on a term with no sulfur at all, so outside
             * Hephaestus's own files its meaning is unknown (validation/chi_weight/
             * RECIPROCAL_TERMS.md). */
            if (mx->code != 'R' && adda != 0 && !lx->own_layout)
                lex_fail(lx, "an excess term carries a second integer before its coefficients; it is "
                             "read as an additional anion only in files Hephaestus wrote, and its "
                             "meaning in other files is not documented");
            mx->add_cat = addc - 1;                       /* 0 -> -1 = none */
            mx->add_an = adda ? adda - 1 - ph->n_cat : -1;
        }
        mx->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
        for (int i = 0; i < db->n_excess; ++i) mx->coeff[i] = tok_dbl(lx);

        int A = li[0] - 1, B = li[1] - 1;
        int X = li[2] - 1 - ph->n_cat, Y = li[3] - 1 - ph->n_cat;
        mx->A = A; mx->B = B; mx->X = X; mx->Y = Y;
        if (A != B && X == Y) mx->mix = 0;
        else if (A == B && X != Y) mx->mix = 1;
        else mx->mix = -1;
    }
    ph->n_mqmx = n;
}

/* ------------------------------------------------------------------ *
 * SUBL (compound-energy-formalism) phase
 *
 * Grammar (follows pycalphad's ChemSage reader, pycalphad/io/cs_dat.py, MIT; see NOTICE):
 *   num_const endmembers (parse_endmember)
 *   num_subl
 *   site fraction of each sublattice          [num_subl floats]
 *   constituent count of each sublattice      [num_subl ints]
 *   constituent names, sublattice by sublattice
 *   endmember constituent index, sublattice by sublattice (num_em each, 1-based)
 *   Redlich-Kister excess block, 0-terminated
 * The number of endmembers is not in the phase block; it is the phase's species
 * count from the header (num_const), exactly as for the SUBQ pair count semantics.
 * ------------------------------------------------------------------ */
/* The 0-terminated interaction list of a SUBL phase: Redlich-Kister excess terms, or
 * with magnetic set the Tc and beta interactions of a SUBLM phase (two numbers per
 * order). */
static void parse_subl_interactions(Lexer *lx, Db *db, SublPhase *cf, const int *cum, int magnetic)
{
    /* Redlich-Kister excess parameters, 0-terminated. Each entry lists the
     * interacting constituents as linear 1-based indices across all sublattices
     * (the mixing sublattice contributes two, every other sublattice one), then a
     * count of RK orders and that many coefficient rows. */
    int cap = 0, cap_tc = 0, cap_bm = 0, cap_h = cf->n_hx;
    for (;;) {
        int n_int = tok_int(lx);
        if (n_int == 0) { skip_annotation(lx); break; }
        if (n_int < 0) lex_fail(lx, "unsupported excess mixing type in SUBL phase");

        /* decode linear indices into per-sublattice local constituent lists */
        int listed[64];             /* local constituent listed on each sublattice, or -1 */
        int mix_a[64], mix_b[64];   /* the (up to two) mixing constituents per sublattice */
        int mix_c[64][4];           /* every constituent listed, per sublattice, in file order */
        int listed_count[64];
        for (int s = 0; s < cf->n_subl; ++s) { listed[s] = -1; listed_count[s] = 0; }
        for (int t = 0; t < n_int; ++t) {
            int lin = tok_int(lx);
            int s = 0;
            while (s < cf->n_subl && cum[s] < lin) s++;
            if (s >= cf->n_subl) lex_fail(lx, "excess constituent index out of range");
            int base = (s == 0) ? 0 : cum[s - 1];
            int local = lin - base - 1;
            if (local < 0 || local >= cf->subl_ncon[s])
                lex_fail(lx, "excess constituent index out of range");
            if (listed_count[s] == 0) { mix_a[s] = local; listed[s] = local; }
            else if (listed_count[s] == 1) { mix_b[s] = local; }
            else if (listed_count[s] >= 4) lex_fail(lx, "more than four constituents mixing on one sublattice");
            mix_c[s][listed_count[s]] = local;
            listed_count[s]++;
        }
        /* one sublattice mixes (two, three or four constituents), or two each mix a pair
         * (a reciprocal term); every other sublattice is pinned */
        int mix_s = -1, mix_s2 = -1;
        for (int s = 0; s < cf->n_subl; ++s) {
            if (listed_count[s] >= 2) {
                if (mix_s < 0) mix_s = s;
                else if (mix_s2 < 0) mix_s2 = s;
                else lex_fail(lx, "excess term mixing on more than two sublattices");
            } else if (listed_count[s] != 1) {
                lex_fail(lx, "every sublattice must appear once in an excess parameter");
            }
        }
        if (mix_s < 0) lex_fail(lx, "excess parameter with no mixing sublattice");
        if (mix_s2 >= 0) {
            const int cnt = tok_int(lx);
            if (listed_count[mix_s] != 2 || listed_count[mix_s2] != 2)
                lex_fail(lx, "reciprocal term with more than a pair on a sublattice");
            if (magnetic) lex_fail(lx, "reciprocal magnetic interaction");
            if (cnt != 1) lex_fail(lx, "reciprocal term with more than one parameter");
            if (cf->n_hx == cap_h) {
                cap_h = cap_h ? 2 * cap_h : 4;
                CefHigher *g = xalloc(lx, (size_t)cap_h * sizeof(CefHigher));
                if (cf->n_hx) memcpy(g, cf->hx, (size_t)cf->n_hx * sizeof(CefHigher));
                free(cf->hx);
                cf->hx = g;
            }
            CefHigher *h = &cf->hx[cf->n_hx++];
            memset(h, 0, sizeof *h);
            h->n = 2;
            h->subl = mix_s;
            h->c[0] = mix_c[mix_s][0];
            h->c[1] = mix_c[mix_s][1];
            h->subl2 = mix_s2;
            h->c2[0] = mix_c[mix_s2][0];
            h->c2[1] = mix_c[mix_s2][1];
            h->weight = -1;
            h->other = xalloc(lx, (size_t)cf->n_subl * sizeof(int));
            for (int t = 0; t < cf->n_subl; ++t)
                h->other[t] = (t == mix_s || t == mix_s2) ? 0 : listed[t];
            h->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
            for (int i = 0; i < db->n_excess; ++i) h->coeff[i] = tok_dbl(lx);
            continue;
        }
        if (listed_count[mix_s] > 2) {
            /* a ternary (one parameter, or three for Muggianu's v weights in file order) or a
             * quaternary (one); the pinned constituents of the other sublattices multiply it */
            const int n3 = listed_count[mix_s];
            const int cnt = tok_int(lx);
            if (magnetic) lex_fail(lx, "magnetic interaction of more than two constituents on a sublattice");
            if (!(cnt == 1 || (n3 == 3 && cnt == 3)))
                lex_fail(lx, "ternary with other than 1 or 3 parameters, or quaternary with more than 1");
            for (int m = 0; m < cnt; ++m) {
                if (cf->n_hx == cap_h) {
                    cap_h = cap_h ? 2 * cap_h : 4;
                    CefHigher *g = xalloc(lx, (size_t)cap_h * sizeof(CefHigher));
                    if (cf->n_hx) memcpy(g, cf->hx, (size_t)cf->n_hx * sizeof(CefHigher));
                    free(cf->hx);
                    cf->hx = g;
                }
                CefHigher *h = &cf->hx[cf->n_hx++];
                memset(h, 0, sizeof *h);
                h->n = n3;
                h->subl = mix_s;
                h->subl2 = -1;
                for (int k = 0; k < n3; ++k) h->c[k] = mix_c[mix_s][k];
                h->weight = cnt == 1 ? -1 : m;
                h->other = xalloc(lx, (size_t)cf->n_subl * sizeof(int));
                for (int t = 0; t < cf->n_subl; ++t) h->other[t] = (t == mix_s) ? 0 : listed[t];
                h->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
                for (int i = 0; i < db->n_excess; ++i) h->coeff[i] = tok_dbl(lx);
            }
            continue;
        }

        /* the pair in the file's order: an odd-order term is (y_i - y_j)^order with i the
         * constituent the file lists first. Sorting by name, as pycalphad does, flipped the
         * sign whenever the file's order was not alphabetical (CuFeC-Kang fcc Fe,Cu, 103 J
         * from Thermochimica at 3% Cu). */
        const int ci = mix_a[mix_s], cj = mix_b[mix_s];

        int n_terms = tok_int(lx);
        if (n_terms < 0) lex_fail(lx, "negative RK order count");
        for (int o = 0; o < n_terms; ++o) {
            if (magnetic) {                 /* Tc, then beta, of this order */
                const double tc = tok_dbl(lx), bm = tok_dbl(lx);
                grow_excess(lx, &cf->tc_ex, cf->n_tcx, &cap_tc);
                magnetic_term(lx, db, &cf->tc_ex[cf->n_tcx++], mix_s, ci, cj, o, cf->n_subl, listed, tc);
                grow_excess(lx, &cf->bm_ex, cf->n_bmx, &cap_bm);
                magnetic_term(lx, db, &cf->bm_ex[cf->n_bmx++], mix_s, ci, cj, o, cf->n_subl, listed, bm);
                continue;
            }
            grow_excess(lx, &cf->ex, cf->n_ex, &cap);
            CefExcess *xe = &cf->ex[cf->n_ex++];
            memset(xe, 0, sizeof *xe);
            xe->t_lo = xe->t_hi = NAN;
            xe->subl = mix_s;
            xe->i = ci;
            xe->j = cj;
            xe->order = o;
            xe->other = xalloc(lx, (size_t)cf->n_subl * sizeof(int));
            for (int s = 0; s < cf->n_subl; ++s) xe->other[s] = (s == mix_s) ? 0 : listed[s];
            xe->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
            for (int i = 0; i < db->n_excess; ++i) xe->coeff[i] = tok_dbl(lx);
        }
    }
}

static void parse_subl_phase(Lexer *lx, Db *db, Phase *ph, int num_const, const double *mag)
{
    ph->kind = 1;
    ph->soln_type = -1;
    SublPhase *cf = xalloc(lx, sizeof(SublPhase));
    ph->cef = cf;

    /* number of atoms per formula unit, from an optional ":N" suffix on the phase
     * name (e.g. SIGMA:30); default 1. Site ratios = num_atoms * site fraction. */
    double num_atoms = 1.0;
    const char *colon = strchr(ph->name, ':');
    if (colon && colon[1]) num_atoms = strtod(colon + 1, NULL);

    cf->n_em = num_const;
    cf->em = xalloc(lx, (size_t)num_const * sizeof(Endmember));
    for (int e = 0; e < num_const; ++e)
        parse_endmember(lx, &cf->em[e], db->n_el, db->n_gibbs);

    cf->n_subl = tok_int(lx);
    if (cf->n_subl < 1) lex_fail(lx, "SUBL phase with no sublattices");
    cf->site_ratio = xalloc(lx, (size_t)cf->n_subl * sizeof(double));
    cf->subl_ncon = xalloc(lx, (size_t)cf->n_subl * sizeof(int));
    cf->subl_off = xalloc(lx, (size_t)cf->n_subl * sizeof(int));
    for (int s = 0; s < cf->n_subl; ++s) cf->site_ratio[s] = num_atoms * tok_dbl(lx);
    for (int s = 0; s < cf->n_subl; ++s) {
        cf->subl_ncon[s] = tok_int(lx);
        if (cf->subl_ncon[s] < 1) lex_fail(lx, "sublattice with no constituents");
    }
    cf->n_con = 0;
    for (int s = 0; s < cf->n_subl; ++s) {
        cf->subl_off[s] = cf->n_con;
        cf->n_con += cf->subl_ncon[s];
    }
    cf->con_name = xalloc(lx, (size_t)cf->n_con * sizeof(*cf->con_name));
    cf->con_atoms = xalloc(lx, (size_t)cf->n_con * sizeof(double));
    for (int s = 0; s < cf->n_subl; ++s)
        for (int i = 0; i < cf->subl_ncon[s]; ++i) {
            char *nm = cf->con_name[cf->subl_off[s] + i];
            tok_name(lx, nm);
            /* monatomic constituents (elements / single ions) contribute one atom;
             * the vacancy VA contributes none. This is the standard ionic/metallic
             * sublattice convention and matches pycalphad's per-atom GM. */
            cf->con_atoms[cf->subl_off[s] + i] = (strcmp(nm, "VA") == 0) ? 0.0 : 1.0;
        }

    /* endmember constituent indices: num_subl rows, each num_em 1-based indices */
    int n_em = cf->n_em;
    cf->em_con = xalloc(lx, (size_t)n_em * cf->n_subl * sizeof(int));
    for (int s = 0; s < cf->n_subl; ++s)
        for (int e = 0; e < n_em; ++e)
            cf->em_con[e * cf->n_subl + s] = tok_int(lx) - 1;

    /* cumulative constituent counts, for decoding the excess linear indices */
    int cum[64];
    if (cf->n_subl > 64) lex_fail(lx, "too many sublattices");
    int run = 0;
    for (int s = 0; s < cf->n_subl; ++s) { run += cf->subl_ncon[s]; cum[s] = run; }

    if (mag) parse_subl_interactions(lx, db, cf, cum, 1);
    parse_subl_interactions(lx, db, cf, cum, 0);
    if (mag) {
        set_magnetic(lx, db, cf, mag);
        snprintf(cf->cs_type, sizeof cf->cs_type, "SUBLM");
    } else {
        note_unmodeled_magnetic(lx, cf->em, cf->n_em);
    }
}

/* ------------------------------------------------------------------ *
 * IDMX / RKMP phase: species mixing on one lattice
 * ------------------------------------------------------------------ */
/* Each species of such a phase is entered in the species table with the element amounts of
 * its own record, so its composition is known wherever it is used. */
static void register_species(Lexer *lx, Db *db, const Endmember *em)
{
    DbSpecies sp;
    memset(&sp, 0, sizeof sp);
    memcpy(sp.name, em->name, NAME_MAX);
    for (int e = 0; e < db->n_el; ++e) {
        if (em->stoich_el[e] == 0.0) continue;
        if (sp.n_el == 8) lex_fail(lx, "species with more than 8 elements");
        sp.el[sp.n_el] = e;
        sp.n[sp.n_el++] = em->stoich_el[e];
    }
    for (int i = 0; i < db->n_sp; ++i) {
        if (strcmp(db->sp[i].name, sp.name) != 0) continue;
        if (db->sp[i].n_el != sp.n_el || memcmp(db->sp[i].el, sp.el, sizeof sp.el) != 0 ||
            memcmp(db->sp[i].n, sp.n, sizeof sp.n) != 0) {
            fmt_msg(lx->err, sizeof lx->err, "species %s is listed with two compositions", sp.name);
            longjmp(lx->jb, 1);
        }
        return;
    }
    DbSpecies *grown = realloc(db->sp, (size_t)(db->n_sp + 1) * sizeof(DbSpecies));
    if (!grown) lex_fail(lx, "out of memory");
    db->sp = grown;
    db->sp[db->n_sp++] = sp;
}

/* An ideal (IDMX) or Redlich-Kister-Muggianu (RKMP) solution of species on one lattice,
 * held as a one-sublattice compound-energy phase: the species are its constituents and
 * endmembers, binary terms its Redlich-Kister excess (orders 0, 1, ... in the order the
 * file lists them, sign by the file's i, j), ternary and quaternary terms its
 * higher-order list. IDMX has no excess block; RKMP's ends with a 0.
 * A Kohler-Toop polynomial solution (QKTO; Pelton, Calphad 12 (1988) 127) is held the same
 * way. Each of its species ends with two numbers, read as Pelton's equivalents per particle
 * and the species' group; each term lists its two or three species, the power of each
 * (eq. 7: g = sum phi_ij Y_A^i Y_B^j), and one coefficient row. With every species in one
 * group the multicomponent form (eq. 12) is Kohler's, which is all this reads: a file whose
 * species are in two groups, or count other than one equivalent, is refused, since no file
 * at hand shows how those are written. The layout is read from the data files themselves. */
static void parse_subst_phase(Lexer *lx, Db *db, Phase *ph, int n, const char *type,
                              const double *mag)
{
    ph->kind = 1;
    ph->soln_type = -1;
    SublPhase *cf = xalloc(lx, sizeof(SublPhase));
    ph->cef = cf;
    snprintf(cf->cs_type, sizeof cf->cs_type, "%s", type);
    cf->n_em = n;
    cf->em = xalloc(lx, (size_t)n * sizeof(Endmember));
    const int qkto = strcmp(type, "QKTO") == 0;
    int group = 0;
    for (int e = 0; e < n; ++e) {
        parse_endmember(lx, &cf->em[e], db->n_el, db->n_gibbs);
        if (!qkto) continue;
        const double q = tok_dbl(lx);
        const int g = tok_int(lx);
        if (fabs(q - 1.0) > 1e-12) lex_fail(lx, "QKTO species with other than one equivalent per particle");
        if (e > 0 && g != group) lex_fail(lx, "QKTO species in more than one group (the Toop form is not read)");
        group = g;
    }
    cf->n_subl = 1;
    cf->site_ratio = xalloc(lx, sizeof(double));
    cf->subl_ncon = xalloc(lx, sizeof(int));
    cf->subl_off = xalloc(lx, sizeof(int));
    cf->site_ratio[0] = 1.0;
    cf->subl_ncon[0] = n;
    cf->n_con = n;
    cf->con_name = xalloc(lx, (size_t)n * sizeof(*cf->con_name));
    cf->con_atoms = xalloc(lx, (size_t)n * sizeof(double));
    cf->em_con = xalloc(lx, (size_t)n * sizeof(int));
    for (int e = 0; e < n; ++e) {
        memcpy(cf->con_name[e], cf->em[e].name, NAME_MAX);
        double atoms = 0.0;
        for (int k = 0; k < db->n_el; ++k) atoms += cf->em[e].stoich_el[k];
        if (!(atoms > 0.0)) lex_fail(lx, "species with no atoms in an IDMX/RKMP phase");
        cf->con_atoms[e] = atoms;
        cf->em_con[e] = e;
        register_species(lx, db, &cf->em[e]);
    }
    if (!mag) note_unmodeled_magnetic(lx, cf->em, cf->n_em);
    if (strcmp(type, "IDMX") == 0) return;
    if (qkto) {
        int cap = 8;
        cf->qk = xalloc(lx, (size_t)cap * sizeof(QkTerm));
        for (;;) {
            const int m = tok_int(lx);
            if (m == 0) { skip_annotation(lx); break; }
            if (m < 2 || m > 3) lex_fail(lx, "QKTO term of other than 2 or 3 species");
            if (cf->n_qk == cap) {
                cap *= 2;
                QkTerm *g = xalloc(lx, (size_t)cap * sizeof(QkTerm));
                memcpy(g, cf->qk, (size_t)cf->n_qk * sizeof(QkTerm));
                free(cf->qk);
                cf->qk = g;
            }
            QkTerm *t = &cf->qk[cf->n_qk++];
            t->n = m;
            for (int k = 0; k < m; ++k) {
                t->c[k] = tok_int(lx) - 1;
                if (t->c[k] < 0 || t->c[k] >= n) lex_fail(lx, "QKTO term names a species out of range");
                for (int j = 0; j < k; ++j) if (t->c[j] == t->c[k]) lex_fail(lx, "QKTO term names a species twice");
            }
            for (int k = 0; k < m; ++k) {
                t->p[k] = tok_int(lx);
                if (t->p[k] < 0 || t->p[k] > 20) lex_fail(lx, "QKTO term with a negative or implausible power");
            }
            t->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
            for (int k = 0; k < db->n_excess; ++k) t->coeff[k] = tok_dbl(lx);
        }
        return;
    }
    if (mag) {
        /* binary magnetic interactions, 0-terminated: i j count, then Tc and beta per order */
        int cap_tc = 0, cap_bm = 0;
        for (;;) {
            const int n_in = tok_int(lx);
            if (n_in == 0) { skip_annotation(lx); break; }
            if (n_in != 2) lex_fail(lx, "RKMPM magnetic interaction of other than two species");
            const int i = tok_int(lx) - 1, j = tok_int(lx) - 1, cnt = tok_int(lx);
            if (i < 0 || i >= n || j < 0 || j >= n || cnt < 1)
                lex_fail(lx, "RKMPM magnetic interaction out of range");
            for (int o = 0; o < cnt; ++o) {
                const double tc = tok_dbl(lx), bm = tok_dbl(lx);
                grow_excess(lx, &cf->tc_ex, cf->n_tcx, &cap_tc);
                magnetic_term(lx, db, &cf->tc_ex[cf->n_tcx++], 0, i, j, o, 1, NULL, tc);
                grow_excess(lx, &cf->bm_ex, cf->n_bmx, &cap_bm);
                magnetic_term(lx, db, &cf->bm_ex[cf->n_bmx++], 0, i, j, o, 1, NULL, bm);
            }
        }
        set_magnetic(lx, db, cf, mag);
    }

    int cap_x = 8, cap_h = 4;
    cf->ex = xalloc(lx, (size_t)cap_x * sizeof(CefExcess));
    cf->hx = xalloc(lx, (size_t)cap_h * sizeof(CefHigher));
    for (;;) {
        const int n_in = tok_int(lx);
        if (n_in == 0) { skip_annotation(lx); break; }
        if (n_in < 2 || n_in > 4) lex_fail(lx, "RKMP interaction of other than 2, 3 or 4 species");
        int idx[4];
        for (int k = 0; k < n_in; ++k) {
            idx[k] = tok_int(lx) - 1;
            if (idx[k] < 0 || idx[k] >= n) lex_fail(lx, "RKMP interaction names a species out of range");
        }
        const int cnt = tok_int(lx);
        if (cnt < 1) lex_fail(lx, "RKMP interaction with no parameters");
        if (n_in == 2) {
            for (int o = 0; o < cnt; ++o) {
                if (cf->n_ex == cap_x) {
                    cap_x *= 2;
                    CefExcess *g = xalloc(lx, (size_t)cap_x * sizeof(CefExcess));
                    memcpy(g, cf->ex, (size_t)cf->n_ex * sizeof(CefExcess));
                    free(cf->ex);
                    cf->ex = g;
                }
                CefExcess *xe = &cf->ex[cf->n_ex++];
                memset(xe, 0, sizeof *xe);
                xe->t_lo = xe->t_hi = NAN;
                xe->i = idx[0];
                xe->j = idx[1];
                xe->order = o;
                xe->other = xalloc(lx, sizeof(int));
                xe->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
                for (int k = 0; k < db->n_excess; ++k) xe->coeff[k] = tok_dbl(lx);
            }
            continue;
        }
        /* a ternary takes one parameter or three (Muggianu's v_i, v_j, v_k weights in
         * that order); a quaternary one */
        if (!(cnt == 1 || (n_in == 3 && cnt == 3)))
            lex_fail(lx, "RKMP ternary with other than 1 or 3 parameters, or quaternary with more than 1");
        for (int m = 0; m < cnt; ++m) {
            if (cf->n_hx == cap_h) {
                cap_h *= 2;
                CefHigher *g = xalloc(lx, (size_t)cap_h * sizeof(CefHigher));
                memcpy(g, cf->hx, (size_t)cf->n_hx * sizeof(CefHigher));
                free(cf->hx);
                cf->hx = g;
            }
            CefHigher *h = &cf->hx[cf->n_hx++];
            memset(h, 0, sizeof *h);
            h->n = n_in;
            h->subl2 = -1;
            for (int k = 0; k < n_in; ++k) h->c[k] = idx[k];
            h->weight = cnt == 1 ? -1 : m;
            h->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
            for (int k = 0; k < db->n_excess; ++k) h->coeff[k] = tok_dbl(lx);
        }
    }
}

/* element index of a one-atom ion name, -1 when the name is not one */
static int ion_atom_index(const Db *db, const char *name)
{
    char sym[NAME_MAX];
    int j = 0;
    const char *p = name;
    for (; *p && j < NAME_MAX - 1 && isalpha((unsigned char)*p); ++p)
        sym[j++] = (char)toupper((unsigned char)*p);
    sym[j] = '\0';
    if (*p && *p != '+' && *p != '-') return -1;
    for (int e = 0; e < db->n_el; ++e) {
        char up[NAME_MAX];
        int k = 0;
        for (; db->el_name[e][k] && k < NAME_MAX - 1; ++k)
            up[k] = (char)toupper((unsigned char)db->el_name[e][k]);
        up[k] = '\0';
        if (!strcmp(up, sym)) return e;
    }
    return -1;
}

static int is_vacancy(const char *name)
{
    return (name[0] == 'V' || name[0] == 'v') && (name[1] == 'A' || name[1] == 'a') && !name[2];
}

static long charge_gcd(long a, long b)
{
    while (b) { long t = a % b; a = b; b = t; }
    return a;
}

int mqmqa_ph_ion_comps(const Db *db, int p, double *comp)
{
    const Phase *ph = &db->phases[p];
    const int nc = ph->n_cat, na = ph->n_an, ni = nc + na, ne = db->n_el;
    int *known = calloc((size_t)ni, sizeof(int));
    int rc = -1, from_pairs = 0;
    if (!known) { mqmqa_db_set_error("out of memory"); return -1; }
    memset(comp, 0, (size_t)ni * ne * sizeof(double));
    for (int i = 0; i < ni; ++i) {
        const char *nm = i < nc ? ph->cat_name[i] : ph->an_name[i - nc];
        double *c = comp + (size_t)i * ne;
        int e = ion_atom_index(db, nm);
        if (e >= 0) { c[e] = 1.0; known[i] = 1; continue; }
        if (is_vacancy(nm)) { known[i] = 1; continue; }
        for (int s = 0; s < db->n_sp; ++s)
            if (!strcmp(db->sp[s].name, nm)) {
                for (int k = 0; k < db->sp[s].n_el; ++k) c[db->sp[s].el[k]] += db->sp[s].n[k];
                known[i] = 1;
                break;
            }
    }
    /* the rest from the pair records, each the neutral unit of its two ions */
    for (int sweep = 0; sweep < ni; ++sweep) {
        int progress = 0;
        for (int k = 0; k < ph->n_pairs; ++k) {
            const Endmember *pr = &ph->pairs[k];
            const int ic = pr->cat_idx, ia = nc + pr->an_idx;
            if (!pr->stoich_el || known[ic] == known[ia]) continue;
            const double qc = fabs(ph->cat_charge[pr->cat_idx]), qa = fabs(ph->an_charge[pr->an_idx]);
            if (fabs(qc - round(qc)) > 1e-9 || fabs(qa - round(qa)) > 1e-9 || qc < 1 || qa < 1) {
                mqmqa_db_set_error("phase %s: ion charges %g, %g are not whole numbers, so the "
                                   "pair %s does not fix the ions' compositions", ph->name, qc, qa, pr->name);
                goto out;
            }
            const long g = charge_gcd((long)round(qc), (long)round(qa));
            const double nu_c = qa / (double)g, nu_a = qc / (double)g;
            const int to = known[ic] ? ia : ic, from = known[ic] ? ic : ia;
            const double nu_to = to == ic ? nu_c : nu_a, nu_from = to == ic ? nu_a : nu_c;
            for (int e = 0; e < ne; ++e)
                comp[(size_t)to * ne + e] = (pr->stoich_el[e] - nu_from * comp[(size_t)from * ne + e]) / nu_to;
            known[to] = 1;
            from_pairs = progress = 1;
        }
        if (!progress) break;
    }
    for (int i = 0; i < ni; ++i)
        if (!known[i]) {
            mqmqa_db_set_error("phase %s: the composition of ion %s is not known from its name or "
                               "the pair records", ph->name, i < nc ? ph->cat_name[i] : ph->an_name[i - nc]);
            goto out;
        }
    for (int i = 0; i < ni && from_pairs; ++i)
        for (int e = 0; e < ne; ++e)
            if (comp[(size_t)i * ne + e] < -1e-9) {
                mqmqa_db_set_error("phase %s: the pair records give ion %s a negative amount of %s",
                                   ph->name, i < nc ? ph->cat_name[i] : ph->an_name[i - nc], db->el_name[e]);
                goto out;
            }
    /* every pair must agree with what was derived */
    for (int k = 0; k < ph->n_pairs && from_pairs; ++k) {
        const Endmember *pr = &ph->pairs[k];
        if (!pr->stoich_el) continue;
        const double qc = fabs(ph->cat_charge[pr->cat_idx]), qa = fabs(ph->an_charge[pr->an_idx]);
        const long g = charge_gcd((long)round(qc), (long)round(qa));
        for (int e = 0; e < ne; ++e) {
            const double v = qa / g * comp[(size_t)pr->cat_idx * ne + e]
                           + qc / g * comp[(size_t)(nc + pr->an_idx) * ne + e];
            if (fabs(v - pr->stoich_el[e]) > 1e-6 * (1.0 + fabs(pr->stoich_el[e]))) {
                mqmqa_db_set_error("phase %s: pair %s does not match the compositions its ions take "
                                   "from the other pairs", ph->name, pr->name);
                goto out;
            }
        }
    }
    rc = 0;
out:
    free(known);
    return rc;
}


/* ------------------------------------------------------------------ *
 * SUBI phase: the two-sublattice ionic liquid
 * ------------------------------------------------------------------ */
#define SUBI_MAX_RECORDS 1024

/* Puts the cations of a term first, each group in file order; returns how many there are. */
static int ion_term_order(const IonicPhase *io, int m, int *c)
{
    int out[4], n = 0, ncat = 0;
    for (int k = 0; k < m; ++k) if (c[k] < io->nc) { out[n++] = c[k]; ncat++; }
    for (int k = 0; k < m; ++k) if (c[k] >= io->nc) out[n++] = c[k];
    memcpy(c, out, (size_t)m * sizeof(int));
    return ncat;
}

static int ion_count(const IonicPhase *io, int m, const int *c, char type)
{
    int n = 0;
    for (int k = 0; k < m; ++k) n += io->type[c[k]] == type;
    return n;
}

/* Which of Sundman's sums an excess term belongs to (eqs. 24 and 27, Calphad 15 (1991) 109).
 * cnt is the number of parameters the file gives; a ternary takes 1 or 3 (v weights). */
static IonKind ion_term_kind(Lexer *lx, const IonicPhase *io, int m, const int *c, int ncat, int cnt)
{
    const int nA = ion_count(io, m, c, 'A'), nV = ion_count(io, m, c, 'V'), nB = ion_count(io, m, c, 'B');
    /* a neutral alone with the cations would leave the cation sublattice with no sites
     * (Sundman, p. 112), and two neutrals interact independently of the cation, which in
     * these files is named anyway; with one cation of charge 1 that cation's y v_C is 1 */
    const int one_unit_cation = io->nc == 1 && fabs(io->q[0] - 1.0) < 1e-12;
    if (m == 3 && ncat == 2) {
        if (nA) return ION_CC_A;
        if (nV) return ION_CC_VA;
        lex_fail(lx, "SUBI term of two cations with a neutral, which the model does not allow");
    }
    if (m == 3 && ncat == 1) {
        if (nA) return ION_C_AD;
        if (nV) return ION_C_VAB;
        if (!one_unit_cation)
            lex_fail(lx, "SUBI term between two neutrals in a phase whose cation is not a single "
                         "one of charge 1: how the file scales it is not known");
        return ION_C_BB;
    }
    if (m == 4 && ncat == 2) {
        if (nA) return ION_CC_DD;
        if (nV == 1 && nB == 1) {
            if (cnt != 1)
                lex_fail(lx, "SUBI reciprocal term of two cations with Va and a neutral with more "
                             "than one parameter");
            return ION_CC_VAB;
        }
        lex_fail(lx, "SUBI reciprocal term of two cations and two neutrals");
    }
    if (m == 4 && ncat == 3) {
        if (nA) return ION_CCC_A;
        if (nV) return ION_CCC_VA;
        lex_fail(lx, "SUBI term of three cations with a neutral, which the model does not allow");
    }
    if (m == 4 && ncat == 1) {
        if (nA) return ION_C_DDD;
        if (nV == 1) return ION_C_VABB;
        if (!one_unit_cation)
            lex_fail(lx, "SUBI term among three neutrals in a phase whose cation is not a single "
                         "one of charge 1: how the file scales it is not known");
        return ION_C_BBB;
    }
    lex_fail(lx, "SUBI excess term with no cation, or with cations alone");
    return ION_CC_A;
}

/* The records come first, one per cation C and second-sublattice constituent D, named "C:A",
 * "C:VA", or by the neutral's own name, which FactSage 8 follows with "* v_C". A neutral's
 * record holds v_C times its energy and element amounts, so summed over the cations with y_C
 * it gives Sundman's Q y_B G_B (eq. 5); every cation's record of one neutral must say the
 * same. Then: the number of cations and of second-sublattice constituents, their names, the
 * number of sublattices (2), the charges (that of Va is ignored, its charge being Q), the two
 * constituents of each record, and the excess terms, 0-terminated, each its constituents,
 * a parameter count and that many coefficient rows. The model and the form of every term are
 * Sundman's (Calphad 15, 1991, 109); the layout is read from the data files themselves. */
static void parse_subi_phase(Lexer *lx, Db *db, Phase *ph, int n)
{
    ph->kind = 2;
    ph->soln_type = -1;
    IonicPhase *io = xalloc(lx, sizeof(IonicPhase));
    ph->ion = io;
    const int ne = db->n_el;
    if (n < 1 || n > SUBI_MAX_RECORDS) lex_fail(lx, "SUBI phase with no records or too many");
    double factor[SUBI_MAX_RECORDS];
    int rc_c[SUBI_MAX_RECORDS], rc_d[SUBI_MAX_RECORDS];
    io->n_em = n;
    io->em = xalloc(lx, (size_t)n * sizeof(Endmember));
    for (int e = 0; e < n; ++e) {
        Endmember *em = &io->em[e];
        tok_name(lx, em->name);
        factor[e] = NAN;
        const char *pk = tok_peek(lx);
        if (pk && strcmp(pk, "*") == 0) { tok_req(lx); factor[e] = tok_dbl(lx); }
        parse_endmember_body(lx, em, ne, db->n_gibbs);
        if (em->magnetic) lex_fail(lx, "magnetic record in a SUBI phase");
    }

    io->nc = tok_int(lx);
    io->na = tok_int(lx);
    if (io->nc < 1 || io->na < 1 || io->nc > 64 || io->na > 64)
        lex_fail(lx, "SUBI phase with an implausible number of constituents");
    const int nc = io->nc, na = io->na, ni = nc + na;
    io->name = xalloc(lx, (size_t)ni * sizeof(*io->name));
    for (int i = 0; i < ni; ++i) tok_name(lx, io->name[i]);
    if (tok_int(lx) != 2) lex_fail(lx, "SUBI phase with other than two sublattices");
    io->q = xalloc(lx, (size_t)ni * sizeof(double));
    io->type = xalloc(lx, (size_t)ni);
    io->va = -1;
    for (int c = 0; c < nc; ++c) {
        io->q[c] = tok_dbl(lx);
        io->type[c] = 'C';
        if (!(io->q[c] > 0.0)) lex_fail(lx, "SUBI cation whose charge is not positive");
    }
    for (int i = nc; i < ni; ++i) {
        const double v = tok_dbl(lx);
        if (is_vacancy(io->name[i])) {
            if (io->va >= 0) lex_fail(lx, "SUBI phase with two vacancies");
            io->va = i;
            io->type[i] = 'V';
        } else if (v < 0.0) {
            io->type[i] = 'A';
            io->q[i] = -v;
        } else if (v == 0.0) {
            io->type[i] = 'B';
        } else {
            lex_fail(lx, "SUBI second-sublattice constituent with a positive charge");
        }
    }
    for (int e = 0; e < n; ++e) rc_c[e] = tok_int(lx) - 1;
    for (int e = 0; e < n; ++e) rc_d[e] = tok_int(lx) - 1;
    io->em_of = xalloc(lx, (size_t)nc * na * sizeof(int));
    for (int k = 0; k < nc * na; ++k) io->em_of[k] = -1;
    for (int e = 0; e < n; ++e) {
        const int c = rc_c[e], d = rc_d[e];
        if (c < 0 || c >= nc || d < 0 || d >= na) lex_fail(lx, "SUBI record names a constituent out of range");
        if (io->em_of[c * na + d] >= 0) lex_fail(lx, "SUBI phase with two records for one pair");
        io->em_of[c * na + d] = e;
        const int neutral = io->type[nc + d] == 'B';
        if (!isnan(factor[e]) && (!neutral || fabs(factor[e] - io->q[c]) > 1e-9))
            lex_fail(lx, "SUBI record whose '*' factor is not its cation's charge on a neutral");
    }
    for (int c = 0; c < nc; ++c)
        for (int d = 0; d < na; ++d)
            if (io->em_of[c * na + d] < 0) {
                fmt_msg(lx->err, sizeof lx->err, "line %d: SUBI phase %s has no record for %s with %s",
                        lx->line, ph->name, io->name[c], io->name[nc + d]);
                longjmp(lx->jb, 1);
            }

    /* each constituent's element amounts: a cation from its Va record (else its name or
     * declared species), the rest from the first cation's record; then every record must
     * agree with them */
    io->comp = xalloc(lx, (size_t)ni * ne * sizeof(double));
    for (int c = 0; c < nc; ++c) {
        double *k = io->comp + (size_t)c * ne;
        if (io->va >= 0) {
            const Endmember *em = &io->em[io->em_of[c * na + (io->va - nc)]];
            memcpy(k, em->stoich_el, (size_t)ne * sizeof(double));
            continue;
        }
        const int el = ion_atom_index(db, io->name[c]);
        if (el < 0) lex_fail(lx, "SUBI phase without Va whose cation is not a one-atom ion");
        k[el] = 1.0;
    }
    for (int i = nc; i < ni; ++i) {
        if (io->type[i] == 'V') continue;
        const Endmember *em = &io->em[io->em_of[i - nc]];      /* cation 0 */
        double *k = io->comp + (size_t)i * ne;
        for (int el = 0; el < ne; ++el)
            k[el] = (em->stoich_el[el] - (io->type[i] == 'A' ? io->q[i] * io->comp[el] : 0.0)) / io->q[0];
    }
    for (int i = 0; i < ni * ne; ++i)
        if (io->comp[i] < -1e-9) lex_fail(lx, "SUBI records give a constituent a negative amount of an element");
    for (int c = 0; c < nc; ++c)
        for (int d = 0; d < na; ++d) {
            const Endmember *em = &io->em[io->em_of[c * na + d]];
            const int i = nc + d;
            for (int el = 0; el < ne; ++el) {
                const double kc = io->comp[(size_t)c * ne + el], kd = io->comp[(size_t)i * ne + el];
                const double want = io->type[i] == 'V' ? kc
                                  : io->type[i] == 'B' ? io->q[c] * kd
                                  : io->q[i] * kc + io->q[c] * kd;
                if (fabs(want - em->stoich_el[el]) > 1e-6 * (1.0 + fabs(want))) {
                    fmt_msg(lx->err, sizeof lx->err, "line %d: SUBI record %s (%s with %s) does not "
                            "hold the element amounts the other records give", lx->line, em->name,
                            io->name[c], io->name[i]);
                    longjmp(lx->jb, 1);
                }
            }
        }
    /* a neutral's energy per formula, record / v_C, the same under every cation */
    for (int i = nc; i < ni; ++i) {
        if (io->type[i] != 'B') continue;
        const Endmember *e0 = &io->em[io->em_of[i - nc]];
        for (int c = 1; c < nc; ++c) {
            const Endmember *ec = &io->em[io->em_of[c * na + (i - nc)]];
            const double top = fmin(e0->intervals[e0->n_intervals - 1].t_max,
                                    ec->intervals[ec->n_intervals - 1].t_max);
            const double Ts[4] = { 300.0, 1000.0, 2000.0, 3000.0 };
            for (int s = 0; s < 4; ++s) {
                if (!(Ts[s] < top)) continue;
                const double g0 = endmember_gibbs(db, e0, Ts[s]) / io->q[0];
                const double gc = endmember_gibbs(db, ec, Ts[s]) / io->q[c];
                if (fabs(g0 - gc) > 1e-6 * fabs(g0) + 1e-3) {
                    fmt_msg(lx->err, sizeof lx->err, "line %d: SUBI neutral %s has a different "
                            "energy under cation %s (%.6g against %.6g J at %g K)", lx->line,
                            io->name[i], io->name[c], gc, g0, Ts[s]);
                    longjmp(lx->jb, 1);
                }
            }
        }
    }

    int cap = 8;
    io->t = xalloc(lx, (size_t)cap * sizeof(IonTerm));
    for (;;) {
        const int m = tok_int(lx);
        if (m == 0) { skip_annotation(lx); break; }
        if (m < 3 || m > 4) lex_fail(lx, "SUBI excess term of other than 3 or 4 constituents");
        int c[4] = { 0, 0, 0, 0 };
        for (int k = 0; k < m; ++k) {
            c[k] = tok_int(lx) - 1;
            if (c[k] < 0 || c[k] >= ni) lex_fail(lx, "SUBI excess term names a constituent out of range");
            for (int j = 0; j < k; ++j) if (c[j] == c[k]) lex_fail(lx, "SUBI excess term names a constituent twice");
        }
        const int cnt = tok_int(lx);
        if (cnt < 1) lex_fail(lx, "SUBI excess term with no parameters");
        const int ncat = ion_term_order(io, m, c);
        const IonKind kind = ion_term_kind(lx, io, m, c, ncat, cnt);
        const int ternary = kind >= ION_CCC_A;
        if (ternary && cnt != 1 && cnt != 3) lex_fail(lx, "SUBI ternary term with other than 1 or 3 parameters");
        for (int o = 0; o < cnt; ++o) {
            if (io->n_t == cap) {
                cap *= 2;
                IonTerm *g = xalloc(lx, (size_t)cap * sizeof(IonTerm));
                memcpy(g, io->t, (size_t)io->n_t * sizeof(IonTerm));
                free(io->t);
                io->t = g;
            }
            IonTerm *t = &io->t[io->n_t++];
            t->kind = kind;
            memcpy(t->c, c, sizeof c);
            /* a ternary's v-weighted constituent: the three that mix, in file order */
            t->order = !ternary ? o : cnt == 1 ? -1 : (kind == ION_CCC_A || kind == ION_CCC_VA) ? o : 1 + o;
            t->coeff = xalloc(lx, (size_t)db->n_excess * sizeof(double));
            for (int k = 0; k < db->n_excess; ++k) t->coeff[k] = tok_dbl(lx);
        }
    }
}

/* ------------------------------------------------------------------ *
 * Top-level file grammar
 * ------------------------------------------------------------------ */
static void parse_header(Lexer *lx, Db *db, int *soln_counts, int *n_soln_out)
{
    int n_el = tok_int(lx);
    int n_soln = tok_int(lx);
    if (n_el < 1 || n_el > 256) lex_fail(lx, "implausible element count");
    if (n_soln < 0 || n_soln > 256) lex_fail(lx, "implausible solution-phase count");
    for (int i = 0; i < n_soln; ++i) soln_counts[i] = tok_int(lx);
    *n_soln_out = n_soln;
    db->n_stoich = tok_int(lx);

    db->n_el = n_el;
    db->el_name = xalloc(lx, (size_t)n_el * sizeof(*db->el_name));
    db->el_mass = xalloc(lx, (size_t)n_el * sizeof(double));
    for (int i = 0; i < n_el; ++i) tok_name(lx, db->el_name[i]);
    for (int i = 0; i < n_el; ++i) db->el_mass[i] = tok_dbl(lx);

    db->n_gibbs = tok_int(lx);
    if (db->n_gibbs < 1 || db->n_gibbs > MAX_COEFFS) lex_fail(lx, "bad Gibbs-term count");
    for (int i = 0; i < db->n_gibbs; ++i) db->gibbs_idx[i] = tok_int(lx);
    db->n_excess = tok_int(lx);
    if (db->n_excess < 1 || db->n_excess > MAX_COEFFS) lex_fail(lx, "bad excess-term count");
    for (int i = 0; i < db->n_excess; ++i) db->excess_idx[i] = tok_int(lx);
}

static Db *parse_db(Lexer *lx)
{
    Db *db = xalloc(lx, sizeof(Db));
    db->lim_lo = db->lim_hi = NAN;

    int soln_counts[256];
    int n_soln = 0;
    parse_header(lx, db, soln_counts, &n_soln);

    /* one phase struct per non-empty solution phase */
    db->phases = xalloc(lx, (size_t)(n_soln ? n_soln : 1) * sizeof(Phase));
    db->n_phases = 0;
    for (int s = 0; s < n_soln; ++s) {
        if (soln_counts[s] == 0) continue;   /* absent (e.g. gas) phase */
        Phase *ph = &db->phases[db->n_phases];
        memset(ph, 0, sizeof *ph);
        tok_name(lx, ph->name);
        /* FactSage 8 marks the gas "= MIXTURE PHASE = 1", condensed phases "= 2" */
        const double note = skip_annotation(lx);
        char type[NAME_MAX];
        tok_name(lx, type);
        if (strcmp(type, "SUBI") == 0) {
            parse_subi_phase(lx, db, ph, soln_counts[s]);
        } else if (strcmp(type, "SUBQ") == 0 || strcmp(type, "SUBG") == 0) {
            parse_subq_phase(lx, db, ph, type);
        } else if (strcmp(type, "SUBL") == 0 || strcmp(type, "SUBLM") == 0) {
            double mag[2];
            const int m = strcmp(type, "SUBLM") == 0;
            if (m) { mag[0] = tok_dbl(lx); mag[1] = tok_dbl(lx); }
            parse_subl_phase(lx, db, ph, soln_counts[s], m ? mag : NULL);
        } else if (strcmp(type, "IDMX") == 0 || strcmp(type, "RKMP") == 0 || strcmp(type, "RKMPM") == 0
                   || strcmp(type, "QKTO") == 0) {
            double mag[2];
            const int m = strcmp(type, "RKMPM") == 0;
            if (m) { mag[0] = tok_dbl(lx); mag[1] = tok_dbl(lx); }
            parse_subst_phase(lx, db, ph, soln_counts[s], type, m ? mag : NULL);
            /* ChemSage lists the gas first; an ideal first phase is the gas, unless the
             * file's own annotation says otherwise */
            if (strcmp(type, "IDMX") == 0 && (isnan(note) ? s == 0 : note == 1.0)) ph->cef->gas = 1;
        } else if (strcmp(type, "SUBM") == 0) {
            /* see validation/thermochimica/PROTOCOL.md: refused by decision, 14 November 2026 */
            fmt_msg(lx->err, sizeof lx->err,
                    "phase %s is SUBM, which is not read: how a ChemSage file records its excess "
                    "terms is not documented in any source the engine was written from", ph->name);
            longjmp(lx->jb, 1);
        } else {
            fmt_msg(lx->err, sizeof lx->err,
                    "phase type %s is not supported (only SUBQ/SUBG/SUBL(M)/IDMX/RKMP(M)/QKTO/SUBI)", type);
            longjmp(lx->jb, 1);
        }
        db->n_phases++;
    }

    db->stoich = xalloc(lx, (size_t)(db->n_stoich ? db->n_stoich : 1) * sizeof(Endmember));
    for (int i = 0; i < db->n_stoich; ++i) {
        parse_endmember(lx, &db->stoich[i], db->n_el, db->n_gibbs);
        /* magnetic stoichiometric phases carry the AFM and structure factors
         * after the endmember's Curie temperature and moment. */
        if (db->stoich[i].magnetic) {
            (void)tok_dbl(lx); (void)tok_dbl(lx);
            note_unmodeled_magnetic(lx, &db->stoich[i], 1);
        }
    }

    return db;
}

/* ------------------------------------------------------------------ *
 * Free
 * ------------------------------------------------------------------ */
static void free_endmember(Endmember *em)
{
    for (int i = 0; i < em->n_intervals; ++i) {
        free(em->intervals[i].add_c);
        free(em->intervals[i].add_e);
    }
    free(em->intervals);
    free(em->stoich_el);
}

static void free_db_contents(Db *db)
{
    for (int p = 0; p < db->n_phases; ++p) {
        Phase *ph = &db->phases[p];
        for (int k = 0; k < ph->n_pairs; ++k) free_endmember(&ph->pairs[k]);
        free(ph->pairs);
        free(ph->cat_name); free(ph->an_name);
        free(ph->cat_charge); free(ph->an_charge);
        free(ph->cat_group); free(ph->an_group);
        free(ph->mqmz);
        for (int k = 0; k < ph->n_mqmx; ++k) free(ph->mqmx[k].coeff);
        free(ph->mqmx);
        if (ph->cef) {
            SublPhase *cf = ph->cef;
            for (int e = 0; e < cf->n_em; ++e) free_endmember(&cf->em[e]);
            free(cf->em);
            free(cf->site_ratio); free(cf->subl_ncon); free(cf->subl_off);
            free(cf->con_name); free(cf->con_atoms); free(cf->em_con);
            for (int k = 0; k < cf->n_ex; ++k) { free(cf->ex[k].coeff); free(cf->ex[k].other); }
            free(cf->ex);
            for (int k = 0; k < cf->n_hx; ++k) { free(cf->hx[k].coeff); free(cf->hx[k].other); }
            free(cf->hx);
            for (int k = 0; k < cf->n_qk; ++k) free(cf->qk[k].coeff);
            free(cf->qk);
            free(cf->tc_em); free(cf->bm_em);
            for (int k = 0; k < cf->n_tcx; ++k) { free(cf->tc_ex[k].coeff); free(cf->tc_ex[k].other); }
            for (int k = 0; k < cf->n_bmx; ++k) { free(cf->bm_ex[k].coeff); free(cf->bm_ex[k].other); }
            free(cf->tc_ex); free(cf->bm_ex);
            free(cf);
        }
        if (ph->ion) {
            IonicPhase *io = ph->ion;
            for (int e = 0; e < io->n_em; ++e) free_endmember(&io->em[e]);
            free(io->em);
            free(io->name); free(io->q); free(io->type); free(io->em_of); free(io->comp);
            for (int k = 0; k < io->n_t; ++k) free(io->t[k].coeff);
            free(io->t);
            free(io);
        }
    }
    free(db->phases);
    for (int i = 0; i < db->n_stoich; ++i) free_endmember(&db->stoich[i]);
    free(db->stoich);
    free(db->el_name);
    free(db->el_mass);
    free(db->el_ref);
    free(db->el_h298);
    free(db->el_s298);
    free(db->sp);
}

/* Databases whose expressions reference R#, re-read when the value R# must take
 * changes (mqmqa_gas_constant_changed). */
static Db *g_live = NULL;

static void db_unregister(Db *db)
{
    for (Db **p = &g_live; *p; p = &(*p)->next_live)
        if (*p == db) { *p = db->next_live; return; }
}

static void free_db(Db *db)
{
    if (!db) return;
    db_unregister(db);
    free_db_contents(db);
    free(db->src_text);
    if (db->beyond) { free(db->beyond->em); free(db->beyond->T); free(db->beyond); }
    free(db);
}

/* ------------------------------------------------------------------ *
 * Public entry points
 * ------------------------------------------------------------------ */
/* TDB front-end (defined at the end of this file). Detects and parses the
 * Thermo-Calc TDB dialect into the same Db the ChemSage reader builds. */
static int tdb_detect(const char *text);
static Db *read_tdb(char *text_owned);

static void tdb_leading_comments(const char *p, char *out, size_t cap);

/* The value R# is forced to while a TDB text is read, NAN to leave the file's own
 * FUNCTION R (or the built-in) standing. */
static double g_parse_R_force = NAN;
/* What the TDB reader saw of R: whether the file defines FUNCTION R (1 a constant, whose
 * value follows; 2 anything else), and whether it holds uTDB statements. */
static int g_tdb_R_stated;
static double g_tdb_R_value;
static int g_tdb_unified;

/* A Hephaestus-written .dat states R in its title line, the only free text the format
 * has: "... Gas constant R = 8.3145 ...". */
static int title_R(const char *title, double *v)
{
    char up[1024];
    size_t i = 0;
    for (; title[i] && i < sizeof up - 1; ++i) up[i] = (char)toupper((unsigned char)title[i]);
    up[i] = '\0';
    const char *p = strstr(up, "GAS CONSTANT R =");
    if (!p) return 0;
    char *end;
    *v = strtod(p + 16, &end);
    return end != p + 16 && *v > 0.0;
}

/* The text refers to the function R (R# in TDB syntax), case-insensitively. */
static int refs_R(const char *t)
{
    for (const char *p = t; (p = strchr(p, '#')) != NULL; ++p)
        if (p > t && (p[-1] == 'R' || p[-1] == 'r') &&
            (p - 1 == t || !(isalnum((unsigned char)p[-2]) || p[-2] == '_')))
            return 1;
    return 0;
}

static Db *read_from_text(char *text_owned)
{
    /* The source's own header (a ChemSage title line, a TDB file's opening comments)
     * is kept, in its original case, for the provenance header of a written file. */
    char title[1024], head[1024];
    {
        const char *t = text_owned;
        size_t n;
        while (*t == ' ' || *t == '\t') t++;
        n = strcspn(t, "\n");
        while (n && (t[n - 1] == '\r' || t[n - 1] == ' ')) n--;
        if (n >= sizeof title) n = sizeof title - 1;
        memcpy(title, t, n);
        title[n] = '\0';
    }
    tdb_leading_comments(text_owned, head, sizeof head);
    /* literals are read before the parse consumes the text; FUNCTION R, which wins over
     * them, is known after it */
    RInfo inferred;
    rinfo_detect(&inferred, ".tdb files", mqmqa_gas_constant_choice(MQMQA_R_CALPHAD), 0, 0.0,
                 text_owned, 1);

    /* Uppercase in place, matching pycalphad's reader so species names align. */
    for (char *p = text_owned; *p; ++p) *p = (char)toupper((unsigned char)*p);

    if (tdb_detect(text_owned)) {
        Db *tdb = read_tdb(text_owned);
        if (tdb) {
            snprintf(tdb->title, sizeof tdb->title, "%s", head);
            if (g_tdb_R_stated == 1)
                rinfo_detect(&tdb->R, ".tdb files", 0.0, 1, g_tdb_R_value, NULL, 0);
            else
                tdb->R = inferred;
            if (g_tdb_unified) snprintf(tdb->R.format, sizeof tdb->R.format, ".utdb files");
            if (g_tdb_R_stated == 2)
                snprintf(tdb->R.detail, sizeof tdb->R.detail, "its FUNCTION R is not a constant");
            tdb->R_force = g_parse_R_force;
        }
        return tdb;
    }

    Lexer lx;
    memset(&lx, 0, sizeof lx);
    lx.buf = text_owned;
    lx.line = 1;
    lx.err[0] = '\0';
    lx.own_layout = strstr(title, "Converted to ChemSage .dat by Hephaestus") != NULL;

    /* Skip the first line (system title / provenance), as the format's data
     * begins on line 2. */
    lx.cur = text_owned;
    while (*lx.cur && *lx.cur != '\n') lx.cur++;
    if (*lx.cur == '\n') { lx.cur++; lx.line++; }

    Db *db = NULL;
    if (setjmp(lx.jb) == 0) {
        db = parse_db(&lx);
        snprintf(db->title, sizeof db->title, "%s", title);
        {
            double v = 0.0;
            const int stated = title_R(title, &v);
            rinfo_detect(&db->R, ".dat files", mqmqa_gas_constant_choice(MQMQA_R_CALPHAD), stated, v,
                         NULL, 0);
        }
        db->R_force = NAN;
        snprintf(db->lossy, sizeof db->lossy, "%s", lx.lossy);
        g_error[0] = '\0';
    } else {
        snprintf(g_error, sizeof g_error, "%s", lx.err);
        db = NULL;
    }
    free(text_owned);
    return db;
}

/* The value R# must take in database d when its own R is used: a declared or inferred
 * value, or NAN to leave the file's FUNCTION R (or the built-in) standing. */
static double own_R_force(const Db *d)
{
    return (d->R.src == MQMQA_R_SRC_DECLARED || d->R.src == MQMQA_R_SRC_INFERRED)
           ? d->R.own : NAN;
}

/* The value R# must take now: forced by the mode, else the database's own. */
static double wanted_R_force(const Db *d)
{
    const int mode = mqmqa_gas_constant_mode();
    return mode == MQMQA_R_AS_ASSESSED ? own_R_force(d) : mqmqa_gas_constant_choice(mode);
}

static void db_reread(Db *d);

static int same_force(double a, double b)
{
    return (isnan(a) && isnan(b)) || a == b;
}

static Db *read_owned(char *text_owned, double force)
{
    const int ref = refs_R(text_owned);
    char *keep = NULL;
    if (ref) {
        keep = malloc(strlen(text_owned) + 1);
        if (!keep) { free(text_owned); snprintf(g_error, sizeof g_error, "out of memory"); return NULL; }
        strcpy(keep, text_owned);
    }
    g_parse_R_force = force;
    Db *db = read_from_text(text_owned);
    g_parse_R_force = NAN;
    if (!db) { free(keep); return NULL; }
    db->R_ref = ref;
    db->src_text = keep;
    return db;
}

static Db *read_public(char *text_owned)
{
    const int mode = mqmqa_gas_constant_mode();
    Db *db = read_owned(text_owned, mode == MQMQA_R_AS_ASSESSED
                                    ? NAN : mqmqa_gas_constant_choice(mode));
    if (db && db->R_ref) {
        db->next_live = g_live;
        g_live = db;
        if (db->R.src == MQMQA_R_SRC_CONVENTION &&
            fmt_cat(db->R.detail, sizeof db->R.detail, "%sR# in its expressions is the "
                    "built-in %.10g", db->R.detail[0] ? "; " : "",
                    mqmqa_gas_constant_choice(MQMQA_R_SGTE)))
            fmt_mark_cut(db->R.detail, sizeof db->R.detail);
        db_reread(db);        /* an inferred R also sets R# */
    }
    return db;
}

/* Re-read a database whose R# must now take another value, in place: the handle stays
 * valid, while strings the accessors returned before are released. */
static void db_reread(Db *d)
{
    const double force = wanted_R_force(d);
    if (!d->R_ref || same_force(force, d->R_force)) return;
    char *copy = malloc(strlen(d->src_text) + 1);
    if (!copy) return;
    strcpy(copy, d->src_text);
    Db *fresh = read_owned(copy, force);
    if (!fresh) return;
    Db keep = *d;
    free_db_contents(d);
    *d = *fresh;
    free(fresh->src_text);
    free(fresh);
    d->src_text = keep.src_text;
    d->next_live = keep.next_live;
    d->R = keep.R;
}

Db *mqmqa_db_own_reading(const Db *d)
{
    const double force = own_R_force(d);
    if (!d->R_ref || same_force(force, d->R_force)) return NULL;
    char *copy = malloc(strlen(d->src_text) + 1);
    if (!copy) return NULL;
    strcpy(copy, d->src_text);
    Db *own = read_owned(copy, force);
    if (own) own->R = d->R;
    return own;
}

void mqmqa_gas_constant_changed(void)
{
    for (Db *d = g_live; d; d = d->next_live) db_reread(d);
}

mqmqa_db *mqmqa_db_read_string(const char *text)
{
    if (!text) { snprintf(g_error, sizeof g_error, "null input"); return NULL; }
    char *copy = malloc(strlen(text) + 1);
    if (!copy) { snprintf(g_error, sizeof g_error, "out of memory"); return NULL; }
    strcpy(copy, text);
    return (mqmqa_db *)read_public(copy);
}

mqmqa_db *mqmqa_db_read_file(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) { snprintf(g_error, sizeof g_error, "cannot open %s", path ? path : "(null)"); return NULL; }
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); snprintf(g_error, sizeof g_error, "seek failed"); return NULL; }
    long n = ftell(f);
    if (n < 0) { fclose(f); snprintf(g_error, sizeof g_error, "tell failed"); return NULL; }
    rewind(f);
    char *buf = malloc((size_t)n + 1);
    if (!buf) { fclose(f); snprintf(g_error, sizeof g_error, "out of memory"); return NULL; }
    size_t got = fread(buf, 1, (size_t)n, f);
    fclose(f);
    buf[got] = '\0';
    return (mqmqa_db *)read_public(buf);
}

void mqmqa_db_free(mqmqa_db *db) { free_db((Db *)db); }

const char *mqmqa_db_error(void) { return g_error; }

double mqmqa_db_R_own(const mqmqa_db *db) { return ((const Db *)db)->R.own; }
double mqmqa_db_R(const mqmqa_db *db) { return rinfo_value(&((const Db *)db)->R); }
int mqmqa_db_set_pressure(mqmqa_db *db, double P)
{
    if (!db || !(P > 0.0) || !isfinite(P)) { mqmqa_db_set_error("pressure must be positive"); return -1; }
    ((Db *)db)->P = P;
    return 0;
}
void mqmqa_db_beyond_clear(mqmqa_db *db)
{
    if (db && ((Db *)db)->beyond) ((Db *)db)->beyond->n = 0;
}
int mqmqa_db_beyond_count(const mqmqa_db *db)
{
    return db && ((const Db *)db)->beyond ? ((const Db *)db)->beyond->n : 0;
}
const char *mqmqa_db_beyond_name(const mqmqa_db *db, int i)
{
    if (i < 0 || i >= mqmqa_db_beyond_count(db)) return NULL;
    return ((const Db *)db)->beyond->em[i]->name;
}
/* where species i's data end, and the highest T it was evaluated at (K) */
double mqmqa_db_beyond_top(const mqmqa_db *db, int i)
{
    if (i < 0 || i >= mqmqa_db_beyond_count(db)) return NAN;
    return data_top(((const Db *)db)->beyond->em[i]);
}
double mqmqa_db_beyond_T(const mqmqa_db *db, int i)
{
    if (i < 0 || i >= mqmqa_db_beyond_count(db)) return NAN;
    return ((const Db *)db)->beyond->T[i];
}
/* its amount of each element into out[n_el]; 1 when the source gives no stoichiometry */
int mqmqa_db_beyond_elements(const mqmqa_db *db, int i, double *out)
{
    if (i < 0 || i >= mqmqa_db_beyond_count(db)) return -1;
    const Db *d = (const Db *)db;
    const Endmember *em = d->beyond->em[i];
    if (!em->stoich_el) return 1;
    for (int e = 0; e < d->n_el; ++e) out[e] = em->stoich_el[e];
    return 0;
}

double mqmqa_db_pressure(const mqmqa_db *db)
{
    return ((const Db *)db)->P > 0.0 ? ((const Db *)db)->P : 101325.0;
}
int mqmqa_db_R_source(const mqmqa_db *db) { return rinfo_source(&((const Db *)db)->R); }
int mqmqa_db_R_own_source(const mqmqa_db *db) { return ((const Db *)db)->R.src; }
const char *mqmqa_db_R_note(const mqmqa_db *db) { return rinfo_note(&((const Db *)db)->R); }

int mqmqa_db_declare_R(mqmqa_db *db, int choice)
{
    Db *d = (Db *)db;
    const int rc = rinfo_declare(&d->R, choice);
    if (rc == -1)
        snprintf(g_error, sizeof g_error, "the file states R = %.10g; a stated value cannot be "
                 "declared otherwise", d->R.own);
    else if (rc == -2)
        snprintf(g_error, sizeof g_error, "unknown gas-constant choice %d", choice);
    else
        db_reread(d);     /* R# takes a declared value */
    return rc;
}

/* ------------------------------------------------------------------ *
 * Accessors
 * ------------------------------------------------------------------ */
int mqmqa_db_num_elements(const mqmqa_db *db) { return ((const Db *)db)->n_el; }
const char *mqmqa_db_element(const mqmqa_db *db, int i) { return ((const Db *)db)->el_name[i]; }
double mqmqa_db_element_mass(const mqmqa_db *db, int i) { return ((const Db *)db)->el_mass[i]; }

int mqmqa_db_num_phases(const mqmqa_db *db) { return ((const Db *)db)->n_phases; }

int mqmqa_db_phase_index(const mqmqa_db *db, const char *name)
{
    const Db *d = (const Db *)db;
    for (int p = 0; p < d->n_phases; ++p)
        if (strcmp(d->phases[p].name, name) == 0) return p;
    return -1;
}

const char *mqmqa_db_phase_name(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].name; }
int mqmqa_db_phase_is_subq(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].soln_type; }

int mqmqa_ph_num_cations(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].n_cat; }
int mqmqa_ph_num_anions(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].n_an; }
const char *mqmqa_ph_cation(const mqmqa_db *db, int p, int i) { return ((const Db *)db)->phases[p].cat_name[i]; }
const char *mqmqa_ph_anion(const mqmqa_db *db, int p, int k) { return ((const Db *)db)->phases[p].an_name[k]; }
double mqmqa_ph_cation_charge(const mqmqa_db *db, int p, int i) { return ((const Db *)db)->phases[p].cat_charge[i]; }
double mqmqa_ph_anion_charge(const mqmqa_db *db, int p, int k) { return ((const Db *)db)->phases[p].an_charge[k]; }
int mqmqa_ph_cation_group(const mqmqa_db *db, int p, int i) { return ((const Db *)db)->phases[p].cat_group[i]; }
int mqmqa_ph_anion_group(const mqmqa_db *db, int p, int k) { return ((const Db *)db)->phases[p].an_group[k]; }

int mqmqa_ph_num_pairs(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].n_pairs; }

void mqmqa_ph_pair_indices(const mqmqa_db *db, int p, int *cat, int *an)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int k = 0; k < ph->n_pairs; ++k) { cat[k] = ph->pairs[k].cat_idx; an[k] = ph->pairs[k].an_idx; }
}

void mqmqa_ph_pair_stoich(const mqmqa_db *db, int p, double *stoich)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int k = 0; k < ph->n_pairs; ++k) stoich[k] = ph->pairs[k].stoich_quad[0];
}

void mqmqa_ph_pair_zeta(const mqmqa_db *db, int p, double *zeta)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int k = 0; k < ph->n_pairs; ++k) zeta[k] = ph->pairs[k].zeta;
}

void mqmqa_ph_pair_gibbs(const mqmqa_db *db, int p, double T, double *G)
{
    const Db *d = (const Db *)db;
    const Phase *ph = &d->phases[p];
    for (int k = 0; k < ph->n_pairs; ++k) G[k] = endmember_gibbs(d, &ph->pairs[k], T);
}

int mqmqa_ph_num_mqmz(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].n_quads; }

void mqmqa_ph_mqmz(const mqmqa_db *db, int p, int *A, int *B, int *X, int *Y, double *Z)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int q = 0; q < ph->n_quads; ++q) {
        A[q] = ph->mqmz[q].A; B[q] = ph->mqmz[q].B;
        X[q] = ph->mqmz[q].X; Y[q] = ph->mqmz[q].Y;
        for (int i = 0; i < 4; ++i) Z[q * 4 + i] = ph->mqmz[q].Z[i];
    }
}

int mqmqa_ph_num_mqmx(const mqmqa_db *db, int p) { return ((const Db *)db)->phases[p].n_mqmx; }

void mqmqa_ph_mqmx(const mqmqa_db *db, int p,
                   int *mix, int *code, int *A, int *B, int *X, int *Y,
                   int *p_exp, int *q_exp)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int k = 0; k < ph->n_mqmx; ++k) {
        const Mqmx *mx = &ph->mqmx[k];
        mix[k] = mx->mix;
        code[k] = (mx->code == 'Q') ? 0 : (mx->code == 'G') ? 1
                : (mx->code == 'B') ? 2 : (mx->code == 'R') ? 3 : -1;
        A[k] = mx->A; B[k] = mx->B; X[k] = mx->X; Y[k] = mx->Y;
        p_exp[k] = mx->exp[0]; q_exp[k] = mx->exp[1];
    }
}

void mqmqa_ph_mqmx_L(const mqmqa_db *db, int p, double T, double *L)
{
    const Db *d = (const Db *)db;
    const Phase *ph = &d->phases[p];
    for (int k = 0; k < ph->n_mqmx; ++k) L[k] = excess_coeff_gibbs(d, ph->mqmx[k].coeff, T);
}

int mqmqa_mqmx_extra(int code, int n_cat, int n_an, int add_cat, int add_an)
{
    if (code == 'R') return add_cat >= 0 && add_an >= 0 ? add_cat * n_an + add_an : -1;
    return add_an >= 0 ? n_cat + add_an : add_cat;
}

void mqmqa_ph_mqmx_ternary(const mqmqa_db *db, int p, double *r_exp, int *add_cat)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    for (int k = 0; k < ph->n_mqmx; ++k) {
        const Mqmx *mx = &ph->mqmx[k];
        r_exp[k] = (double)mx->exp[2];
        add_cat[k] = mqmqa_mqmx_extra(mx->code, ph->n_cat, ph->n_an, mx->add_cat, mx->add_an);
    }
}

static char g_xs_msg[512];

const char *mqmqa_ph_excess_unsupported(const mqmqa_db *db, int p)
{
    const Db *d = (const Db *)db;
    if (!d || p < 0 || p >= d->n_phases || d->phases[p].kind != 0) return NULL;
    const Phase *ph = &d->phases[p];
    if (ph->n_group_override) {
        fmt_msg(g_xs_msg, sizeof g_xs_msg,
                "phase %s carries chemical-group override strings, which change the "
                "mixed chemical-group excess interpolation; mixed chemical groups are "
                "not supported, so its energy is not computed", ph->name);
        return g_xs_msg;
    }
    for (int k = 0; k < ph->n_mqmx; ++k) {
        const Mqmx *mx = &ph->mqmx[k];
        const int code = (mx->code == 'Q') ? 0 : (mx->code == 'G') ? 1 : (mx->code == 'R') ? 3 : -1;
        const mqmqa_xs_status st = mqmqa_excess_term_status(
            ph->n_cat, ph->n_an, mx->mix, code, mx->A, mx->B, mx->X, mx->Y,
            (double)mx->exp[0], (double)mx->exp[1], (double)mx->exp[2],
            mqmqa_mqmx_extra(mx->code, ph->n_cat, ph->n_an, mx->add_cat, mx->add_an),
            ph->cat_group, ph->an_group);
        if (st == XS_OK) continue;
        const char *a = mx->mix == 1 ? ph->an_name[mx->X] : ph->cat_name[mx->A];
        const char *b = mx->mix == 1 ? ph->an_name[mx->Y] : ph->cat_name[mx->B];
        const char *why =
            st == XS_CODE ? "uses an excess code other than Q, G or R, which is not supported" :
            st == XS_RECIP ? "is a reciprocal (R) term of a form other than a constant or a "
                             "power of one pure quadruplet's fraction, which is not supported" :
            st == XS_MIX ? "mixes two cations and two anions at once (reciprocal), which is "
                           "not supported" :
            st == XS_TERN_ANION ? "has an additional constituent on an anion-mixing term, "
                                  "which is not supported" :
            st == XS_TERN_R ? "has an additional-constituent exponent r other than 1, which "
                              "is supported only for r >= 1 in a phase with a single anion" :
            st == XS_TERN_SAME ? "names its own anion as the additional anion" :
            mx->mix == 1 ? "mixes species that the file assigns to different chemical groups "
                           "in a phase with more than one cation; mixed chemical groups are "
                           "not supported there except in a G term without an additional "
                           "constituent" :
            "mixes species that the file assigns to different chemical groups in a phase "
            "with more than one anion; mixed chemical groups are not supported there "
            "except in a G term without an additional constituent";
        fmt_msg(g_xs_msg, sizeof g_xs_msg,
                "phase %s: the %c excess term between %s and %s %s, so its energy is "
                "not computed",
                ph->name, mx->code, a, b, why);
        return g_xs_msg;
    }
    return NULL;
}

/* ------------------------------------------------------------------ *
 * Excess coefficients as fit parameters
 * ------------------------------------------------------------------ */
static double *param_slot(const Db *d, int i, int *phase, int *kind, int *term,
                          int *slot)
{
    if (!d || i < 0 || d->n_excess < 1) return NULL;
    const int nc = d->n_excess;
    for (int pass = 0; pass < 2; ++pass) {
        for (int p = 0; p < d->n_phases; ++p) {
            const Phase *ph = &d->phases[p];
            const int n = pass == 0 ? (ph->kind == 0 ? ph->n_mqmx : 0)
                                    : (ph->cef ? ph->cef->n_ex : 0);
            if (i >= n * nc) { i -= n * nc; continue; }
            if (phase) *phase = p;
            if (kind) *kind = pass;
            if (term) *term = i / nc;
            if (slot) *slot = i % nc;
            return pass == 0 ? &ph->mqmx[i / nc].coeff[i % nc]
                             : &ph->cef->ex[i / nc].coeff[i % nc];
        }
    }
    return NULL;
}

int mqmqa_db_num_params(const mqmqa_db *db)
{
    const Db *d = (const Db *)db;
    if (!d || d->n_excess < 1) return 0;
    int n = 0;
    for (int p = 0; p < d->n_phases; ++p) {
        const Phase *ph = &d->phases[p];
        n += ph->kind == 0 ? ph->n_mqmx : 0;
        n += ph->cef ? ph->cef->n_ex : 0;
    }
    return n * d->n_excess;
}

int mqmqa_db_param_info(const mqmqa_db *db, int i, int *phase, int *kind, int *term,
                        int *slot, int *tfun)
{
    const Db *d = (const Db *)db;
    int s = 0;
    if (!param_slot(d, i, phase, kind, term, &s)) return -1;
    if (slot) *slot = s;
    if (tfun) *tfun = d->excess_idx[s];
    return 0;
}

double mqmqa_db_param_get(const mqmqa_db *db, int i)
{
    const double *v = param_slot((const Db *)db, i, NULL, NULL, NULL, NULL);
    return v ? *v : NAN;
}

int mqmqa_db_param_set(mqmqa_db *db, int i, double value)
{
    double *v = param_slot((const Db *)db, i, NULL, NULL, NULL, NULL);
    if (!v || !isfinite(value)) return -1;
    *v = value;
    return 0;
}

/* ------------------------------------------------------------------ *
 * CEF (SUBL) phase accessors
 * ------------------------------------------------------------------ */
int mqmqa_db_phase_kind(const mqmqa_db *db, int p)
{
    const Db *d = (const Db *)db;
    return (p < 0 || p >= d->n_phases) ? -1 : d->phases[p].kind;
}

int mqmqa_ph_cef_num_subl(const mqmqa_db *db, int p)
{
    const Phase *ph = &((const Db *)db)->phases[p];
    return ph->cef ? ph->cef->n_subl : -1;
}

void mqmqa_ph_cef_subl_ncon(const mqmqa_db *db, int p, int *out)
{
    const SublPhase *cf = ((const Db *)db)->phases[p].cef;
    for (int s = 0; s < cf->n_subl; ++s) out[s] = cf->subl_ncon[s];
}

void mqmqa_ph_cef_site_ratio(const mqmqa_db *db, int p, double *out)
{
    const SublPhase *cf = ((const Db *)db)->phases[p].cef;
    for (int s = 0; s < cf->n_subl; ++s) out[s] = cf->site_ratio[s];
}

int mqmqa_ph_cef_num_constituents(const mqmqa_db *db, int p)
{
    const SublPhase *cf = ((const Db *)db)->phases[p].cef;
    return cf ? cf->n_con : -1;
}

const char *mqmqa_ph_cef_constituent(const mqmqa_db *db, int p, int s, int i)
{
    const SublPhase *cf = ((const Db *)db)->phases[p].cef;
    return cf->con_name[cf->subl_off[s] + i];
}

/* Molar Gibbs energy of a CEF phase at site fractions Y (flattened by sublattice,
 * in the reader's constituent order) and temperature T. Assembles the per-parameter
 * arrays the kernel needs (endmember Gibbs at T, excess L at T) and calls
 * mqmqa_cef_gibbs. Returns NaN if the phase is not CEF or on allocation failure. */
static double ipow(double x, int k);

double mqmqa_ph_cef_gibbs(const mqmqa_db *db, int p, const double *Y, double T,
                          int per_mole_atoms)
{
    const Db *d = (const Db *)db;
    if (p < 0 || p >= d->n_phases) return NAN;
    const Phase *ph = &d->phases[p];
    if (!ph->cef) return NAN;
    const SublPhase *cf = ph->cef;

    double *em_G = malloc((size_t)cf->n_em * sizeof(double));
    int n_ex = cf->n_ex;
    int *ex_subl = malloc((size_t)(n_ex ? n_ex : 1) * sizeof(int));
    int *ex_i = malloc((size_t)(n_ex ? n_ex : 1) * sizeof(int));
    int *ex_j = malloc((size_t)(n_ex ? n_ex : 1) * sizeof(int));
    int *ex_order = malloc((size_t)(n_ex ? n_ex : 1) * sizeof(int));
    double *ex_L = malloc((size_t)(n_ex ? n_ex : 1) * sizeof(double));
    int *ex_other = malloc((size_t)(n_ex ? n_ex : 1) * cf->n_subl * sizeof(int));
    if (!em_G || !ex_subl || !ex_i || !ex_j || !ex_order || !ex_L || !ex_other) {
        free(em_G); free(ex_subl); free(ex_i); free(ex_j);
        free(ex_order); free(ex_L); free(ex_other);
        return NAN;
    }

    for (int e = 0; e < cf->n_em; ++e)
        em_G[e] = endmember_gibbs(d, &cf->em[e], T);
    for (int k = 0; k < n_ex; ++k) {
        const CefExcess *xe = &cf->ex[k];
        ex_subl[k] = xe->subl;
        ex_i[k] = xe->i;
        ex_j[k] = xe->j;
        ex_order[k] = xe->order;
        ex_L[k] = excess_coeff_gibbs(d, xe->coeff, T);
        for (int s = 0; s < cf->n_subl; ++s) ex_other[k * cf->n_subl + s] = xe->other[s];
    }

    double g = mqmqa_cef_gibbs(
        T, cf->n_subl, cf->site_ratio, cf->subl_ncon, cf->subl_off, Y, cf->con_atoms,
        cf->n_em, cf->em_con, em_G,
        n_ex, ex_subl, ex_i, ex_j, ex_order, ex_L, ex_other,
        0, d->R.own);
    if (cf->gas) {      /* ideal gas: Y holds the species */
        /* ChemSage gas data, as FactSage and Thermochimica read them, refer to 1 bar, so
         * the term is there at 1 atm too (RT ln 1.01325) */
        const double P = d->P > 0.0 ? d->P : 101325.0;
        double ny = 0.0;
        for (int i = 0; i < cf->n_con; ++i) ny += Y[i];
        g += ny * rinfo_value(&d->R) * T * log(P / CS_GAS_P_REF);
    }
    for (int k = 0; k < cf->n_hx; ++k) {
        const CefHigher *h = &cf->hx[k];
        const double *Ys = Y + cf->subl_off[h->subl];
        double prod = 1.0, sum = 0.0;
        for (int c = 0; c < h->n; ++c) { prod *= Ys[h->c[c]]; sum += Ys[h->c[c]]; }
        const double w = h->weight < 0 ? 1.0 : Ys[h->c[h->weight]] + (1.0 - sum) / h->n;
        if (h->subl2 >= 0)
            prod *= Y[cf->subl_off[h->subl2] + h->c2[0]] * Y[cf->subl_off[h->subl2] + h->c2[1]];
        for (int t = 0; h->other && t < cf->n_subl; ++t)
            if (t != h->subl && t != h->subl2) prod *= Y[cf->subl_off[t] + h->other[t]];
        g += prod * w * excess_coeff_gibbs(d, h->coeff, T);
    }
    /* QKTO: Kohler's form of Pelton's eq. 12, s^n L prod (Y_c / s)^p_c */
    for (int k = 0; k < cf->n_qk; ++k) {
        const QkTerm *t = &cf->qk[k];
        double s = 0.0;
        for (int c = 0; c < t->n; ++c) s += Y[t->c[c]];
        if (!(s > 0.0)) continue;
        double v = ipow(s, t->n);
        for (int c = 0; c < t->n; ++c) v *= ipow(Y[t->c[c]] / s, t->p[c]);
        g += v * excess_coeff_gibbs(d, t->coeff, T);
    }

    /* Inden-Hillert-Jarl magnetic contribution, per mole of formula: TC(Y) and
     * beta(Y) mix exactly like the excess terms, then G_mag = R T ln(1+beta) f(tau). */
    if (cf->magnetic) {
        double TC = 0.0, B = 0.0;
        for (int e = 0; e < cf->n_em; ++e) {
            double prod = 1.0;
            for (int s = 0; s < cf->n_subl; ++s)
                prod *= Y[cf->subl_off[s] + cf->em_con[e * cf->n_subl + s]];
            TC += prod * excess_coeff_gibbs(d, cf->tc_em + e * 6, T);
            B  += prod * excess_coeff_gibbs(d, cf->bm_em + e * 6, T);
        }
        for (int pass = 0; pass < 2; ++pass) {
            int nk = pass ? cf->n_bmx : cf->n_tcx;
            const CefExcess *xs = pass ? cf->bm_ex : cf->tc_ex;
            for (int k = 0; k < nk; ++k) {
                const CefExcess *xe = &xs[k];
                int s = xe->subl;
                double yi = Y[cf->subl_off[s] + xe->i];
                double yj = Y[cf->subl_off[s] + xe->j];
                double other = 1.0;
                for (int s2 = 0; s2 < cf->n_subl; ++s2)
                    if (s2 != s) other *= Y[cf->subl_off[s2] + xe->other[s2]];
                double v = other * yi * yj * excess_coeff_gibbs(d, xe->coeff, T)
                           * pow(yi - yj, (double)xe->order);
                if (pass) B += v; else TC += v;
            }
        }
        if (TC < 0.0 && cf->mag_afm != 0.0) TC /= cf->mag_afm;
        if (B  < 0.0 && cf->mag_afm != 0.0) B  /= cf->mag_afm;
        if (TC > 1e-10 && B > -1.0 + 1e-12) {
            double pm = cf->mag_p;
            double tau = T / TC;
            double A = 518.0 / 1125.0 + (11692.0 / 15975.0) * (1.0 / pm - 1.0);
            double f;
            if (tau < 1.0)
                f = 1.0 - (79.0 / (140.0 * pm * tau)
                    + (474.0 / 497.0) * (1.0 / pm - 1.0)
                      * (pow(tau, 3) / 6.0 + pow(tau, 9) / 135.0 + pow(tau, 15) / 600.0)) / A;
            else
                f = -(pow(tau, -5) / 10.0 + pow(tau, -15) / 315.0 + pow(tau, -25) / 1500.0) / A;
            g += rinfo_value(&d->R) * T * log(B + 1.0) * f;
        }
    }

    if (per_mole_atoms) {
        double tot = 0.0;
        for (int s = 0; s < cf->n_subl; ++s) {
            double ssum = 0.0;
            for (int i = 0; i < cf->subl_ncon[s]; ++i)
                ssum += Y[cf->subl_off[s] + i] * cf->con_atoms[cf->subl_off[s] + i];
            tot += cf->site_ratio[s] * ssum;
        }
        if (tot > 0.0) g /= tot;
    }

    free(em_G); free(ex_subl); free(ex_i); free(ex_j);
    free(ex_order); free(ex_L); free(ex_other);
    return g;
}

#define LINE_GRID 32
#define LINE_GOLDEN_ITERS 90

/* Site fractions for the first mixing sublattice at u = Y(B) there and the rest from the
 * line constraint; every other sublattice pinned at 1. */
static void line_fill(const SublPhase *cf, const int *mixs, const int *bidx, int nmix,
                      double y, double u, double *Y)
{
    double R = 0.0;
    for (int m = 0; m < nmix; ++m) R += cf->site_ratio[mixs[m]];
    for (int s = 0; s < cf->n_subl; ++s)
        for (int i = 0; i < cf->subl_ncon[s]; ++i) Y[cf->subl_off[s] + i] = 1.0;
    double yb[2];
    yb[0] = u;
    if (nmix == 2) {
        double v = (y * R - cf->site_ratio[mixs[0]] * u) / cf->site_ratio[mixs[1]];
        yb[1] = v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v);
    }
    for (int m = 0; m < nmix; ++m) {
        int off = cf->subl_off[mixs[m]];
        Y[off + bidx[m]] = yb[m];
        Y[off + 1 - bidx[m]] = 1.0 - yb[m];
    }
}

/* A CEF "line" phase at y, the site-weighted fraction of constituent B (the second
 * constituent of the first mixing sublattice) over its mixing sublattices. With one
 * mixing sublattice this is exactly mqmqa_ph_cef_gibbs at Y = (1-y, y). With two that mix
 * the same pair (an M1/M2 ordering phase such as orthopyroxene), G is minimized over how
 * B divides between them at fixed y: the phase is taken at internal equilibrium, as
 * pycalphad treats it. The minimizing site fractions go to Y_out when it is not NULL.
 * NaN, with the error set, for any other layout. */
static double ipow(double x, int k)
{
    double r = 1.0;
    for (int i = 0; i < k; ++i) r *= x;
    return r;
}

int mqmqa_ph_ionic_size(const mqmqa_db *db, int p, int *nc, int *na)
{
    const Db *d = (const Db *)db;
    if (!d || p < 0 || p >= d->n_phases || d->phases[p].kind != 2) return -1;
    if (nc) *nc = d->phases[p].ion->nc;
    if (na) *na = d->phases[p].ion->na;
    return 0;
}

const char *mqmqa_ph_ionic_constituent(const mqmqa_db *db, int p, int i)
{
    const Db *d = (const Db *)db;
    if (!d || p < 0 || p >= d->n_phases || d->phases[p].kind != 2) return NULL;
    const IonicPhase *io = d->phases[p].ion;
    return (i >= 0 && i < io->nc + io->na) ? io->name[i] : NULL;
}

/* Gibbs energy of SUBI phase p, one formula unit (P cation and Q anion sites), at site
 * fractions y (the cations, then the second sublattice) and T: Sundman's eq. 5, its
 * excess the sums of eqs. 24 and 27 (Calphad 15 (1991) 109). The formula's element
 * amounts go to n_el when it is not NULL. NaN when p is not a SUBI phase. */
double mqmqa_ph_ionic_gibbs(const mqmqa_db *db, int p, const double *y, double T, double *n_el)
{
    const Db *d = (const Db *)db;
    if (!d || p < 0 || p >= d->n_phases || d->phases[p].kind != 2 || !y || !(T > 0.0)) return NAN;
    const IonicPhase *io = d->phases[p].ion;
    const int nc = io->nc, na = io->na, ni = nc + na, ne = d->n_el;
    const double yva = io->va >= 0 ? y[io->va] : 0.0;
    double Q = 0.0, P = 0.0;
    for (int c = 0; c < nc; ++c) Q += io->q[c] * y[c];
    for (int i = nc; i < ni; ++i) if (io->type[i] == 'A') P += io->q[i] * y[i];
    P += Q * yva;
    if (n_el) {
        memset(n_el, 0, (size_t)ne * sizeof(double));
        for (int i = 0; i < ni; ++i) {
            if (io->type[i] == 'V') continue;
            const double w = (i < nc ? P : Q) * y[i];
            for (int e = 0; e < ne; ++e) n_el[e] += w * io->comp[(size_t)i * ne + e];
        }
    }
    double g = 0.0;
    for (int c = 0; c < nc; ++c)
        for (int a = 0; a < na; ++a) {
            const double ge = endmember_gibbs(d, &io->em[io->em_of[c * na + a]], T);
            g += (nc + a == io->va ? Q * yva : y[nc + a]) * y[c] * ge;
        }
    double sc = 0.0, sa = 0.0;
    for (int c = 0; c < nc; ++c) if (y[c] > 0.0) sc += y[c] * log(y[c]);
    for (int i = nc; i < ni; ++i) if (y[i] > 0.0) sa += y[i] * log(y[i]);
    g += mqmqa_db_R(db) * T * (P * sc + Q * sa);

    for (int k = 0; k < io->n_t; ++k) {
        const IonTerm *t = &io->t[k];
        const double L = excess_coeff_gibbs(d, t->coeff, T);
        const double y0 = y[t->c[0]], y1 = y[t->c[1]], y2 = y[t->c[2]];
        const double y3 = (t->kind >= ION_CC_DD) ? y[t->c[3]] : 0.0;
        double v = 0.0;
        switch (t->kind) {
        case ION_CC_A:
            v = y0 * y1 * y2 * ipow(y0 - y1, t->order);
            break;
        case ION_CC_VA:
            v = Q * yva * yva * y0 * y1 * ipow(yva * y0 - yva * y1, t->order);
            break;
        case ION_C_AD:
            v = y0 * y1 * y2 * ipow(y1 - y2, t->order);
            break;
        case ION_C_VAB: {
            const double w1 = t->c[1] == io->va ? yva * y0 : y1;
            const double w2 = t->c[2] == io->va ? yva * y0 : y2;
            const double yb = t->c[1] == io->va ? y2 : y1;
            v = Q * yva * y0 * yb * ipow(w1 - w2, t->order);
            break;
        }
        case ION_C_BB:
            v = Q * y1 * y2 * ipow(y1 - y2, t->order);
            break;
        case ION_CC_DD:                 /* eq. 37: odd orders on the anions, even on the cations */
            v = y0 * y1 * y2 * y3 * (t->order == 0 ? 1.0
                                     : t->order % 2 ? ipow(y2 - y3, (t->order + 1) / 2)
                                                    : ipow(y0 - y1, t->order / 2));
            break;
        case ION_CC_VAB: {
            const double yb = t->c[2] == io->va ? y3 : y2;
            v = Q * yva * yva * y0 * y1 * yb;
            break;
        }
        case ION_CCC_A:
        case ION_CCC_VA: {
            const double s = t->kind == ION_CCC_VA ? yva : 1.0;
            double w = 1.0;
            if (t->order >= 0) w = s * y[t->c[t->order]] + (1.0 - s * (y0 + y1 + y2)) / 3.0;
            v = (t->kind == ION_CCC_VA ? Q * yva * yva * yva : y3) * y0 * y1 * y2 * w;
            break;
        }
        case ION_C_DDD:
        case ION_C_VABB:
        case ION_C_BBB: {
            /* the v-weight base of each of the three that mix; Va pairs with its cation only
             * where no anion multiplies the term (the rule of pairs, eq. 36) */
            double u[4];
            for (int j = 1; j < 4; ++j)
                u[j] = (t->kind == ION_C_VABB && t->c[j] == io->va) ? yva * y0 : y[t->c[j]];
            double w = 1.0;
            if (t->order >= 0) w = u[t->order] + (1.0 - u[1] - u[2] - u[3]) / 3.0;
            if (t->kind == ION_C_DDD) v = y0 * y1 * y2 * y3 * w;
            else if (t->kind == ION_C_BBB) v = Q * y1 * y2 * y3 * w;
            else {
                double yb = 1.0;
                for (int j = 1; j < 4; ++j) if (t->c[j] != io->va) yb *= y[t->c[j]];
                v = Q * yva * y0 * yb * w;
            }
            break;
        }
        }
        g += v * L;
    }
    return g;
}

double mqmqa_ph_cef_line_gibbs(const mqmqa_db *db, int p, double y, double T,
                               int per_mole_atoms, double *Y_out)
{
    const Db *d = (const Db *)db;
    if (p < 0 || p >= d->n_phases || !d->phases[p].cef) return NAN;
    const SublPhase *cf = d->phases[p].cef;
    int mixs[2], bidx[2], nmix = 0;
    const char *A = NULL, *B = NULL;
    for (int s = 0; s < cf->n_subl; ++s) {
        int nc = cf->subl_ncon[s];
        if (nc == 1) continue;
        const char *c0 = cf->con_name[cf->subl_off[s]], *c1 = cf->con_name[cf->subl_off[s] + 1];
        if (nc != 2 || nmix == 2) {
            mqmqa_db_set_error("%s: only one binary mixing sublattice, or two mixing the same "
                               "pair, can be sampled along a line", d->phases[p].name);
            return NAN;
        }
        if (nmix == 0) { A = c0; B = c1; bidx[0] = 1; }
        else if (!strcmp(c0, A) && !strcmp(c1, B)) bidx[1] = 1;
        else if (!strcmp(c0, B) && !strcmp(c1, A)) bidx[1] = 0;
        else {
            mqmqa_db_set_error("%s: its two mixing sublattices hold different pairs",
                               d->phases[p].name);
            return NAN;
        }
        mixs[nmix++] = s;
    }
    if (y < 0.0) y = 0.0;
    if (y > 1.0) y = 1.0;
    double *Y = malloc((size_t)cf->n_con * sizeof(double));
    if (!Y) return NAN;
    double g;
    if (nmix < 2) {
        line_fill(cf, mixs, bidx, nmix, y, y, Y);
        g = mqmqa_ph_cef_gibbs(db, p, Y, T, per_mole_atoms);
    } else {
        double r0 = cf->site_ratio[mixs[0]], r1 = cf->site_ratio[mixs[1]], R = r0 + r1;
        double lo = fmax(0.0, (y * R - r1) / r0), hi = fmin(1.0, y * R / r0);
        #define G_AT(u) (line_fill(cf, mixs, bidx, nmix, y, (u), Y), \
                         mqmqa_ph_cef_gibbs(db, p, Y, T, per_mole_atoms))
        double best_u = lo, best_g = G_AT(lo);
        for (int k = 1; k <= LINE_GRID; ++k) {
            double u = lo + (hi - lo) * k / LINE_GRID, gu = G_AT(u);
            if (gu < best_g) { best_g = gu; best_u = u; }
        }
        /* golden section on the grid cell either side of the best node */
        double step = (hi - lo) / LINE_GRID;
        double a = fmax(lo, best_u - step), b = fmin(hi, best_u + step);
        const double r = 0.6180339887498949;
        double c = b - r * (b - a), e = a + r * (b - a), gc = G_AT(c), ge = G_AT(e);
        for (int it = 0; it < LINE_GOLDEN_ITERS && b - a > 1e-15; ++it) {
            if (gc < ge) { b = e; e = c; ge = gc; c = b - r * (b - a); gc = G_AT(c); }
            else         { a = c; c = e; gc = ge; e = a + r * (b - a); ge = G_AT(e); }
        }
        double um = gc < ge ? c : e;
        if (!(fmin(gc, ge) < best_g)) um = best_u;
        g = G_AT(um);           /* leaves Y at the minimum */
        #undef G_AT
    }
    if (Y_out) memcpy(Y_out, Y, (size_t)cf->n_con * sizeof(double));
    free(Y);
    return g;
}

int mqmqa_db_num_stoich(const mqmqa_db *db) { return ((const Db *)db)->n_stoich; }
const char *mqmqa_db_stoich_name(const mqmqa_db *db, int i) { return ((const Db *)db)->stoich[i].name; }
int mqmqa_db_stoich_dummy(const mqmqa_db *db, int i) { return ((const Db *)db)->stoich[i].dummy; }
void mqmqa_db_stoich_elems(const mqmqa_db *db, int i, double *out)
{
    const Db *d = (const Db *)db;
    for (int e = 0; e < d->n_el; ++e) out[e] = d->stoich[i].stoich_el[e];
}
double mqmqa_db_stoich_gibbs(const mqmqa_db *db, int i, double T)
{
    const Db *d = (const Db *)db;
    return endmember_gibbs(d, &d->stoich[i], T);
}

/* ------------------------------------------------------------------ *
 * Quadruplet enumeration
 * ------------------------------------------------------------------ */
int mqmqa_num_quadruplets(int n_cat, int n_an)
{
    int cpairs = n_cat * (n_cat + 1) / 2;
    int apairs = n_an * (n_an + 1) / 2;
    return cpairs * apairs;
}

void mqmqa_enumerate_quadruplets(int n_cat, int n_an, int *ca, int *cb, int *ax, int *ay)
{
    int n = 0;
    for (int i = 0; i < n_cat; ++i)
        for (int j = i; j < n_cat; ++j)
            for (int k = 0; k < n_an; ++k)
                for (int l = k; l < n_an; ++l) {
                    ca[n] = i; cb[n] = j; ax[n] = k; ay[n] = l;
                    ++n;
                }
}

/* ================================================================== *
 * TDB front-end
 *
 * Reads the Thermo-Calc TDB dialect (the CALPHAD lingua franca used by
 * Thermo-Calc, OpenCalphad and pycalphad) into the same in-memory Db the
 * ChemSage reader builds, so every accessor, the Python binding and the
 * WASM build work unchanged. Written to match pycalphad's TDB parser
 * (pycalphad/io/tdb.py), which was read for its handling of the format.
 *
 * v1 subset: ELEMENT / SPECIES / FUNCTION (piecewise, nested references) /
 * PHASE + CONSTITUENT (compound-energy formalism) / PARAMETER G and L
 * (Redlich-Kister, single mixing pair per term). Anything outside the
 * subset (magnetic TC/BMAGN, order-disorder partitions, the ionic
 * two-sublattice liquid, ternary interactions) fails loudly with a
 * message rather than computing silently wrong energies.
 * ================================================================== */

#define TDB_MAX_SEG   24
#define TDB_MAX_TERMS 48
#define TDB_MAX_FUNCS 4096
#define TDB_MAX_SUBL  10
#define TDB_MAX_CON   64
#define TDB_POLY_POOL 32   /* scratch polynomials for one expression */

/* one additive term: c * T^power, c * T*ln(T), or c * FUNC^fpow [* FUNC2^fpow2] */
typedef struct {
    double c;
    int kind;        /* 0 = T^power, 1 = T*ln(T), 2 = function reference */
    double power;
    int func;        /* kind==2: index into the function table */
    /* folded at resolution, when the tables are complete: every factor but one must be
     * constant, the one that is not keeps power 1, and tmul (0 none, 1 times T^power,
     * 2 times T*ln(T)) needs all of them constant */
    double fpow;
    int func2; double fpow2;
    int tmul;
} TdbTerm;

typedef struct {
    double lo, hi;
    int n;
    TdbTerm t[TDB_MAX_TERMS];
} TdbSeg;

typedef struct {
    char name[NAME_MAX];
    int n_seg;
    TdbSeg *seg;     /* heap, TDB_MAX_SEG entries once defined (WASM-friendly) */
    int state;       /* 0 unresolved, 1 resolving (cycle guard), 2 resolved */
    char *why;       /* heap: why the body is outside the subset, an error only once used */
} TdbFunc;

typedef struct {
    char name[NAME_MAX];
    int n_el;                 /* element composition (indices into db element list) */
    int el[8];
    double n[8];
    double atoms;             /* total real atoms per formula (0 for VA) */
    double charge;            /* from the /+n or /-n suffix, 0 when absent */
} TdbSpecies;

typedef struct {
    char name[NAME_MAX];
    int n_subl;
    double ratio[TDB_MAX_SUBL];
    int ncon[TDB_MAX_SUBL];
    char con[TDB_MAX_SUBL][TDB_MAX_CON][NAME_MAX];
    int flags_magnetic, flags_order;
    double mag_afm, mag_p;    /* from the phase's MAGNETIC type definition */
    int is_q;                 /* :Q model suffix - the MQMQA quadruplet liquid */
    char code[NAME_MAX];      /* type-definition characters, applied after the whole file */
} TdbPhase;

typedef struct {
    char phase[NAME_MAX];
    int con[TDB_MAX_SUBL][2]; /* up to two constituents per sublattice (local idx) */
    int ncon[TDB_MAX_SUBL];
    int order;                /* Redlich-Kister order */
    int kind;                 /* 0 G/L, 1 TC, 2 BMAGN */
    int wildcard;             /* written with "*", or expanded from such a parameter */
    TdbSeg *expr;             /* heap, TDB_MAX_SEG entries (WASM-friendly) */
    int n_seg;
} TdbParam;

/* one MQ* statement, kept raw until the build step */
typedef struct {
    char phase[NAME_MAX];
    int  kind;                /* 0 MQG, 1 MQZETA, 2 MQSTOI, 3 MQZ, 4 MQX, 5 MQGRP */
    char names[5][NAME_MAX];  /* constituent names as written (up to A,B,X,Y,addcat) */
    int  n_names;
    char code;                /* MQX: Q/G/B/R */
    int  exp_p, exp_q, exp_r; /* MQX exponents (r = -1 when absent) */
    double vals[8];           /* MQZETA/MQSTOI/MQZ/MQGRP constant payloads */
    int  n_vals;
    double c_lo, c_hi;        /* a constant row's limits as written, NAN when absent */
    TdbSeg *expr;             /* MQG / MQX piecewise payload */
    int  n_seg;
} TdbMq;

typedef struct {
    Lexer *lx;                /* shares the error longjmp */
    char *cur;                /* scan position in the uppercased text */
    int line;
    /* symbol tables */
    int n_func;  TdbFunc  *func;
    int n_el;    char (*el_name)[NAME_MAX]; double *el_mass;
    char (*el_ref)[NAME_MAX]; double *el_h, *el_s;
    int n_sp;    TdbSpecies *sp;
    int n_ph;    TdbPhase *ph;
    int n_par;   TdbParam *par; int cap_par;
    int n_mq;    TdbMq *mq;     int cap_mq;
    char magnetic_typedefs[16]; int n_mag_td;
    double mag_td_afm[16], mag_td_p[16];
    char order_typedefs[16];    int n_ord_td;
    struct TdbPoly *poly;     int n_poly;   /* expression scratch, TDB_POLY_POOL entries */
    jmp_buf *subset_jb;       /* set while a FUNCTION body is read: subset errors land here */
    double t_lo, t_hi;        /* TEMP_LIM defaults, for a limit written as an empty ",," */
} Tdb;

static void tdb_fail(Tdb *tb, const char *what)
{
    fmt_msg(tb->lx->err, sizeof tb->lx->err, "TDB line %d: %s", tb->line, what);
    longjmp(tb->lx->jb, 1);
}

/* Syntax outside the v1 subset. In a FUNCTION body it only marks the function, since many
 * files define helpers (the SGTE RTLNP pressure term) that no parameter uses. */
static void tdb_fail_subset(Tdb *tb, const char *what)
{
    if (tb->subset_jb) {
        fmt_msg(tb->lx->err, sizeof tb->lx->err, "line %d: %s", tb->line, what);
        longjmp(*tb->subset_jb, 1);
    }
    tdb_fail(tb, what);
}

static void tdb_fail_long(Tdb *tb, const char *what, const char *s, size_t len, size_t max)
{
    char msg[160];
    long_name_msg(msg, sizeof msg, what, s, len, max);
    tdb_fail(tb, msg);
}

/* Copy a name into a NAME_MAX field, or fail the read when it does not fit. */
static void tdb_name(Tdb *tb, char *dst, const char *src)
{
    if (fmt_to(dst, NAME_MAX, "%s", src)) tdb_fail_long(tb, "name", src, strlen(src), NAME_MAX - 1);
}

/* Thermo-Calc reads a keyword by its start and treats '-' as '_' (the SGTE binary collection
 * writes PAR, CONST, TEMP-LIM, TYPE-DEF). kw matches full when it agrees with it over at least
 * min characters and nowhere disagrees; a word running past full still matches, as before. */
static int tdb_kw(const char *kw, const char *full, size_t min)
{
    size_t n;
    for (n = 0; kw[n]; ++n) {
        char c = (char)toupper((unsigned char)kw[n]);
        if (c == '-') c = '_';
        if (!full[n]) return 1;
        if (c != full[n]) return 0;
    }
    return n >= min;
}

/* Same phase, type, order and constituents (an interaction's pair in either order). */
static int tdb_same_param(const TdbParam *a, const TdbParam *b, int n_subl)
{
    int s;
    if (a->kind != b->kind || a->order != b->order || strcmp(a->phase, b->phase) != 0) return 0;
    for (s = 0; s < n_subl; ++s) {
        if (a->ncon[s] != b->ncon[s]) return 0;
        if (a->ncon[s] == 1 && a->con[s][0] != b->con[s][0]) return 0;
        if (a->ncon[s] == 2 &&
            !((a->con[s][0] == b->con[s][0] && a->con[s][1] == b->con[s][1]) ||
              (a->con[s][0] == b->con[s][1] && a->con[s][1] == b->con[s][0]))) return 0;
    }
    return 1;
}

/* Parameter types that hold no Gibbs energy: molar volume and expansivity, mobility and
 * diffusion, and transport properties. */
static int tdb_type_without_energy(const char *type)
{
    static const char *skip[] = { "V0", "VA", "VB", "VC", "VK", "VS", "MQ", "MF", "DQ", "DF",
                                  "QT", "RHO", "VISC", "ELRS", "THCD", "SIGM", "XI", NULL };
    int k;
    for (k = 0; skip[k]; ++k)
        if (strcmp(type, skip[k]) == 0) return 1;
    return 0;
}

static int tdb_detect(const char *text)
{
    /* First non-comment, non-blank line starting with a TDB keyword. */
    const char *p = text;
    for (int lines = 0; lines < 200 && *p; ++lines) {
        while (*p == ' ' || *p == '\t' || *p == '\r') p++;
        if (*p == '$') { while (*p && *p != '\n') p++; if (*p) p++; continue; }
        if (*p == '\n') { p++; continue; }
        {
            static const struct { const char *full; size_t min; } kw[] = {
                { "ELEMENT", 4 }, { "SPECIES", 4 }, { "FUNCTION", 3 },
                { "TYPE_DEFINITION", 8 }, { "PHASE", 4 }, { "DATABASE_INFO", 13 },
                { "TEMP_LIM", 8 }, { "TEMPERATURE_LIMITS", 18 }, { "VERSION_DATE", 12 },
                { "REFERENCE_FILE", 14 }, { "ASSESSED_SYSTEMS", 15 },
                { "DEFINE_SYSTEM_DEFAULT", 10 }, { "DEFAULT_COMMAND", 9 }, { NULL, 0 } };
            char word[NAME_MAX];
            size_t n = 0;
            int k;
            while (p[n] && !strchr(" \t\r\n!", p[n]) && n + 1 < sizeof word) { word[n] = p[n]; n++; }
            word[n] = '\0';
            for (k = 0; kw[k].full; ++k)
                if (tdb_kw(word, kw[k].full, kw[k].min)) return 1;
        }
        return 0;   /* first real line is not a TDB statement */
    }
    return 0;
}

/* ---- statement scanning: everything up to '!', with '$' comments ---- */

static char *tdb_next_statement(Tdb *tb)
{
    char *p = tb->cur;
    for (;;) {
        while (*p == ' ' || *p == '\t' || *p == '\r') p++;
        if (*p == '\n') { tb->line++; p++; continue; }
        if (*p == '$') { while (*p && *p != '\n') p++; continue; }
        break;
    }
    if (!*p) { tb->cur = p; return NULL; }
    {
        char *start = p;
        while (*p && *p != '!') {
            if (*p == '\n') tb->line++;
            else if (*p == '$') { while (*p && *p != '\n') *p++ = ' '; continue; }
            p++;
        }
        if (*p == '!') { *p = '\0'; p++; }
        tb->cur = p;
        return start;
    }
}

/* ---- in-statement tokens: words and single punctuation characters ---- */

/* A word longer than buf fails the read, since a cut name or number would be read as
 * another; tb NULL keeps the cut prefix, for keywords and codes read by their start. */
static char *tdb_word(Tdb *tb, char **s, char *buf, size_t bufsz)
{
    char *p = *s, *start;
    size_t n = 0;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (!*p) { *s = p; return NULL; }
    start = p;
    if (strchr(",:;()*", *p)) { buf[n++] = *p++; }
    else {
        while (*p && !strchr(" \t\r\n,:;()", *p)) {
            if (n + 1 < bufsz) buf[n++] = *p;
            p++;
        }
    }
    if (tb && (size_t)(p - start) >= bufsz)
        tdb_fail_long(tb, "name or number", start, (size_t)(p - start), bufsz - 1);
    buf[n] = '\0';
    *s = p;
    return buf;
}

static char tdb_peekc(char *s)
{
    while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') s++;
    return *s;
}

/* ---- expression parsing ---- */

static int tdb_func_const(Tdb *tb, int fi, double *val);

static int tdb_func_index(Tdb *tb, const char *name)
{
    int i;
    for (i = 0; i < tb->n_func; ++i)
        if (strcmp(tb->func[i].name, name) == 0) return i;
    return -1;
}

static void tdb_func_segs(Tdb *tb, int fi)
{
    if (tb->func[fi].seg) return;
    tb->func[fi].seg = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
    if (!tb->func[fi].seg) tdb_fail(tb, "out of memory");
}

/* the function as written is one constant at every temperature */
static int tdb_segs_const(const TdbFunc *f, double *v)
{
    if (f->n_seg < 1) return 0;
    for (int k = 0; k < f->n_seg; ++k) {
        const TdbTerm *t = &f->seg[k].t[0];
        if (f->seg[k].n != 1 || t->kind != 0 || t->power != 0.0 || t->func >= 0) return 0;
        if (k == 0) *v = t->c;
        else if (t->c != *v) return 0;
    }
    return 1;
}

/* function fi becomes the constant v at every temperature */
static void tdb_func_set_const(Tdb *tb, int fi, double v)
{
    tdb_func_segs(tb, fi);
    TdbSeg *sg = &tb->func[fi].seg[0];
    memset(sg, 0, sizeof *sg);
    tb->func[fi].n_seg = 1;
    tb->func[fi].state = 0;
    sg->lo = 0.01; sg->hi = 1e12;
    sg->n = 1;
    sg->t[0].c = v;
    sg->t[0].kind = 0;
    sg->t[0].power = 0.0;
    sg->t[0].func = -1;
}

/* An expression is read into a sum of monomials c * T^p * ln(T)^q * F1^e1 * F2^e2 by
 * recursive descent, so '/' and '**' bind as written; tdb_mono_term then maps each
 * monomial onto a TdbTerm or fails. Anything the grammar does not cover is an error,
 * never skipped: a dropped "/T" once read 1000/T as 1000. */
typedef struct {
    double c, p, q;
    int nf, f[2];
    double e[2];
} TdbMono;

typedef struct TdbPoly {
    int n;
    TdbMono m[TDB_MAX_TERMS];
} TdbPoly;

static void tdb_ws(char **s)
{
    while (**s == ' ' || **s == '\t' || **s == '\r' || **s == '\n') (*s)++;
}

static void tdb_fail_at(Tdb *tb, const char *what, const char *at)
{
    char msg[160];
    int n = (int)strcspn(at, ";");
    if (n == 0) snprintf(msg, sizeof msg, "%s at the end of the expression", what);
    else snprintf(msg, sizeof msg, "%s at '%.*s'", what, n < 24 ? n : 24, at);
    tdb_fail(tb, msg);
}

static void tdb_fail_subset_at(Tdb *tb, const char *what, const char *at)
{
    char msg[160];
    int n = (int)strcspn(at, ";");
    snprintf(msg, sizeof msg, "%s at '%.*s'", what, n < 24 ? n : 24, at);
    tdb_fail_subset(tb, msg);
}

/* polynomials come from a pool so deep nesting costs no stack (WASM stacks are small) */
static TdbPoly *tdb_poly_new(Tdb *tb)
{
    TdbPoly *P;
    if (tb->n_poly >= TDB_POLY_POOL) tdb_fail(tb, "expression nested too deeply");
    P = &tb->poly[tb->n_poly++];
    P->n = 0;
    return P;
}

static int tdb_same_funcs(const TdbMono *a, const TdbMono *b)
{
    int i, j;
    if (a->nf != b->nf) return 0;
    for (i = 0; i < a->nf; ++i) {
        for (j = 0; j < b->nf; ++j)
            if (a->f[i] == b->f[j] && fabs(a->e[i] - b->e[j]) < 1e-12) break;
        if (j == b->nf) return 0;
    }
    return 1;
}

static void tdb_poly_add(Tdb *tb, TdbPoly *P, const TdbMono *m, double sign)
{
    int i;
    if (m->c == 0.0) return;
    for (i = 0; i < P->n; ++i) {
        TdbMono *a = &P->m[i];
        if (fabs(a->p - m->p) < 1e-12 && fabs(a->q - m->q) < 1e-12 && tdb_same_funcs(a, m)) {
            a->c += sign * m->c;
            if (a->c == 0.0) P->m[i] = P->m[--P->n];
            return;
        }
    }
    if (P->n >= TDB_MAX_TERMS) tdb_fail(tb, "too many terms in one segment");
    P->m[P->n] = *m;
    P->m[P->n].c *= sign;
    P->n++;
}

static void tdb_mono_mul(Tdb *tb, TdbMono *r, const TdbMono *a, const TdbMono *b)
{
    int i, j, k = 0;
    *r = *a;
    r->c *= b->c; r->p += b->p; r->q += b->q;
    for (i = 0; i < b->nf; ++i) {
        for (j = 0; j < r->nf; ++j)
            if (r->f[j] == b->f[i]) { r->e[j] += b->e[i]; break; }
        if (j < r->nf) continue;
        if (r->nf >= 2) tdb_fail_subset(tb, "product of three functions is outside the v1 subset");
        r->f[r->nf] = b->f[i]; r->e[r->nf] = b->e[i]; r->nf++;
    }
    for (i = 0; i < r->nf; ++i)          /* F/F cancels */
        if (fabs(r->e[i]) >= 1e-12) { r->f[k] = r->f[i]; r->e[k] = r->e[i]; k++; }
    r->nf = k;
}

/* A <- A * B */
static void tdb_poly_mul(Tdb *tb, TdbPoly *A, const TdbPoly *B)
{
    int mark = tb->n_poly, i, j;
    TdbPoly *R = tdb_poly_new(tb);
    for (i = 0; i < A->n; ++i)
        for (j = 0; j < B->n; ++j) {
            TdbMono m;
            tdb_mono_mul(tb, &m, &A->m[i], &B->m[j]);
            tdb_poly_add(tb, R, &m, 1.0);
        }
    *A = *R;
    tb->n_poly = mark;
}

/* A <- A ** x, defined only for a single monomial (or zero) */
static void tdb_poly_pow(Tdb *tb, TdbPoly *A, double x, const char *at)
{
    TdbMono *m = &A->m[0];
    int i;
    if (A->n == 0) {
        if (x < 0.0) tdb_fail_at(tb, "division by zero", at);
        if (x == 0.0) { memset(m, 0, sizeof *m); m->c = 1.0; A->n = 1; }
        return;
    }
    if (A->n > 1) {
        if (x == 1.0) return;
        tdb_fail_subset_at(tb, "power of a sum is outside the v1 subset", at);
    }
    if (m->c < 0.0 && x != floor(x))
        tdb_fail_at(tb, "fractional power of a negative number", at);
    m->c = pow(m->c, x);
    if (!isfinite(m->c)) tdb_fail_at(tb, "power is not finite", at);
    m->p *= x; m->q *= x;
    for (i = 0; i < m->nf; ++i) m->e[i] *= x;
    if (x == 0.0) { m->p = m->q = 0.0; m->nf = 0; }
}

static int tdb_poly_const(const TdbPoly *A, double *v)
{
    if (A->n == 0) { *v = 0.0; return 1; }
    if (A->n == 1 && A->m[0].nf == 0 && A->m[0].p == 0.0 && A->m[0].q == 0.0) {
        *v = A->m[0].c;
        return 1;
    }
    return 0;
}

static void tdb_parse_sum(Tdb *tb, char **s, TdbPoly *out);
static void tdb_parse_unary(Tdb *tb, char **s, TdbPoly *out);

static void tdb_parse_atom(Tdb *tb, char **s, TdbPoly *out)
{
    TdbMono m;
    char c;
    memset(&m, 0, sizeof m);
    m.c = 1.0;
    out->n = 0;
    tdb_ws(s);
    c = **s;
    if (c == '(') {
        (*s)++;
        tdb_parse_sum(tb, s, out);
        tdb_ws(s);
        if (**s != ')') tdb_fail_at(tb, "missing ')'", *s);
        (*s)++;
        return;
    }
    if ((c >= '0' && c <= '9') || c == '.') {
        char *end = NULL;
        if (c == '0' && (*s)[1] == 'X') tdb_fail_at(tb, "bad number", *s);
        m.c = strtod(*s, &end);
        if (end == *s) tdb_fail_at(tb, "bad number", *s);
        *s = end;
    } else if (isalpha((unsigned char)c) || c == '_') {
        char name[NAME_MAX]; size_t n = 0;
        const char *start = *s;
        while (**s && (isalnum((unsigned char)**s) || **s == '_')) {
            if (n + 1 < sizeof name) name[n++] = **s;
            (*s)++;
        }
        if ((size_t)(*s - start) >= sizeof name)
            tdb_fail_long(tb, "function name", start, (size_t)(*s - start), sizeof name - 1);
        name[n] = '\0';
        if (tdb_peekc(*s) == '(') {
            int mark = tb->n_poly;
            TdbPoly *arg;
            double v;
            if (strcmp(name, "LN") != 0) {
                char msg[NAME_MAX + 48];
                snprintf(msg, sizeof msg, "%s(...) term is outside the v1 subset", name);
                tdb_fail_subset(tb, msg);
            }
            tdb_ws(s);
            (*s)++;
            arg = tdb_poly_new(tb);
            tdb_parse_sum(tb, s, arg);
            tdb_ws(s);
            if (**s != ')') tdb_fail_at(tb, "missing ')'", *s);
            (*s)++;
            if (tdb_poly_const(arg, &v)) {
                if (!(v > 0.0)) tdb_fail(tb, "LN of a number that is not positive");
                m.c = log(v);
            } else if (arg->n == 1 && arg->m[0].c == 1.0 && arg->m[0].p == 1.0 &&
                       arg->m[0].q == 0.0 && arg->m[0].nf == 0) {
                m.q = 1.0;
            } else {
                tdb_fail_subset(tb, "LN of anything but T or a number is outside the v1 subset");
            }
            tb->n_poly = mark;
        } else if (strcmp(name, "T") == 0) {
            m.p = 1.0;
        } else {
            int fi;
            if (**s == '#') (*s)++;
            fi = tdb_func_index(tb, name);
            if (fi < 0) {
                if (tb->n_func >= TDB_MAX_FUNCS) tdb_fail(tb, "too many functions");
                fi = tb->n_func++;
                snprintf(tb->func[fi].name, NAME_MAX, "%s", name);
                tb->func[fi].n_seg = 0;
                tb->func[fi].seg = NULL;
            }
            m.nf = 1; m.f[0] = fi; m.e[0] = 1.0;
        }
    } else {
        tdb_fail_at(tb, "expected a number, T, a function or '('", *s);
    }
    tdb_poly_add(tb, out, &m, 1.0);
}

/* '**' binds tighter than a unary minus on its left and takes a signed exponent on its
 * right: -T**2 is -(T^2), T**-1 is 1/T */
static void tdb_parse_power(Tdb *tb, char **s, TdbPoly *out)
{
    tdb_parse_atom(tb, s, out);
    tdb_ws(s);
    if ((*s)[0] == '*' && (*s)[1] == '*') {
        int mark = tb->n_poly;
        TdbPoly *ex = tdb_poly_new(tb);
        const char *at;
        double x;
        *s += 2;
        tdb_ws(s);
        at = *s;
        tdb_parse_unary(tb, s, ex);
        if (!tdb_poly_const(ex, &x)) tdb_fail_subset_at(tb, "exponent that is not a number", at);
        tdb_poly_pow(tb, out, x, at);
        tb->n_poly = mark;
    }
}

static void tdb_parse_unary(Tdb *tb, char **s, TdbPoly *out)
{
    tdb_ws(s);
    if (**s == '+') { (*s)++; tdb_parse_unary(tb, s, out); return; }
    if (**s == '-') {
        int i;
        (*s)++;
        tdb_parse_unary(tb, s, out);
        for (i = 0; i < out->n; ++i) out->m[i].c = -out->m[i].c;
        return;
    }
    tdb_parse_power(tb, s, out);
}

static void tdb_parse_product(Tdb *tb, char **s, TdbPoly *out)
{
    int mark = tb->n_poly;
    TdbPoly *f = tdb_poly_new(tb);
    tdb_parse_unary(tb, s, out);
    for (;;) {
        const char *at;
        tdb_ws(s);
        if ((*s)[0] == '*' && (*s)[1] != '*') {
            (*s)++;
            tdb_parse_unary(tb, s, f);
            tdb_poly_mul(tb, out, f);
        } else if (**s == '/') {
            (*s)++;
            tdb_ws(s);
            at = *s;
            tdb_parse_unary(tb, s, f);
            if (f->n == 0) tdb_fail_at(tb, "division by zero", at);
            if (f->n > 1) tdb_fail_subset_at(tb, "division by a sum is outside the v1 subset", at);
            tdb_poly_pow(tb, f, -1.0, at);
            tdb_poly_mul(tb, out, f);
        } else {
            break;
        }
    }
    tb->n_poly = mark;
}

static void tdb_parse_sum(Tdb *tb, char **s, TdbPoly *out)
{
    int mark = tb->n_poly, i;
    TdbPoly *t = tdb_poly_new(tb);
    out->n = 0;
    tdb_parse_product(tb, s, t);
    for (i = 0; i < t->n; ++i) tdb_poly_add(tb, out, &t->m[i], 1.0);
    for (;;) {
        double sign;
        tdb_ws(s);
        if (**s != '+' && **s != '-') break;
        sign = (**s == '-') ? -1.0 : 1.0;
        (*s)++;
        tdb_parse_product(tb, s, t);
        for (i = 0; i < t->n; ++i) tdb_poly_add(tb, out, &t->m[i], sign);
    }
    tb->n_poly = mark;
}

static void tdb_mono_term(Tdb *tb, const TdbMono *m, TdbTerm *t)
{
    int tpart = 0;   /* 0 none, 1 T^p, 2 T*ln(T): the tmul codes */
    memset(t, 0, sizeof *t);
    t->c = m->c;
    t->func = -1; t->func2 = -1; t->fpow = 1.0; t->fpow2 = 1.0;
    if (fabs(m->q) < 1e-12) tpart = fabs(m->p) < 1e-12 ? 0 : 1;
    else if (fabs(m->q - 1.0) < 1e-12 && fabs(m->p - 1.0) < 1e-12) tpart = 2;
    else tdb_fail_subset(tb, "LN(T) other than in T*LN(T) is outside the v1 subset");
    if (tpart == 1) t->power = m->p;
    if (m->nf == 0) {
        t->kind = tpart == 2 ? 1 : 0;
        return;
    }
    t->kind = 2;
    t->tmul = tpart;
    t->func = m->f[0]; t->fpow = m->e[0];
    if (m->nf == 2) { t->func2 = m->f[1]; t->fpow2 = m->e[1]; }
}

static void tdb_parse_expr(Tdb *tb, char **s, TdbSeg *seg)
{
    int mark = tb->n_poly, i;
    TdbPoly *P = tdb_poly_new(tb);
    tdb_ws(s);
    if (**s != ';' && **s != '\0') {
        tdb_parse_sum(tb, s, P);
        tdb_ws(s);
        if (**s != ';' && **s != '\0') tdb_fail_at(tb, "unexpected text in expression", *s);
    }
    seg->n = 0;
    for (i = 0; i < P->n; ++i) {
        if (seg->n >= TDB_MAX_TERMS) tdb_fail(tb, "too many terms in one segment");
        tdb_mono_term(tb, &P->m[i], &seg->t[seg->n++]);
    }
    tb->n_poly = mark;
}

/* Parse "lowT expr ; T Y expr ; ... T N [ref]" into segments. */
static int tdb_parse_piecewise(Tdb *tb, char **s, TdbSeg *seg, int max_seg)
{
    char buf[NAME_MAX];
    char *end = NULL;
    double lo;
    int n = 0;
    if (!tdb_word(tb, s, buf, sizeof buf)) tdb_fail(tb, "missing lower temperature limit");
    if (buf[0] == ',') {          /* ",," : the TEMP_LIM default */
        if (tdb_peekc(*s) == ',') { tdb_ws(s); (*s)++; }
        lo = tb->t_lo;
    } else {
        lo = strtod(buf, &end);
        if (end == buf) tdb_fail(tb, "bad lower temperature limit");
    }
    for (;;) {
        double hi;
        if (n >= max_seg) tdb_fail(tb, "too many temperature intervals");
        seg[n].lo = lo;
        tdb_parse_expr(tb, s, &seg[n]);
        while (**s == ' ' || **s == '\t' || **s == '\r' || **s == '\n') (*s)++;
        if (**s == ';') (*s)++;
        while (tdb_peekc(*s) == ',') { tdb_ws(s); (*s)++; }
        if (!tdb_word(tb, s, buf, sizeof buf)) { seg[n].hi = tb->t_hi; n++; break; }
        hi = strtod(buf, &end);
        if (end == buf) { seg[n].hi = tb->t_hi; n++; break; }  /* no limit: N or a reference */
        if (*end) tdb_fail(tb, "bad upper temperature limit");
        seg[n].hi = hi; n++;
        if (!tdb_word(NULL, s, buf, sizeof buf)) break;
        if (buf[0] == 'Y') { lo = hi; continue; }
        break;   /* 'N': the rest of the statement is the reference */
    }
    return n;
}

/* Read a FUNCTION body into function fi. A body outside the subset leaves the function
 * marked rather than failing the file; using it fails then. */
static void tdb_read_function(Tdb *tb, char **s, int fi)
{
    jmp_buf jb;
    jmp_buf *outer = tb->subset_jb;
    int mark = tb->n_poly;
    TdbFunc *f = &tb->func[fi];
    tdb_func_segs(tb, fi);
    free(f->why);
    f->why = NULL;
    f->state = 0;
    if (setjmp(jb) == 0) {
        tb->subset_jb = &jb;
        f->n_seg = tdb_parse_piecewise(tb, s, f->seg, TDB_MAX_SEG);
    } else {
        f = &tb->func[fi];
        f->n_seg = 0;
        f->why = malloc(strlen(tb->lx->err) + 1);
        if (!f->why) { tb->subset_jb = outer; tdb_fail(tb, "out of memory"); }
        memcpy(f->why, tb->lx->err, strlen(tb->lx->err) + 1);
        tb->lx->err[0] = '\0';
        tb->n_poly = mark;
    }
    tb->subset_jb = outer;
}

/* ---- resolution: inline function references, splitting at breakpoints ---- */

static void tdb_resolve_func(Tdb *tb, int fi);

/* Fold the constant function factors of a kind-2 term into *cmul and return the one that
 * is not constant (resolved), or -1. */
static int tdb_term_var(Tdb *tb, const TdbTerm *t, double *cmul)
{
    int fs[2] = { t->func, t->func2 }, var = -1, j;
    double es[2] = { t->fpow, t->fpow2 };
    for (j = 0; j < 2; ++j) {
        double cv;
        if (fs[j] < 0) continue;
        if (tdb_func_const(tb, fs[j], &cv)) {
            cv = pow(cv, es[j]);
            if (!isfinite(cv)) tdb_fail(tb, "power of a function is not finite (a zero divisor?)");
            if (cmul) *cmul *= cv;
            continue;
        }
        if (var >= 0) tdb_fail(tb, "product of two non-constant functions is outside the v1 subset");
        if (fabs(es[j] - 1.0) >= 1e-12)
            tdb_fail(tb, "power of a non-constant function is outside the v1 subset");
        var = fs[j];
    }
    if (var >= 0 && t->tmul) tdb_fail(tb, "function times T-power is outside the v1 subset");
    return var;
}

static void tdb_collect_breaks(Tdb *tb, const TdbSeg *seg, double lo, double hi,
                               double *br, int *n_br, int max_br)
{
    int i;
    for (i = 0; i < seg->n; ++i) {
        int fi, k;
        TdbFunc *f;
        if (seg->t[i].kind != 2) continue;
        fi = tdb_term_var(tb, &seg->t[i], NULL);
        if (fi < 0) continue;   /* folds to a constant */
        f = &tb->func[fi];
        for (k = 0; k < f->n_seg; ++k) {
            double b[2]; int j;
            b[0] = f->seg[k].lo; b[1] = f->seg[k].hi;
            for (j = 0; j < 2; ++j) {
                int seen = 0, m;
                if (b[j] <= lo + 1e-9 || b[j] >= hi - 1e-9) continue;
                for (m = 0; m < *n_br; ++m)
                    if (fabs(br[m] - b[j]) < 1e-9) { seen = 1; break; }
                if (!seen) {
                    if (*n_br >= max_br) tdb_fail(tb, "too many interval breakpoints");
                    br[(*n_br)++] = b[j];
                }
            }
        }
    }
}

static void tdb_add_term(Tdb *tb, TdbSeg *dst, double c, int kind, double power)
{
    int i;
    if (fabs(c) < 1e-300) return;
    for (i = 0; i < dst->n; ++i) {
        if (dst->t[i].kind == kind &&
            (kind == 1 || fabs(dst->t[i].power - power) < 1e-12)) {
            dst->t[i].c += c;
            return;
        }
    }
    if (dst->n >= TDB_MAX_TERMS) tdb_fail(tb, "too many terms after expansion");
    dst->t[dst->n].c = c;
    dst->t[dst->n].kind = kind;
    dst->t[dst->n].power = power;
    dst->t[dst->n].func = -1;
    dst->t[dst->n].func2 = -1;
    dst->t[dst->n].fpow = 1.0; dst->t[dst->n].fpow2 = 1.0;
    dst->t[dst->n].tmul = 0;
    dst->n++;
}

static void tdb_expand_into(Tdb *tb, const TdbSeg *seg, double lo, double hi,
                            double scale, TdbSeg *out, int *n_out, int max_out)
{
    double br[TDB_MAX_SEG * 4]; int n_br = 0;
    double a;
    int piece, i;
    tdb_collect_breaks(tb, seg, lo, hi, br, &n_br, (int)(sizeof br / sizeof br[0]));
    for (i = 1; i < n_br; ++i) {
        double v = br[i]; int j = i - 1;
        while (j >= 0 && br[j] > v) { br[j + 1] = br[j]; j--; }
        br[j + 1] = v;
    }
    a = lo;
    for (piece = 0; piece <= n_br; ++piece) {
        double b = (piece < n_br) ? br[piece] : hi;
        TdbSeg *dst = NULL;
        if (b <= a + 1e-9) { a = b; continue; }
        for (i = 0; i < *n_out; ++i)
            if (fabs(out[i].lo - a) < 1e-9 && fabs(out[i].hi - b) < 1e-9) { dst = &out[i]; break; }
        if (!dst) {
            if (*n_out >= max_out) tdb_fail(tb, "too many intervals after expansion");
            dst = &out[(*n_out)++];
            dst->lo = a; dst->hi = b; dst->n = 0;
        }
        for (i = 0; i < seg->n; ++i) {
            const TdbTerm *t = &seg->t[i];
            TdbFunc *f;
            const TdbSeg *src = NULL;
            int k;
            if (t->kind != 2) {
                tdb_add_term(tb, dst, scale * t->c, t->kind, t->power);
                continue;
            }
            {
                double cmul = scale * t->c;
                int fmain = tdb_term_var(tb, t, &cmul);
                if (fmain < 0) {
                    tdb_add_term(tb, dst, cmul, t->tmul == 2 ? 1 : 0,
                                 t->tmul == 1 ? t->power : 0.0);
                    continue;
                }
                f = &tb->func[fmain];
                for (k = 0; k < f->n_seg; ++k)
                    if (a >= f->seg[k].lo - 1e-9 && b <= f->seg[k].hi + 1e-9) { src = &f->seg[k]; break; }
                if (!src && f->n_seg > 0)
                    src = (a < f->seg[0].lo) ? &f->seg[0] : &f->seg[f->n_seg - 1];
                if (!src) tdb_fail(tb, "reference to an empty function");
                for (k = 0; k < src->n; ++k) {
                    if (src->t[k].kind == 2) tdb_fail(tb, "unresolved nested reference");
                    tdb_add_term(tb, dst, cmul * src->t[k].c,
                                 src->t[k].kind, src->t[k].power);
                }
            }
        }
        a = b;
    }
}

static void tdb_resolve_func(Tdb *tb, int fi)
{
    TdbFunc *f = &tb->func[fi];
    TdbSeg *out; int n_out = 0;
    int k, i;
    if (f->state == 2) return;
    if (f->state == 1) tdb_fail(tb, "circular function reference");
    if (f->why) {
        char msg[sizeof tb->lx->err];
        fmt_msg(msg, sizeof msg, "function %s is used but cannot be evaluated (%s)", f->name, f->why);
        tdb_fail(tb, msg);
    }
    if (f->n_seg == 0) {
        snprintf(tb->lx->err, sizeof tb->lx->err,
                 "TDB: function %s referenced but never defined", f->name);
        longjmp(tb->lx->jb, 1);
    }
    out = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
    if (!out) tdb_fail(tb, "out of memory");
    f->state = 1;
    for (k = 0; k < f->n_seg; ++k)
        tdb_expand_into(tb, &f->seg[k], f->seg[k].lo, f->seg[k].hi, 1.0,
                        out, &n_out, TDB_MAX_SEG);
    for (i = 1; i < n_out; ++i) {
        TdbSeg v = out[i]; int j = i - 1;
        while (j >= 0 && out[j].lo > v.lo) { out[j + 1] = out[j]; j--; }
        out[j + 1] = v;
    }
    f->n_seg = n_out;
    memcpy(f->seg, out, (size_t)n_out * sizeof(TdbSeg));
    free(out);
    f->state = 2;
}

/* If the function resolves to a pure constant (the SGTE UNTIER/TROIS idiom),
 * return 1 and the value; used to fold products and powers of such refs. */
static int tdb_func_const(Tdb *tb, int fi, double *val)
{
    TdbFunc *f;
    int k;
    tdb_resolve_func(tb, fi);
    f = &tb->func[fi];
    if (f->n_seg < 1) return 0;
    if (f->seg[0].n == 0) { *val = 0.0; }
    else if (f->seg[0].n == 1 && f->seg[0].t[0].kind == 0 &&
             fabs(f->seg[0].t[0].power) < 1e-12) *val = f->seg[0].t[0].c;
    else return 0;
    for (k = 1; k < f->n_seg; ++k) {
        if (f->seg[k].n == 0) { if (fabs(*val) > 1e-300) return 0; continue; }
        if (!(f->seg[k].n == 1 && f->seg[k].t[0].kind == 0 &&
              fabs(f->seg[k].t[0].power) < 1e-12 &&
              fabs(f->seg[k].t[0].c - *val) < 1e-9 * (1.0 + fabs(*val)))) return 0;
    }
    return 1;
}

static int tdb_resolve_param(Tdb *tb, TdbSeg *raw, int n_raw, TdbSeg *out, int max_out)
{
    int n_out = 0, k, i;
    for (k = 0; k < n_raw; ++k)
        tdb_expand_into(tb, &raw[k], raw[k].lo, raw[k].hi, 1.0, out, &n_out, max_out);
    for (i = 1; i < n_out; ++i) {
        TdbSeg v = out[i]; int j = i - 1;
        while (j >= 0 && out[j].lo > v.lo) { out[j + 1] = out[j]; j--; }
        out[j + 1] = v;
    }
    return n_out;
}

/* ---- conversion into the shared Db representation ---- */

static void *tdb_alloc(Tdb *tb, size_t n)
{
    void *p = calloc(1, n);
    if (!p) tdb_fail(tb, "out of memory");
    return p;
}

/* Basis terms map onto the ChemSage coefficient slots (1, T, T ln T, T^2,
 * T^3, 1/T); every other power becomes an additional (coeff, exponent) pair. */
static void tdb_fill_endmember(Tdb *tb, Endmember *em, const TdbSeg *seg, int n_seg)
{
    int k;
    em->n_intervals = n_seg > 0 ? n_seg : 1;
    em->intervals = tdb_alloc(tb, (size_t)em->n_intervals * sizeof(Interval));
    em->t_lo = n_seg > 0 ? seg[0].lo : NAN;
    em->t_top = n_seg > 0 ? seg[n_seg - 1].hi : NAN;
    if (n_seg == 0) { em->intervals[0].t_max = 1e12; return; }
    for (k = 0; k < n_seg; ++k) {
        Interval *iv = &em->intervals[k];
        int n_add = 0, i, j;
        iv->t_max = seg[k].hi;
        for (i = 0; i < seg[k].n; ++i) {
            const TdbTerm *t = &seg[k].t[i];
            double p;
            if (t->kind == 1) { iv->coeff[2] += t->c; continue; }   /* T ln T */
            p = t->power;
            if      (fabs(p - 0.0) < 1e-12) iv->coeff[0] += t->c;
            else if (fabs(p - 1.0) < 1e-12) iv->coeff[1] += t->c;
            else if (fabs(p - 2.0) < 1e-12) iv->coeff[3] += t->c;
            else if (fabs(p - 3.0) < 1e-12) iv->coeff[4] += t->c;
            else if (fabs(p + 1.0) < 1e-12) iv->coeff[5] += t->c;
            else n_add++;
        }
        if (n_add) {
            iv->n_add = n_add;
            iv->add_c = tdb_alloc(tb, (size_t)n_add * sizeof(double));
            iv->add_e = tdb_alloc(tb, (size_t)n_add * sizeof(double));
            j = 0;
            for (i = 0; i < seg[k].n; ++i) {
                const TdbTerm *t = &seg[k].t[i];
                double p;
                if (t->kind != 0) continue;
                p = t->power;
                if (fabs(p) < 1e-12 || fabs(p - 1.0) < 1e-12 || fabs(p - 2.0) < 1e-12 ||
                    fabs(p - 3.0) < 1e-12 || fabs(p + 1.0) < 1e-12) continue;
                iv->add_c[j] = t->c; iv->add_e[j] = p; j++;
            }
        }
    }
    /* the last interval is carried on above its upper bound, as for ChemSage data; t_top
     * keeps the bound as written, so a use above it is logged (endmember_gibbs) */
    em->intervals[em->n_intervals - 1].t_max = 1e12;
}

static void tdb_fill_excess(Tdb *tb, double *coeff6, const TdbSeg *seg, int n_seg)
{
    int i;
    if (n_seg > 1) tdb_fail(tb, "piecewise interaction parameter is outside the v1 subset");
    if (n_seg == 0) return;
    for (i = 0; i < seg[0].n; ++i) {
        const TdbTerm *t = &seg[0].t[i];
        double p;
        if (t->kind == 1) { coeff6[2] += t->c; continue; }
        p = t->power;
        if      (fabs(p - 0.0) < 1e-12) coeff6[0] += t->c;
        else if (fabs(p - 1.0) < 1e-12) coeff6[1] += t->c;
        else if (fabs(p - 2.0) < 1e-12) coeff6[3] += t->c;
        else if (fabs(p - 3.0) < 1e-12) coeff6[4] += t->c;
        else if (fabs(p + 1.0) < 1e-12) coeff6[5] += t->c;
        else tdb_fail(tb, "interaction parameter with a non-polynomial term is outside the v1 subset");
    }
}

static const TdbSpecies *tdb_species(Tdb *tb, const char *name)
{
    int i;
    for (i = 0; i < tb->n_sp; ++i)
        if (strcmp(tb->sp[i].name, name) == 0) return &tb->sp[i];
    return NULL;
}

static int tdb_element_index(Tdb *tb, const char *name)
{
    int i;
    for (i = 0; i < tb->n_el; ++i)
        if (strcmp(tb->el_name[i], name) == 0) return i;
    return -1;
}

/* parse a species stoichiometry string like AL2O3 or NA1CL1 or O1/-2 */
static void tdb_parse_composition(Tdb *tb, const char *s, TdbSpecies *sp)
{
    const char *p = s;
    sp->n_el = 0; sp->atoms = 0.0; sp->charge = 0.0;
    while (*p && *p != '/') {
        char el[3];
        char *end = NULL;
        double n;
        el[0] = el[1] = el[2] = '\0';
        if (!isalpha((unsigned char)*p)) tdb_fail(tb, "bad species stoichiometry");
        el[0] = *p++;
        if (isalpha((unsigned char)*p)) {
            char two[3];
            two[0] = el[0]; two[1] = *p; two[2] = '\0';
            if (tdb_element_index(tb, two) >= 0) { el[1] = *p; p++; }
        }
        n = strtod(p, &end);
        if (end == p) n = 1.0; else p = end;
        if (strcmp(el, "VA") != 0) {
            int ei = tdb_element_index(tb, el);
            if (ei < 0) tdb_fail(tb, "species uses an element not declared");
            if (sp->n_el >= 8) tdb_fail(tb, "species with too many elements");
            sp->el[sp->n_el] = ei; sp->n[sp->n_el] = n; sp->n_el++;
            sp->atoms += n;
        }
        if (*p == '/') break;
    }
    if (*p == '/') sp->charge = strtod(p + 1, NULL);
}

/* ---- assemble a :Q (MQMQA / SUBQ) phase from the MQ* records ---- */

static int tdb_q_name_index(char (*names)[NAME_MAX], int n, const char *want)
{
    int i;
    for (i = 0; i < n; ++i)
        if (strcmp(names[i], want) == 0) return i;
    return -1;
}

static void tdb_build_q_phase(Tdb *tb, Db *db, TdbPhase *tp)
{
    Phase *ph = &db->phases[db->n_phases++];
    int ncat, nan, i, k, q;
    TdbSeg *out = calloc(TDB_MAX_SEG, sizeof(TdbSeg));   /* heap: WASM stacks are small */
    if (!out) tdb_fail(tb, "out of memory");
    memset(ph, 0, sizeof *ph);
    snprintf(ph->name, NAME_MAX, "%s", tp->name);
    ph->kind = 0;
    ph->soln_type = 1;   /* SUBQ */
    if (tp->n_subl != 2) tdb_fail(tb, ":Q phase must have two sublattices (cations : anions)");
    ncat = tp->ncon[0]; nan = tp->ncon[1];
    if (ncat < 1 || nan < 1) tdb_fail(tb, ":Q phase with an empty sublattice");
    ph->n_cat = ncat; ph->n_an = nan;
    ph->cat_name = calloc((size_t)ncat, NAME_MAX);
    ph->an_name = calloc((size_t)nan, NAME_MAX);
    ph->cat_charge = calloc((size_t)ncat, sizeof(double));
    ph->an_charge = calloc((size_t)nan, sizeof(double));
    ph->cat_group = calloc((size_t)ncat, sizeof(int));
    ph->an_group = calloc((size_t)nan, sizeof(int));
    if (!ph->cat_name || !ph->an_name || !ph->cat_charge || !ph->an_charge ||
        !ph->cat_group || !ph->an_group) tdb_fail(tb, "out of memory");
    for (i = 0; i < ncat; ++i) {
        const TdbSpecies *sp = tdb_species(tb, tp->con[0][i]);
        snprintf(ph->cat_name[i], NAME_MAX, "%s", tp->con[0][i]);
        ph->cat_charge[i] = sp ? fabs(sp->charge) : 0.0;
        if (ph->cat_charge[i] <= 0.0) tdb_fail(tb, ":Q cation without a declared charge (SPECIES .../+n)");
        ph->cat_group[i] = 1;
    }
    for (k = 0; k < nan; ++k) {
        const TdbSpecies *sp = tdb_species(tb, tp->con[1][k]);
        snprintf(ph->an_name[k], NAME_MAX, "%s", tp->con[1][k]);
        ph->an_charge[k] = sp ? fabs(sp->charge) : 0.0;
        if (ph->an_charge[k] <= 0.0) tdb_fail(tb, ":Q anion without a declared charge (SPECIES .../-n)");
        ph->an_group[k] = 1;
    }
    /* pairs, cation-major over the constituent lists */
    ph->n_pairs = ncat * nan;
    ph->pairs = calloc((size_t)ph->n_pairs, sizeof(Endmember));
    if (!ph->pairs) tdb_fail(tb, "out of memory");
    for (i = 0; i < ncat; ++i) for (k = 0; k < nan; ++k) {
        Endmember *em = &ph->pairs[i * nan + k];
        em->cat_idx = i; em->an_idx = k;
        em->zeta = 0.0;
        em->stoich_quad[0] = 1.0;
    }
    /* walk the MQ records for this phase */
    ph->n_quads = 0;
    { int nz = 0, nx = 0;
      for (q = 0; q < tb->n_mq; ++q) {
          if (strcmp(tb->mq[q].phase, tp->name) != 0) continue;
          if (tb->mq[q].kind == 3) nz++;
          if (tb->mq[q].kind == 4) nx++;
      }
      ph->mqmz = calloc((size_t)(nz > 0 ? nz : 1), sizeof(Mqmz));
      ph->mqmx = calloc((size_t)(nx > 0 ? nx : 1), sizeof(Mqmx));
      if (!ph->mqmz || !ph->mqmx) tdb_fail(tb, "out of memory");
    }
    for (q = 0; q < tb->n_mq; ++q) {
        TdbMq *mq = &tb->mq[q];
        if (strcmp(mq->phase, tp->name) != 0) continue;
        if (mq->kind == 0 || mq->kind == 1 || mq->kind == 2) {
            int ci, ai;
            Endmember *em;
            if (mq->n_names < 2) tdb_fail(tb, "MQ pair statement needs cation and anion");
            ci = tdb_q_name_index(tp->con[0], ncat, mq->names[0]);
            ai = tdb_q_name_index(tp->con[1], nan, mq->names[1]);
            if (ci < 0 || ai < 0) tdb_fail(tb, "MQ pair names a constituent not in the phase");
            em = &ph->pairs[ci * nan + ai];
            if (mq->kind == 0) {
                int n;
                memset(out, 0, TDB_MAX_SEG * sizeof(TdbSeg));
                n = tdb_resolve_param(tb, mq->expr, mq->n_seg, out, TDB_MAX_SEG);
                tdb_fill_endmember(tb, em, out, n);
            } else if (mq->kind == 1) {
                if (mq->n_vals >= 1) em->zeta = mq->vals[0];
            } else {
                int v;
                for (v = 0; v < mq->n_vals && v < 5; ++v) em->stoich_quad[v] = mq->vals[v];
            }
        } else if (mq->kind == 3) {
            Mqmz *z = &ph->mqmz[ph->n_quads];
            int A, B, X, Y, v;
            if (mq->n_names < 4) tdb_fail(tb, "MQZ needs four constituent names");
            A = tdb_q_name_index(tp->con[0], ncat, mq->names[0]);
            B = tdb_q_name_index(tp->con[0], ncat, mq->names[1]);
            X = tdb_q_name_index(tp->con[1], nan, mq->names[2]);
            Y = tdb_q_name_index(tp->con[1], nan, mq->names[3]);
            if (A < 0 || B < 0 || X < 0 || Y < 0) tdb_fail(tb, "MQZ names a constituent not in the phase");
            if (mq->n_vals < 4) tdb_fail(tb, "MQZ needs four coordination numbers");
            if (A <= B) { z->A = A; z->B = B; z->Z[0] = mq->vals[0]; z->Z[1] = mq->vals[1]; }
            else        { z->A = B; z->B = A; z->Z[0] = mq->vals[1]; z->Z[1] = mq->vals[0]; }
            if (X <= Y) { z->X = X; z->Y = Y; z->Z[2] = mq->vals[2]; z->Z[3] = mq->vals[3]; }
            else        { z->X = Y; z->Y = X; z->Z[2] = mq->vals[3]; z->Z[3] = mq->vals[2]; }
            (void)v;
            ph->n_quads++;
        } else if (mq->kind == 4) {
            Mqmx *x = &ph->mqmx[ph->n_mqmx];
            int n, A, B, X, Y, t;
            memset(out, 0, TDB_MAX_SEG * sizeof(TdbSeg));
            if (mq->n_names < 4) tdb_fail(tb, "MQX needs four constituent names");
            A = tdb_q_name_index(tp->con[0], ncat, mq->names[0]);
            B = tdb_q_name_index(tp->con[0], ncat, mq->names[1]);
            X = tdb_q_name_index(tp->con[1], nan, mq->names[2]);
            Y = tdb_q_name_index(tp->con[1], nan, mq->names[3]);
            if (A < 0 || B < 0 || X < 0 || Y < 0) tdb_fail(tb, "MQX names a constituent not in the phase");
            x->code = mq->code;
            x->A = A; x->B = B; x->X = X; x->Y = Y;
            x->mix = (A != B && X == Y) ? 0 : (A == B && X != Y) ? 1 : -1;
            x->exp[0] = mq->exp_p; x->exp[1] = mq->exp_q;
            /* the ternary exponent lives in exp[2] (see mqmqa_ph_mqmx_ternary) */
            x->exp[2] = (mq->exp_r >= 0) ? mq->exp_r : 0; x->exp[3] = 0;
            x->add_cat = -1;
            x->add_an = -1;
            if (mq->exp_r >= 0 && mq->n_names >= 5) {
                t = tdb_q_name_index(tp->con[0], ncat, mq->names[4]);
                if (t < 0) tdb_fail(tb, "MQX ternary cation not in the phase");
                x->add_cat = t;
            }
            x->coeff = calloc((size_t)db->n_excess, sizeof(double));
            if (!x->coeff) tdb_fail(tb, "out of memory");
            n = tdb_resolve_param(tb, mq->expr, mq->n_seg, out, TDB_MAX_SEG);
            tdb_fill_excess(tb, x->coeff, out, n);
            x->t_lo = n ? out[0].lo : NAN;
            x->t_hi = n ? out[n - 1].hi : NAN;
            ph->n_mqmx++;
        } else if (mq->kind == 5) {
            int t = tdb_q_name_index(tp->con[0], ncat, mq->names[0]);
            if (t >= 0) { if (mq->n_vals >= 1) ph->cat_group[t] = (int)mq->vals[0]; }
            else {
                t = tdb_q_name_index(tp->con[1], nan, mq->names[0]);
                if (t >= 0 && mq->n_vals >= 1) ph->an_group[t] = (int)mq->vals[0];
            }
        }
    }
    /* every pair needs a Gibbs function */
    for (i = 0; i < ph->n_pairs; ++i)
        if (!ph->pairs[i].intervals)
            tdb_fail(tb, ":Q phase pair without an MQG parameter");
    free(out);
}

/* ---- assemble the Db ---- */

static Db *tdb_build_db(Tdb *tb)
{
    Db *db = calloc(1, sizeof(Db));
    int i, p, q, s;
    if (!db) tdb_fail(tb, "out of memory");
    db->n_el = tb->n_el;
    db->el_name = calloc((size_t)tb->n_el, NAME_MAX);
    db->el_mass = calloc((size_t)tb->n_el, sizeof(double));
    if (!db->el_name || !db->el_mass) tdb_fail(tb, "out of memory");
    for (i = 0; i < tb->n_el; ++i) {
        snprintf(db->el_name[i], NAME_MAX, "%s", tb->el_name[i]);
        db->el_mass[i] = tb->el_mass[i];
    }
    db->el_ref = calloc((size_t)(tb->n_el > 0 ? tb->n_el : 1), NAME_MAX);
    db->el_h298 = calloc((size_t)(tb->n_el > 0 ? tb->n_el : 1), sizeof(double));
    db->el_s298 = calloc((size_t)(tb->n_el > 0 ? tb->n_el : 1), sizeof(double));
    db->sp = calloc((size_t)(tb->n_sp > 0 ? tb->n_sp : 1), sizeof(DbSpecies));
    if (!db->el_ref || !db->el_h298 || !db->el_s298 || !db->sp) tdb_fail(tb, "out of memory");
    for (i = 0; i < tb->n_el; ++i) {
        snprintf(db->el_ref[i], NAME_MAX, "%s", tb->el_ref[i]);
        db->el_h298[i] = tb->el_h[i];
        db->el_s298[i] = tb->el_s[i];
    }
    db->n_sp = tb->n_sp;
    db->lim_lo = db->lim_hi = NAN;
    /* the limits the constants were written with stand in for theirs; else the first
     * parameter's (a parameter's last limit can be where its data end, not a range) */
    for (i = 0; i < tb->n_mq && isnan(db->lim_hi); ++i)
        if (tb->mq[i].kind != 0 && tb->mq[i].kind != 4 && isfinite(tb->mq[i].c_hi)) {
            db->lim_lo = tb->mq[i].c_lo;
            db->lim_hi = tb->mq[i].c_hi;
        }
    const int no_const_lim = isnan(db->lim_hi);
    if (no_const_lim && tb->n_par > 0 && tb->par[0].n_seg > 0) {
        db->lim_lo = tb->par[0].expr[0].lo;
        db->lim_hi = tb->par[0].expr[tb->par[0].n_seg - 1].hi;
    } else if (no_const_lim && tb->n_mq > 0 && tb->mq[0].n_seg > 0) {
        db->lim_lo = tb->mq[0].expr[0].lo;
        db->lim_hi = tb->mq[0].expr[tb->mq[0].n_seg - 1].hi;
    }
    for (i = 0; i < tb->n_sp; ++i) {
        DbSpecies *d = &db->sp[i];
        const TdbSpecies *sp = &tb->sp[i];
        snprintf(d->name, NAME_MAX, "%s", sp->name);
        d->n_el = sp->n_el;
        memcpy(d->el, sp->el, sizeof d->el);
        memcpy(d->n, sp->n, sizeof d->n);
        d->charge = sp->charge;
    }
    db->n_gibbs = 6;
    for (i = 0; i < 6; ++i) db->gibbs_idx[i] = i + 1;
    db->n_excess = 6;
    for (i = 0; i < 6; ++i) db->excess_idx[i] = i + 1;

    db->phases = calloc((size_t)(tb->n_ph > 0 ? tb->n_ph : 1), sizeof(Phase));
    db->stoich = calloc((size_t)(tb->n_ph > 0 ? tb->n_ph : 1), sizeof(Endmember));
    if (!db->phases || !db->stoich) tdb_fail(tb, "out of memory");

    for (p = 0; p < tb->n_ph; ++p) {
        TdbPhase *tp = &tb->ph[p];
        int is_stoich = 1;
        if (tp->is_q) { tdb_build_q_phase(tb, db, tp); continue; }
        if (tp->flags_order)
            tdb_fail(tb, "order-disorder phase model is outside the v1 subset");
        for (s = 0; s < tp->n_subl; ++s)
            if (tp->ncon[s] == 0) tdb_fail(tb, "phase with an empty sublattice");
        for (s = 0; s < tp->n_subl; ++s)
            if (tp->ncon[s] != 1) { is_stoich = 0; break; }
        /* A fixed-composition phase with a magnetic contribution (pure Fe as BCC_A2, Co17Er2)
         * is built as a one-endmember solution phase, which carries the magnetic term. */
        for (q = 0; is_stoich && q < tb->n_par; ++q)
            if (strcmp(tb->par[q].phase, tp->name) == 0 && tb->par[q].kind != 0) is_stoich = 0;

        if (is_stoich) {
            Endmember *em = &db->stoich[db->n_stoich];
            TdbSeg *out = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
            int found = 0, has_atoms = 0;
            if (!out) tdb_fail(tb, "out of memory");
            memset(em, 0, sizeof *em);
            snprintf(em->name, NAME_MAX, "%s", tp->name);
            em->stoich_el = calloc((size_t)tb->n_el, sizeof(double));
            if (!em->stoich_el) tdb_fail(tb, "out of memory");
            for (s = 0; s < tp->n_subl; ++s) {
                const TdbSpecies *sp = tdb_species(tb, tp->con[s][0]);
                int e;
                if (!sp) {
                    if (strcmp(tp->con[s][0], "VA") == 0) continue;
                    tdb_fail(tb, "constituent is not a declared species");
                }
                for (e = 0; e < sp->n_el; ++e) {
                    em->stoich_el[sp->el[e]] += tp->ratio[s] * sp->n[e];
                    has_atoms = 1;
                }
            }
            for (q = 0; q < tb->n_par; ++q)
                if (strcmp(tb->par[q].phase, tp->name) == 0 && tb->par[q].kind != 0)
                    note_lossy(tb->lx->lossy, sizeof tb->lx->lossy,
                               "magnetic parameters of the stoichiometric phase %s", tp->name);
            for (q = 0; q < tb->n_par; ++q) {
                int n;
                if (strcmp(tb->par[q].phase, tp->name) != 0) continue;
                if (tb->par[q].kind != 0) continue;
                n = tdb_resolve_param(tb, tb->par[q].expr, tb->par[q].n_seg,
                                      out, TDB_MAX_SEG);
                tdb_fill_endmember(tb, em, out, n);
                found = 1;
                break;
            }
            free(out);
            if (!found || !has_atoms) { free(em->stoich_el); em->stoich_el = NULL; continue; }
            db->n_stoich++;
            continue;
        }

        /* CEF solution phase */
        {
        Phase *ph = &db->phases[db->n_phases++];
        SublPhase *cf;
        int n_con = 0, n_em = 0, n_ex = 0;
        TdbSeg *out = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
        if (!out) tdb_fail(tb, "out of memory");
        memset(ph, 0, sizeof *ph);
        snprintf(ph->name, NAME_MAX, "%s", tp->name);
        ph->kind = 1;
        ph->soln_type = -1;
        cf = calloc(1, sizeof(SublPhase));
        if (!cf) tdb_fail(tb, "out of memory");
        ph->cef = cf;
        cf->n_subl = tp->n_subl;
        cf->site_ratio = calloc((size_t)tp->n_subl, sizeof(double));
        cf->subl_ncon = calloc((size_t)tp->n_subl, sizeof(int));
        cf->subl_off = calloc((size_t)tp->n_subl, sizeof(int));
        if (!cf->site_ratio || !cf->subl_ncon || !cf->subl_off) tdb_fail(tb, "out of memory");
        for (s = 0; s < tp->n_subl; ++s) {
            cf->site_ratio[s] = tp->ratio[s];
            cf->subl_ncon[s] = tp->ncon[s];
            cf->subl_off[s] = n_con;
            n_con += tp->ncon[s];
        }
        cf->n_con = n_con;
        cf->con_name = calloc((size_t)n_con, NAME_MAX);
        cf->con_atoms = calloc((size_t)n_con, sizeof(double));
        if (!cf->con_name || !cf->con_atoms) tdb_fail(tb, "out of memory");
        for (s = 0; s < tp->n_subl; ++s) {
            for (i = 0; i < tp->ncon[s]; ++i) {
                int fi = cf->subl_off[s] + i;
                const TdbSpecies *sp;
                snprintf(cf->con_name[fi], NAME_MAX, "%s", tp->con[s][i]);
                if (strcmp(tp->con[s][i], "VA") == 0) { cf->con_atoms[fi] = 0.0; continue; }
                sp = tdb_species(tb, tp->con[s][i]);
                if (!sp) tdb_fail(tb, "constituent is not a declared species");
                cf->con_atoms[fi] = sp->atoms;
            }
        }
        {
        int n_tcx = 0, n_bmx = 0;
        for (q = 0; q < tb->n_par; ++q) {
            int mixing = 0;
            if (strcmp(tb->par[q].phase, tp->name) != 0) continue;
            for (s = 0; s < tp->n_subl; ++s)
                if (tb->par[q].ncon[s] == 2) mixing++;
            if (mixing > 1) tdb_fail(tb, "interaction on two sublattices at once is outside the v1 subset");
            if (tb->par[q].kind == 0) { if (mixing == 0) n_em++; else n_ex++; }
            else if (mixing == 1) { if (tb->par[q].kind == 1) n_tcx++; else n_bmx++; }
        }
        cf->em = calloc((size_t)(n_em > 0 ? n_em : 1), sizeof(Endmember));
        cf->em_con = calloc((size_t)(n_em > 0 ? n_em : 1) * (size_t)tp->n_subl, sizeof(int));
        cf->ex = calloc((size_t)(n_ex > 0 ? n_ex : 1), sizeof(CefExcess));
        cf->tc_em = calloc((size_t)(n_em > 0 ? n_em : 1) * 6, sizeof(double));
        cf->bm_em = calloc((size_t)(n_em > 0 ? n_em : 1) * 6, sizeof(double));
        cf->tc_ex = calloc((size_t)(n_tcx > 0 ? n_tcx : 1), sizeof(CefExcess));
        cf->bm_ex = calloc((size_t)(n_bmx > 0 ? n_bmx : 1), sizeof(CefExcess));
        if (!cf->em || !cf->em_con || !cf->ex || !cf->tc_em || !cf->bm_em ||
            !cf->tc_ex || !cf->bm_ex) tdb_fail(tb, "out of memory");
        cf->magnetic = tp->flags_magnetic;
        cf->mag_afm = tp->flags_magnetic ? (tp->mag_afm != 0.0 ? tp->mag_afm : -1.0) : -1.0;
        cf->mag_p = tp->flags_magnetic ? (tp->mag_p > 0.0 ? tp->mag_p : 0.4) : 0.4;
        }
        for (q = 0; q < tb->n_par; ++q) {
            TdbParam *pa = &tb->par[q];
            int mixing_subl = -1, n;
            if (strcmp(pa->phase, tp->name) != 0) continue;
            if (pa->kind != 0) continue;   /* TC / BMAGN routed in the second pass */
            for (s = 0; s < tp->n_subl; ++s)
                if (pa->ncon[s] == 2) { mixing_subl = s; break; }
            n = tdb_resolve_param(tb, pa->expr, pa->n_seg, out, TDB_MAX_SEG);
            if (mixing_subl < 0) {
                Endmember *em = &cf->em[cf->n_em];
                memset(em, 0, sizeof *em);
                snprintf(em->name, NAME_MAX, "%s", tp->name);
                tdb_fill_endmember(tb, em, out, n);
                for (s = 0; s < tp->n_subl; ++s)
                    cf->em_con[cf->n_em * tp->n_subl + s] = pa->con[s][0];
                cf->n_em++;
            } else {
                CefExcess *ex = &cf->ex[cf->n_ex];
                int ci = pa->con[mixing_subl][0], cj = pa->con[mixing_subl][1];
                memset(ex, 0, sizeof *ex);
                ex->subl = mixing_subl;
                if (strcmp(tp->con[mixing_subl][ci], tp->con[mixing_subl][cj]) > 0) {
                    int t2 = ci; int k2, m2;
                    ci = cj; cj = t2;
                    if (pa->order % 2 == 1) {
                        /* odd RK order: swapping the pair flips the sign */
                        for (k2 = 0; k2 < pa->n_seg; ++k2)
                            for (m2 = 0; m2 < pa->expr[k2].n; ++m2)
                                pa->expr[k2].t[m2].c = -pa->expr[k2].t[m2].c;
                        n = tdb_resolve_param(tb, pa->expr, pa->n_seg, out, TDB_MAX_SEG);
                    }
                }
                ex->i = ci; ex->j = cj;
                ex->order = pa->order;
                ex->coeff = calloc(6, sizeof(double));
                ex->other = calloc((size_t)tp->n_subl, sizeof(int));
                if (!ex->coeff || !ex->other) tdb_fail(tb, "out of memory");
                tdb_fill_excess(tb, ex->coeff, out, n);
                ex->t_lo = n ? out[0].lo : NAN;
                ex->t_hi = n ? out[n - 1].hi : NAN;
                for (s = 0; s < tp->n_subl; ++s)
                    ex->other[s] = (s == mixing_subl) ? -1 : pa->con[s][0];
                cf->n_ex++;
            }
        }
        /* second pass: TC and BMAGN parameters onto the built endmember/excess frame */
        for (q = 0; q < tb->n_par; ++q) {
            TdbParam *pa = &tb->par[q];
            int mixing_subl = -1, n, e;
            double *slot6 = NULL;
            if (strcmp(pa->phase, tp->name) != 0 || pa->kind == 0) continue;
            for (s = 0; s < tp->n_subl; ++s)
                if (pa->ncon[s] == 2) { mixing_subl = s; break; }
            n = tdb_resolve_param(tb, pa->expr, pa->n_seg, out, TDB_MAX_SEG);
            if (mixing_subl < 0) {
                for (e = 0; e < cf->n_em; ++e) {
                    int match = 1;
                    for (s = 0; s < tp->n_subl; ++s)
                        if (cf->em_con[e * tp->n_subl + s] != pa->con[s][0]) { match = 0; break; }
                    if (match) { slot6 = (pa->kind == 1 ? cf->tc_em : cf->bm_em) + e * 6; break; }
                }
                if (!slot6) {           /* TC/BMAGN for an endmember with no G: inert */
                    note_lossy(tb->lx->lossy, sizeof tb->lx->lossy,
                               "a magnetic parameter of %s on an endmember with no G", tp->name);
                    continue;
                }
                tdb_fill_excess(tb, slot6, out, n);
            } else {
                CefExcess *ex = (pa->kind == 1) ? &cf->tc_ex[cf->n_tcx] : &cf->bm_ex[cf->n_bmx];
                int ci = pa->con[mixing_subl][0], cj = pa->con[mixing_subl][1];
                memset(ex, 0, sizeof *ex);
                ex->subl = mixing_subl;
                if (strcmp(tp->con[mixing_subl][ci], tp->con[mixing_subl][cj]) > 0) {
                    int t2 = ci; int k2, m2;
                    ci = cj; cj = t2;
                    if (pa->order % 2 == 1) {
                        for (k2 = 0; k2 < pa->n_seg; ++k2)
                            for (m2 = 0; m2 < pa->expr[k2].n; ++m2)
                                pa->expr[k2].t[m2].c = -pa->expr[k2].t[m2].c;
                        n = tdb_resolve_param(tb, pa->expr, pa->n_seg, out, TDB_MAX_SEG);
                    }
                }
                ex->i = ci; ex->j = cj;
                ex->order = pa->order;
                ex->coeff = calloc(6, sizeof(double));
                ex->other = calloc((size_t)tp->n_subl, sizeof(int));
                if (!ex->coeff || !ex->other) tdb_fail(tb, "out of memory");
                tdb_fill_excess(tb, ex->coeff, out, n);
                ex->t_lo = n ? out[0].lo : NAN;
                ex->t_hi = n ? out[n - 1].hi : NAN;
                for (s = 0; s < tp->n_subl; ++s)
                    ex->other[s] = (s == mixing_subl) ? -1 : pa->con[s][0];
                if (pa->kind == 1) cf->n_tcx++; else cf->n_bmx++;
            }
        }
        free(out);
        if (cf->n_em == 0)
            tdb_fail(tb, "solution phase with no G parameters");
        }
    }
    return db;
}

/* ---- the parse driver ---- */

/* The comment block a TDB file opens with (its provenance and license notes), one
 * line per comment line, for the header of a converted file. */
static void tdb_leading_comments(const char *p, char *out, size_t cap)
{
    size_t n = 0;
    out[0] = '\0';
    for (;;) {
        const char *e;
        while (*p == ' ' || *p == '\t' || *p == '\r') p++;
        if (*p == '\n') { p++; continue; }
        if (*p != '$') break;
        while (*p == '$' || *p == ' ') p++;
        e = p;
        while (*e && *e != '\n') e++;
        {
            size_t len = (size_t)(e - p);
            while (len && (p[len - 1] == '\r' || p[len - 1] == ' ')) len--;
            if (len && n + len + 2 < cap) {
                if (n) out[n++] = '\n';
                memcpy(out + n, p, len);
                n += len;
                out[n] = '\0';
            }
        }
        p = e;
    }
}

static Db *read_tdb(char *text_owned)
{
    g_tdb_R_stated = 0;
    g_tdb_unified = 0;
    Lexer lx;
    Tdb tb;
    Db *db = NULL;
    memset(&lx, 0, sizeof lx);
    lx.buf = text_owned;
    lx.line = 1;
    memset(&tb, 0, sizeof tb);
    tb.lx = &lx;
    tb.cur = text_owned;
    tb.line = 1;
    tb.t_lo = 298.15;
    tb.t_hi = 6000.0;

    if (setjmp(lx.jb) == 0) {
        char *st;
        tb.func = calloc(TDB_MAX_FUNCS, sizeof(TdbFunc));
        tb.el_name = calloc(64, NAME_MAX);
        tb.el_mass = calloc(64, sizeof(double));
        tb.el_ref = calloc(64, NAME_MAX);
        tb.el_h = calloc(64, sizeof(double));
        tb.el_s = calloc(64, sizeof(double));
        tb.sp = calloc(4096, sizeof(TdbSpecies));
        tb.ph = calloc(512, sizeof(TdbPhase));
        tb.cap_par = 32768;
        tb.par = calloc((size_t)tb.cap_par, sizeof(TdbParam));
        tb.cap_mq = 8192;
        tb.mq = calloc((size_t)tb.cap_mq, sizeof(TdbMq));
        tb.poly = calloc(TDB_POLY_POOL, sizeof(TdbPoly));
        if (!tb.func || !tb.el_name || !tb.el_mass || !tb.el_ref || !tb.el_h || !tb.el_s ||
            !tb.sp || !tb.ph || !tb.par || !tb.mq || !tb.poly)
            tdb_fail(&tb, "out of memory");

        /* built-in: the gas constant, referenced as R# in some files. It carries the SGTE
         * value (in a forced mode the forced one); a file's own FUNCTION R replaces it
         * unless a mode forces R. */
        {
            int fi = tb.n_func++;
            snprintf(tb.func[fi].name, NAME_MAX, "R");
            tdb_func_set_const(&tb, fi, isnan(g_parse_R_force)
                                    ? mqmqa_gas_constant_choice(MQMQA_R_SGTE) : g_parse_R_force);
        }
        /* pass 0: register every FUNCTION from a scratch copy, so forward
         * references (including constant folding) resolve during pass 1 */
        {
            size_t len = strlen(text_owned);
            char *copy = malloc(len + 1);
            if (!copy) tdb_fail(&tb, "out of memory");
            memcpy(copy, text_owned, len + 1);
            {
                Tdb pre = tb;
                pre.cur = copy; pre.line = 1;
                while ((st = tdb_next_statement(&pre)) != NULL) {
                    char *s = st;
                    char kw[NAME_MAX], name[NAME_MAX];
                    if (!tdb_word(NULL, &s, kw, sizeof kw)) continue;
                    if (tdb_kw(kw, "TEMP_LIM", 8) || tdb_kw(kw, "TEMPERATURE_LIMITS", 18)) {
                        char w[NAME_MAX];
                        if (tdb_word(&pre, &s, w, sizeof w)) pre.t_lo = atof(w);
                        if (tdb_word(&pre, &s, w, sizeof w)) pre.t_hi = atof(w);
                        continue;
                    }
                    if (!tdb_kw(kw, "FUNCTION", 3)) continue;
                    if (!tdb_word(&pre, &s, name, sizeof name)) continue;
                    {
                        int fi = tdb_func_index(&pre, name);
                        if (fi < 0) {
                            if (pre.n_func >= TDB_MAX_FUNCS) tdb_fail(&pre, "too many functions");
                            fi = pre.n_func++;
                            snprintf(pre.func[fi].name, NAME_MAX, "%s", name);
                            pre.func[fi].seg = NULL;
                        }
                        tdb_read_function(&pre, &s, fi);
                        if (!strcmp(name, "R") && !isnan(g_parse_R_force))
                            tdb_func_set_const(&pre, fi, g_parse_R_force);
                    }
                }
                tb.n_func = pre.n_func;   /* the table itself is shared storage */
                tb.t_lo = pre.t_lo;
                tb.t_hi = pre.t_hi;
            }
            free(copy);
        }

        while ((st = tdb_next_statement(&tb)) != NULL) {
            char *s = st;
            char kw[NAME_MAX];
            if (!tdb_word(NULL, &s, kw, sizeof kw)) continue;

            if (tdb_kw(kw, "ELEMENT", 4)) {
                char name[NAME_MAX], ref[NAME_MAX], w[NAME_MAX];
                double mass = 0.0, h298 = 0.0, s298 = 0.0;
                TdbSpecies *sp;
                if (!tdb_word(&tb, &s, name, sizeof name)) tdb_fail(&tb, "ELEMENT without a name");
                ref[0] = '\0';
                tdb_word(&tb, &s, ref, sizeof ref);
                if (tdb_word(&tb, &s, w, sizeof w)) mass = atof(w);
                if (tdb_word(&tb, &s, w, sizeof w)) h298 = atof(w);
                if (tdb_word(&tb, &s, w, sizeof w)) s298 = atof(w);
                if (strcmp(name, "/-") == 0 || strcmp(name, "VA") == 0) continue;
                if (tb.n_el >= 64) tdb_fail(&tb, "too many elements");
                snprintf(tb.el_name[tb.n_el], NAME_MAX, "%s", name);
                tb.el_mass[tb.n_el] = mass;
                snprintf(tb.el_ref[tb.n_el], NAME_MAX, "%s", ref);
                tb.el_h[tb.n_el] = h298;
                tb.el_s[tb.n_el] = s298;
                sp = &tb.sp[tb.n_sp++];
                snprintf(sp->name, NAME_MAX, "%s", name);
                sp->n_el = 1; sp->el[0] = tb.n_el; sp->n[0] = 1.0; sp->atoms = 1.0;
                tb.n_el++;
            } else if (tdb_kw(kw, "SPECIES", 4)) {
                char name[NAME_MAX], comp[NAME_MAX];
                TdbSpecies *sp;
                if (!tdb_word(&tb, &s, name, sizeof name) || !tdb_word(&tb, &s, comp, sizeof comp))
                    tdb_fail(&tb, "malformed SPECIES");
                if (strcmp(name, "VA") == 0) continue;
                if (tb.n_sp >= 4096) tdb_fail(&tb, "too many species");
                sp = &tb.sp[tb.n_sp++];
                snprintf(sp->name, NAME_MAX, "%s", name);
                tdb_parse_composition(&tb, comp, sp);
            } else if (tdb_kw(kw, "FUNCTION", 3)) {
                char name[NAME_MAX];
                int fi;
                if (!tdb_word(&tb, &s, name, sizeof name)) tdb_fail(&tb, "FUNCTION without a name");
                fi = tdb_func_index(&tb, name);
                if (fi < 0) {
                    if (tb.n_func >= TDB_MAX_FUNCS) tdb_fail(&tb, "too many functions");
                    fi = tb.n_func++;
                    snprintf(tb.func[fi].name, NAME_MAX, "%s", name);
                    tb.func[fi].seg = NULL;
                }
                tdb_read_function(&tb, &s, fi);
                if (!strcmp(name, "R")) {
                    g_tdb_R_stated = tdb_segs_const(&tb.func[fi], &g_tdb_R_value) ? 1 : 2;
                    if (!isnan(g_parse_R_force)) tdb_func_set_const(&tb, fi, g_parse_R_force);
                }
            } else if (tdb_kw(kw, "TYPE_DEFINITION", 8)) {
                char ch[NAME_MAX];
                if (!tdb_word(NULL, &s, ch, sizeof ch)) continue;
                if (strstr(s, "MAGNETIC")) {
                    if (tb.n_mag_td < 15) {
                        double afm = -1.0, pv = 0.4;
                        sscanf(strstr(s, "MAGNETIC") + 8, "%lf %lf", &afm, &pv);
                        tb.magnetic_typedefs[tb.n_mag_td] = ch[0];
                        tb.mag_td_afm[tb.n_mag_td] = afm;
                        tb.mag_td_p[tb.n_mag_td] = pv;
                        tb.n_mag_td++;
                    }
                } else if (strstr(s, "DISORD") || strstr(s, "DIS_PART") || strstr(s, "NEVER_DIS")) {
                    if (tb.n_ord_td < 15) tb.order_typedefs[tb.n_ord_td++] = ch[0];
                }
            } else if (tdb_kw(kw, "PHASE", 4)) {
                char name[NAME_MAX], code[NAME_MAX], w[NAME_MAX];
                char *colon;
                TdbPhase *ph;
                int m;
                if (!tdb_word(&tb, &s, name, sizeof name)) tdb_fail(&tb, "PHASE without a name");
                colon = strchr(name, ':');
                if (colon) *colon = '\0';
                {
                    int q_suffix = 0;
                    if (*s == ':') {      /* attached :L / :Y / :Q model-type suffix */
                        char sfx[NAME_MAX];
                        tdb_word(NULL, &s, sfx, sizeof sfx);  /* the colon */
                        if (tdb_word(NULL, &s, sfx, sizeof sfx)) {
                            if (sfx[0] == 'Y')
                                tdb_fail(&tb, "ionic two-sublattice liquid (:Y) is outside the v1 subset");
                            if (sfx[0] == 'Q') q_suffix = 1;
                        }
                    }
                    tb.ph[tb.n_ph].is_q = q_suffix;   /* the slot about to be filled */
                }
                if (tb.n_ph >= 512) tdb_fail(&tb, "too many phases");
                ph = &tb.ph[tb.n_ph++];
                snprintf(ph->name, NAME_MAX, "%s", name);
                if (!tdb_word(&tb, &s, code, sizeof code)) tdb_fail(&tb, "PHASE without a model code");
                snprintf(ph->code, NAME_MAX, "%s", code);
                if (!tdb_word(&tb, &s, w, sizeof w)) tdb_fail(&tb, "PHASE without sublattice count");
                ph->n_subl = atoi(w);
                if (ph->n_subl < 1 || ph->n_subl > TDB_MAX_SUBL)
                    tdb_fail(&tb, "unsupported sublattice count");
                for (m = 0; m < ph->n_subl; ++m) {
                    if (!tdb_word(&tb, &s, w, sizeof w)) tdb_fail(&tb, "missing site ratio");
                    ph->ratio[m] = atof(w);
                }
            } else if (tdb_kw(kw, "CONSTITUENT", 4)) {
                char name[NAME_MAX], w[NAME_MAX];
                char *colon;
                TdbPhase *ph = NULL;
                int i2, subl = -1;
                if (!tdb_word(&tb, &s, name, sizeof name)) tdb_fail(&tb, "CONSTITUENT without a phase");
                colon = strchr(name, ':');
                if (colon) *colon = '\0';
                if (*s == ':') {          /* attached :L suffix: colon + short suffix, only
                                           * when the real list starts at a later colon */
                    char *save = s;
                    char sfx[NAME_MAX];
                    tdb_word(NULL, &s, sfx, sizeof sfx);      /* the colon */
                    if (!(tdb_word(NULL, &s, sfx, sizeof sfx) && sfx[0] != ':' &&
                          strlen(sfx) <= 2 && tdb_peekc(s) == ':'))
                        s = save;
                }
                for (i2 = 0; i2 < tb.n_ph; ++i2)
                    if (strcmp(tb.ph[i2].name, name) == 0) { ph = &tb.ph[i2]; break; }
                if (!ph) tdb_fail(&tb, "CONSTITUENT for an undeclared phase");
                while (tdb_word(&tb, &s, w, sizeof w)) {
                    size_t len;
                    if (w[0] == ':') { subl++; if (subl >= ph->n_subl) break; continue; }
                    if (w[0] == ',') continue;
                    if (subl < 0) continue;
                    len = strlen(w);
                    if (len && w[len - 1] == '%') w[len - 1] = '\0';
                    if (!w[0]) continue;
                    if (ph->ncon[subl] >= TDB_MAX_CON) tdb_fail(&tb, "too many constituents");
                    snprintf(ph->con[subl][ph->ncon[subl]++], NAME_MAX, "%s", w);
                }
            } else if (tdb_kw(kw, "PARAMETER", 3)) {
                char type[NAME_MAX]; size_t tn = 0;
                char desc[TDB_DESC]; size_t dn = 0;
                const char *dstart;
                int depth;
                char *comma, *phname, *pcolon, *arr, *semi, *tokp;
                int order = 0, subl;
                int pending_kind = 0;
                TdbPhase *ph = NULL;
                TdbParam *pa;
                int wild[TDB_MAX_SUBL], absent, s2;
                int i2;
                while (*s == ' ' || *s == '\t' || *s == '\n' || *s == '\r') s++;
                while (*s && *s != '(' && tn + 1 < sizeof type) type[tn++] = *s++;
                if (*s && *s != '(') tdb_fail_long(&tb, "PARAMETER type", s - tn, tn + strcspn(s, "("),
                                                   sizeof type - 1);
                type[tn] = '\0';
                while (tn && type[tn - 1] == ' ') type[--tn] = '\0';
                if (*s != '(') tdb_fail(&tb, "malformed PARAMETER descriptor");
                s++;
                dstart = s;
                depth = 1;
                while (*s && depth > 0) {
                    if (*s == '(') depth++;
                    else if (*s == ')') { depth--; if (!depth) { s++; break; } }
                    if (depth > 0) {
                        if (dn + 1 >= sizeof desc)
                            tdb_fail_long(&tb, "PARAMETER descriptor", dstart, strlen(dstart),
                                          sizeof desc - 1);
                        desc[dn++] = *s;
                    }
                    s++;
                }
                desc[dn] = '\0';
                if (strncmp(type, "MQ", 2) == 0) {
                    /* uTDB extension statements (docs/UNIFIED_TDB_SPEC.md) */
                    TdbMq *mq;
                    char *arr2, *seg2, *mem2;
                    int ni = 0;
                    if (tb.n_mq >= tb.cap_mq) tdb_fail(&tb, "too many MQ parameters");
                    mq = &tb.mq[tb.n_mq];
                    memset(mq, 0, sizeof *mq);
                    mq->exp_r = -1;
                    mq->c_lo = mq->c_hi = NAN;
                    if      (strcmp(type, "MQG") == 0)    mq->kind = 0;
                    else if (strcmp(type, "MQZETA") == 0) mq->kind = 1;
                    else if (strcmp(type, "MQSTOI") == 0) mq->kind = 2;
                    else if (strcmp(type, "MQZ") == 0)    mq->kind = 3;
                    else if (strcmp(type, "MQGRP") == 0)  mq->kind = 5;
                    else if (type[2] == 'X') {
                        mq->kind = 4;
                        mq->code = (type[3] == 'T') ? type[4] : type[3];
                        if (type[3] == 'T') mq->exp_r = 0;   /* ternary form, r read below */
                    } else {
                        note_lossy(lx.lossy, sizeof lx.lossy,
                                   "PARAMETER type %s, which Hephaestus does not read", type);
                        continue;
                    }
                    /* descriptor: PHASE , names (comma/colon separated) ; exponents [: addcat] */
                    {
                        char *dcomma = strchr(desc, ',');
                        if (!dcomma) tdb_fail(&tb, "MQ parameter without a constituent array");
                        *dcomma = '\0';
                        { char *pc = strchr(desc, ':'); if (pc) *pc = '\0'; }
                        tdb_name(&tb, mq->phase, desc);
                        arr2 = dcomma + 1;
                    }
                    seg2 = strchr(arr2, ';');
                    if (seg2) { *seg2 = '\0'; seg2++; }
                    /* addcat rides after a colon in the exponent tail (MQXT) */
                    mem2 = arr2;
                    while (mem2 && *mem2 && ni < 5) {
                        char *nx = mem2 + strcspn(mem2, ",:");
                        char sep = *nx;
                        *nx = '\0';
                        while (*mem2 == ' ') mem2++;
                        { char *e2 = mem2 + strlen(mem2);
                          while (e2 > mem2 && e2[-1] == ' ') *--e2 = '\0'; }
                        if (*mem2) tdb_name(&tb, mq->names[ni++], mem2);
                        mem2 = sep ? nx + 1 : NULL;
                    }
                    mq->n_names = ni;
                    if (seg2 && mq->kind == 4) {
                        char *colon2 = strchr(seg2, ':');
                        if (colon2) {
                            *colon2 = '\0';
                            if (ni < 5) tdb_name(&tb, mq->names[mq->n_names++], colon2 + 1);
                        }
                        {
                            char *q2 = strchr(seg2, ',');
                            mq->exp_p = atoi(seg2);
                            if (q2) {
                                char *r2 = strchr(q2 + 1, ',');
                                mq->exp_q = atoi(q2 + 1);
                                if (r2) mq->exp_r = atoi(r2 + 1);
                            }
                        }
                    }
                    if (mq->kind == 0 || mq->kind == 4) {
                        mq->expr = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
                        if (!mq->expr) tdb_fail(&tb, "out of memory");
                        mq->n_seg = tdb_parse_piecewise(&tb, &s, mq->expr, TDB_MAX_SEG);
                    } else {
                        /* constant payload row: lowT v1 v2 ... ; T N */
                        char w2[NAME_MAX];
                        int after_semi = 0;
                        if (!tdb_word(&tb, &s, w2, sizeof w2)) tdb_fail(&tb, "MQ constants missing");
                        mq->c_lo = strtod(w2, NULL);
                        while (tdb_word(&tb, &s, w2, sizeof w2)) {
                            char *e3 = NULL;
                            double v3;
                            if (w2[0] == ';') { after_semi = 1; continue; }
                            v3 = strtod(w2, &e3);
                            if (e3 == w2) break;        /* hit the trailing N / ref */
                            if (after_semi) { mq->c_hi = v3; continue; }   /* upper limit */
                            if (mq->n_vals < 8) mq->vals[mq->n_vals++] = v3;
                        }
                    }
                    tb.n_mq++;
                    continue;
                }
                if (strcmp(type, "G") == 0 || strcmp(type, "L") == 0) pending_kind = 0;
                else if (strcmp(type, "TC") == 0) pending_kind = 1;
                else if (strcmp(type, "BMAGN") == 0 || strcmp(type, "BMAG") == 0 ||
                         strcmp(type, "BM") == 0) pending_kind = 2;
                else if (tdb_type_without_energy(type)) {   /* molar volume, mobility, ... */
                    note_lossy(lx.lossy, sizeof lx.lossy,
                               "PARAMETER type %s, which Hephaestus does not read", type);
                    continue;
                } else {
                    /* THETA, GD, NT and the like change the Gibbs energy, so skipping one would
                     * compute a different model; the file is refused instead. */
                    tdb_fail(&tb, "a PARAMETER type that changes the Gibbs energy is outside the v1 subset");
                }
                comma = strchr(desc, ',');
                if (!comma) tdb_fail(&tb, "PARAMETER without a constituent array");
                *comma = '\0';
                phname = desc;
                pcolon = strchr(phname, ':');
                if (pcolon) *pcolon = '\0';
                arr = comma + 1;
                semi = strrchr(arr, ';');
                if (semi) { order = atoi(semi + 1); *semi = '\0'; }
                for (i2 = 0; i2 < tb.n_ph; ++i2)
                    if (strcmp(tb.ph[i2].name, phname) == 0) { ph = &tb.ph[i2]; break; }
                if (!ph) continue;
                if (tb.n_par >= tb.cap_par) tdb_fail(&tb, "too many parameters");
                pa = &tb.par[tb.n_par];
                memset(pa, 0, sizeof *pa);
                tdb_name(&tb, pa->phase, phname);
                pa->order = order;
                pa->kind = pending_kind;
                pa->expr = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
                if (!pa->expr) tdb_fail(&tb, "out of memory");
                subl = 0;
                tokp = arr;
                memset(wild, 0, sizeof wild);
                absent = 0;
                while (subl < ph->n_subl && tokp && !absent) {
                    char *next = strchr(tokp, ':');
                    char *mem;
                    int m = 0;
                    if (next) *next = '\0';
                    mem = tokp;
                    while (mem && *mem) {
                        char *mc = strchr(mem, ',');
                        char *e;
                        int li = -1, i3;
                        if (mc) *mc = '\0';
                        while (*mem == ' ') mem++;
                        e = mem + strlen(mem);
                        while (e > mem && e[-1] == ' ') *--e = '\0';
                        if (strcmp(mem, "*") == 0 && m == 0 && !mc) {
                            wild[subl] = 1;
                            li = 0;
                        } else {
                            for (i3 = 0; i3 < ph->ncon[subl]; ++i3)
                                if (strcmp(ph->con[subl][i3], mem) == 0) { li = i3; break; }
                        }
                        /* A constituent the phase does not have contributes nothing; Thermo-Calc
                         * and pycalphad skip such a parameter, and so does this reader. */
                        if (li < 0) { absent = 1; break; }
                        if (m >= 2) tdb_fail(&tb, "three-constituent interaction is outside the v1 subset");
                        pa->con[subl][m++] = li;
                        mem = mc ? mc + 1 : NULL;
                    }
                    if (absent) break;
                    if (m == 0) tdb_fail(&tb, "empty sublattice in parameter array");
                    pa->ncon[subl] = m;
                    subl++;
                    tokp = next ? next + 1 : NULL;
                }
                if (absent) { free(pa->expr); pa->expr = NULL; continue; }
                if (subl != ph->n_subl || (tokp && *tokp))
                    tdb_fail(&tb, "parameter array does not match sublattice count");
                /* The same parameter written out twice is read three ways (pycalphad adds them,
                 * Thermo-Calc keeps the later one, a first-match reader the earlier), so the
                 * file is refused rather than one reading picked silently. A "*" parameter adds
                 * to the specific ones it covers, so it is not a repeat of them. */
                for (s2 = 0; s2 < ph->n_subl; ++s2)
                    if (wild[s2]) pa->wildcard = 1;
                if (!pa->wildcard) {
                    int q2;
                    for (q2 = 0; q2 < tb.n_par; ++q2)
                        if (!tb.par[q2].wildcard && tdb_same_param(&tb.par[q2], pa, ph->n_subl))
                            tdb_fail(&tb, "a parameter is defined twice");
                }
                pa->n_seg = tdb_parse_piecewise(&tb, &s, pa->expr, TDB_MAX_SEG);
                tb.n_par++;
                /* "*" on a sublattice: the parameter holds whatever occupies it, which is the
                 * same parameter written once for each constituent there (the site fractions
                 * sum to one). */
                {
                    int first = tb.n_par - 1;
                    for (subl = 0; subl < ph->n_subl; ++subl) {
                        int last = tb.n_par, k, c;
                        if (!wild[subl]) continue;
                        for (k = first; k < last; ++k)
                            for (c = 1; c < ph->ncon[subl]; ++c) {
                                TdbParam *cp;
                                if (tb.n_par >= tb.cap_par) tdb_fail(&tb, "too many parameters");
                                cp = &tb.par[tb.n_par];
                                *cp = tb.par[k];
                                cp->expr = calloc(TDB_MAX_SEG, sizeof(TdbSeg));
                                if (!cp->expr) tdb_fail(&tb, "out of memory");
                                memcpy(cp->expr, tb.par[k].expr, TDB_MAX_SEG * sizeof(TdbSeg));
                                cp->con[subl][0] = c;
                                tb.n_par++;
                            }
                    }
                }
            } else {
                continue;   /* DATABASE_INFO, LIST_OF_REFERENCES, DEFAULT_COMMAND, ... */
            }
        }
        /* A TYPE_DEFINITION may follow the phases that use it (the SGTE binary collection
         * amends phases after declaring them), so the codes are resolved once all are read. */
        {
            int pi, m;
            const char *c;
            for (pi = 0; pi < tb.n_ph; ++pi) {
                TdbPhase *ph = &tb.ph[pi];
                for (c = ph->code; *c; ++c) {
                    for (m = 0; m < tb.n_mag_td; ++m)
                        if (*c == tb.magnetic_typedefs[m]) {
                            ph->flags_magnetic = 1;
                            ph->mag_afm = tb.mag_td_afm[m];
                            ph->mag_p = tb.mag_td_p[m];
                        }
                    for (m = 0; m < tb.n_ord_td; ++m)
                        if (*c == tb.order_typedefs[m]) ph->flags_order = 1;
                }
            }
        }
        db = tdb_build_db(&tb);
        snprintf(db->lossy, sizeof db->lossy, "%s", lx.lossy);
        g_tdb_unified = tb.n_mq > 0;
        g_error[0] = '\0';
    } else {
        snprintf(g_error, sizeof g_error, "%s", lx.err);
        db = NULL;
    }
    {
        int i;
        for (i = 0; i < tb.n_func; ++i) { free(tb.func[i].seg); free(tb.func[i].why); }
        for (i = 0; i < tb.n_par; ++i) free(tb.par[i].expr);
        for (i = 0; i < tb.n_mq; ++i) free(tb.mq[i].expr);
    }
    free(tb.func); free(tb.el_name); free(tb.el_mass);
    free(tb.el_ref); free(tb.el_h); free(tb.el_s);
    free(tb.sp); free(tb.ph); free(tb.par); free(tb.mq); free(tb.poly);
    free(text_owned);
    return db;
}
