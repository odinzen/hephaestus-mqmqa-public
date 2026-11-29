"""Pythonic view over the C ChemSage `.dat` reader.

The C side owns an opaque database handle; this wraps it with dict/list-returning
accessors and frees it on garbage collection. Names come back uppercased, as the
reader uppercases the file to match pycalphad.
"""

import numbers
import os

from ._abi import _ffi, _lib, _GasConstantInfo


def _s(ptr):
    return _ffi.string(ptr).decode() if ptr != _ffi.NULL else None


class ConversionError(ValueError):
    """The database holds a model the target format cannot represent."""


class UnsupportedModelError(ValueError):
    """A phase holds a model term the engine does not evaluate, so no energy is given."""


def _take_text(ptr, error):
    """Copy a writer's malloc'd text into Python and release it, or raise its error."""
    if ptr == _ffi.NULL:
        raise ConversionError(_s(error()))
    try:
        return _ffi.string(ptr).decode()
    finally:
        _lib.mqmqa_text_free(ptr)


def _save(text, path):
    if path is not None:
        with open(path, "w", encoding="ascii", newline="\n") as f:
            f.write(text)
    return text


class Database(_GasConstantInfo):
    _R_fns = (_lib.mqmqa_db_R_own, _lib.mqmqa_db_R, _lib.mqmqa_db_R_source,
              _lib.mqmqa_db_R_own_source, _lib.mqmqa_db_R_note, _lib.mqmqa_db_declare_R,
              _lib.mqmqa_db_error)

    def __init__(self, handle, source=None):
        if handle == _ffi.NULL:
            raise OSError(f"failed to read ChemSage database: {_s(_lib.mqmqa_db_error())}")
        self._db = handle
        self.source = source

    @classmethod
    def read(cls, path):
        return cls(_lib.mqmqa_db_read_file(str(path).encode()), os.path.basename(str(path)))

    @classmethod
    def read_string(cls, text):
        return cls(_lib.mqmqa_db_read_string(text.encode()))

    def __del__(self):
        db = getattr(self, "_db", None)
        if db is not None and db != _ffi.NULL:
            _lib.mqmqa_db_free(db)
            self._db = _ffi.NULL

    # --- header ---
    @property
    def elements(self):
        return [
            (_s(_lib.mqmqa_db_element(self._db, i)), _lib.mqmqa_db_element_mass(self._db, i))
            for i in range(_lib.mqmqa_db_num_elements(self._db))
        ]

    # --- solution phases ---
    @property
    def phase_names(self):
        return [_s(_lib.mqmqa_db_phase_name(self._db, p))
                for p in range(_lib.mqmqa_db_num_phases(self._db))]

    @property
    def R(self):
        """The gas constant this database's calculations use, J/(mol K)."""
        return _lib.mqmqa_db_R(self._db)

    def beyond_data(self, elements=None, clear=False):
        """Species whose energy was taken above the end of their data since the last clear,
        the last range carried on: a list of (name, K where the data end, highest K used).
        With `elements`, only species made of those elements (a TDB species, whose source
        gives no stoichiometry, is always kept)."""
        keep = None if elements is None else {e.upper() for e in elements}
        els = [e.upper() for e, _ in self.elements]
        out, buf = [], _ffi.new("double[]", max(len(els), 1))
        for i in range(_lib.mqmqa_db_beyond_count(self._db)):
            if keep is not None and _lib.mqmqa_db_beyond_elements(self._db, i, buf) == 0:
                if any(buf[k] != 0.0 and els[k] not in keep for k in range(len(els))):
                    continue
            item = (_s(_lib.mqmqa_db_beyond_name(self._db, i)),
                    _lib.mqmqa_db_beyond_top(self._db, i), _lib.mqmqa_db_beyond_T(self._db, i))
            if item not in out:
                out.append(item)
        if clear:
            _lib.mqmqa_db_beyond_clear(self._db)
        return out

    def phase_index(self, name):
        return _lib.mqmqa_db_phase_index(self._db, name.encode())

    def _phase(self, p, cef=False):
        """p checked as a phase index of this database (a CEF one when cef is set): the C
        accessors index without checking, so a -1 from phase_index would read outside
        the phase table."""
        n = _lib.mqmqa_db_num_phases(self._db)
        if not isinstance(p, numbers.Integral) or not 0 <= p < n:
            raise IndexError(f"{self.source or 'database'} has no phase {p!r} ({n} phases; "
                             "phase_index gives -1 for a name not in the file)")
        if cef and _lib.mqmqa_db_phase_kind(self._db, p) != 1:
            raise ValueError(f"phase {p} of {self.source or 'database'} is not a CEF phase")
        return int(p)

    def is_subq(self, p):
        p = self._phase(p)
        return _lib.mqmqa_db_phase_is_subq(self._db, p)

    def cations(self, p):
        p = self._phase(p)
        n = _lib.mqmqa_ph_num_cations(self._db, p)
        return [dict(name=_s(_lib.mqmqa_ph_cation(self._db, p, i)),
                     charge=_lib.mqmqa_ph_cation_charge(self._db, p, i),
                     group=_lib.mqmqa_ph_cation_group(self._db, p, i)) for i in range(n)]

    def anions(self, p):
        p = self._phase(p)
        n = _lib.mqmqa_ph_num_anions(self._db, p)
        return [dict(name=_s(_lib.mqmqa_ph_anion(self._db, p, k)),
                     charge=_lib.mqmqa_ph_anion_charge(self._db, p, k),
                     group=_lib.mqmqa_ph_anion_group(self._db, p, k)) for k in range(n)]

    def pairs(self, p, T):
        """Pair (MQMG) data: 0-based cation/anion indices, cation stoichiometry,
        zeta, and Gibbs energy evaluated at T. Lists are aligned by pair."""
        p = self._phase(p)
        n = _lib.mqmqa_ph_num_pairs(self._db, p)
        cat = _ffi.new("int[]", n)
        an = _ffi.new("int[]", n)
        stoich = _ffi.new("double[]", n)
        zeta = _ffi.new("double[]", n)
        G = _ffi.new("double[]", n)
        _lib.mqmqa_ph_pair_indices(self._db, p, cat, an)
        _lib.mqmqa_ph_pair_stoich(self._db, p, stoich)
        _lib.mqmqa_ph_pair_zeta(self._db, p, zeta)
        _lib.mqmqa_ph_pair_gibbs(self._db, p, T, G)
        return dict(cat=list(cat), an=list(an), stoich=list(stoich),
                    zeta=list(zeta), G=list(G))

    def mqmz(self, p):
        """Coordination entries, canonicalized (A<=B, X<=Y). Z is flat [n*4],
        ready for mqmqa.coordination."""
        p = self._phase(p)
        n = _lib.mqmqa_ph_num_mqmz(self._db, p)
        A = _ffi.new("int[]", n)
        B = _ffi.new("int[]", n)
        X = _ffi.new("int[]", n)
        Y = _ffi.new("int[]", n)
        Z = _ffi.new("double[]", n * 4)
        _lib.mqmqa_ph_mqmz(self._db, p, A, B, X, Y, Z)
        return dict(A=list(A), B=list(B), X=list(X), Y=list(Y), Z=list(Z))

    def mqmx(self, p, T):
        """Excess (MQMX) parameters with L evaluated at T. mix: 0 cation, 1
        anion, -1 other. code: 0 Q, 1 G, 2 B, 3 R."""
        p = self._phase(p)
        n = _lib.mqmqa_ph_num_mqmx(self._db, p)
        arrs = {k: _ffi.new("int[]", n) for k in ("mix", "code", "A", "B", "X", "Y", "p", "q")}
        L = _ffi.new("double[]", n)
        r = _ffi.new("double[]", n)
        addcat = _ffi.new("int[]", n)
        _lib.mqmqa_ph_mqmx(self._db, p, arrs["mix"], arrs["code"], arrs["A"], arrs["B"],
                           arrs["X"], arrs["Y"], arrs["p"], arrs["q"])
        _lib.mqmqa_ph_mqmx_L(self._db, p, T, L)
        _lib.mqmqa_ph_mqmx_ternary(self._db, p, r, addcat)
        return ({k: list(v) for k, v in arrs.items()}
                | {"L": list(L), "r": list(r), "addcat": list(addcat)})

    def excess_unsupported(self, p):
        """Why the engine refuses MQMQA phase p's excess (the phase and the first term it
        cannot evaluate), or None when every term is evaluated."""
        p = self._phase(p)
        return _s(_lib.mqmqa_ph_excess_unsupported(self._db, p))

    # --- excess coefficients as fit parameters ---
    def params(self):
        """Every excess coefficient, as dicts with index, phase name, kind ("mqmx" or
        "cef"), term index, coefficient slot and its temperature-function code, and value."""
        out = []
        ph, kind, term, slot, tfun = (_ffi.new("int *") for _ in range(5))
        for i in range(_lib.mqmqa_db_num_params(self._db)):
            _lib.mqmqa_db_param_info(self._db, i, ph, kind, term, slot, tfun)
            out.append({"index": i, "phase": self.phase_names[ph[0]],
                        "kind": ("mqmx", "cef")[kind[0]], "term": term[0],
                        "slot": slot[0], "tfun": tfun[0],
                        "value": _lib.mqmqa_db_param_get(self._db, i)})
        return out

    def set_param(self, i, value):
        """Set excess coefficient i in memory; later evaluations and writers use it."""
        if _lib.mqmqa_db_param_set(self._db, int(i), float(value)) != 0:
            raise IndexError(f"no excess parameter {i}, or a non-finite value")

    # --- CEF (SUBL) solution phases ---
    def phase_kind(self, p):
        """0 for MQMQA (SUBQ/SUBG), 1 for CEF (SUBL)."""
        p = self._phase(p)
        return _lib.mqmqa_db_phase_kind(self._db, p)

    def cef_sublattices(self, p):
        """The CEF sublattice model: a list of dicts, one per sublattice, each with
        the site multiplicity and its constituent names (in the reader's order, which
        is the order site fractions are supplied to cef_gibbs)."""
        p = self._phase(p, cef=True)
        n_subl = _lib.mqmqa_ph_cef_num_subl(self._db, p)
        ncon = _ffi.new("int[]", n_subl)
        site = _ffi.new("double[]", n_subl)
        _lib.mqmqa_ph_cef_subl_ncon(self._db, p, ncon)
        _lib.mqmqa_ph_cef_site_ratio(self._db, p, site)
        return [dict(site_ratio=site[s],
                     constituents=[_s(_lib.mqmqa_ph_cef_constituent(self._db, p, s, i))
                                   for i in range(ncon[s])])
                for s in range(n_subl)]

    def cef_gibbs(self, p, Y, T, per_mole_atoms=True):
        """Molar Gibbs energy of a CEF phase at site fractions Y (flattened by
        sublattice, in the order cef_sublattices reports) and temperature T."""
        p = self._phase(p, cef=True)
        flat = [float(v) for v in Y]
        n = _lib.mqmqa_ph_cef_num_constituents(self._db, p)
        if len(flat) != n:
            raise ValueError(f"phase {p} takes {n} site fractions, got {len(flat)}")
        Yc = _ffi.new("double[]", flat)
        return _lib.mqmqa_ph_cef_gibbs(self._db, p, Yc, float(T), 1 if per_mole_atoms else 0)

    def ionic_constituents(self, p):
        """(cations, second-sublattice constituents) of a SUBI ionic liquid, in file order."""
        p = self._phase(p)
        nc, na = _ffi.new("int *"), _ffi.new("int *")
        if _lib.mqmqa_ph_ionic_size(self._db, p, nc, na):
            raise ValueError(f"phase {p} of {self.source or 'database'} is not a SUBI phase")
        names = [_s(_lib.mqmqa_ph_ionic_constituent(self._db, p, i)) for i in range(nc[0] + na[0])]
        return names[:nc[0]], names[nc[0]:]

    def ionic_gibbs(self, p, y, T):
        """(G, element amounts) of one formula unit of a SUBI ionic liquid (P cation and Q
        anion sites) at site fractions y, cations then the second sublattice. G per mole of
        atoms is G / sum of the amounts."""
        cats, rest = self.ionic_constituents(p)
        flat = [float(v) for v in y]
        if len(flat) != len(cats) + len(rest):
            raise ValueError(f"phase {p} takes {len(cats) + len(rest)} site fractions, got {len(flat)}")
        n_el = _ffi.new("double[]", len(self.elements))
        g = _lib.mqmqa_ph_ionic_gibbs(self._db, int(p), _ffi.new("double[]", flat), float(T), n_el)
        return g, {e: n_el[k] for k, (e, _) in enumerate(self.elements)}

    def cef_line_gibbs(self, p, y, T, per_mole_atoms=True):
        """(G, site fractions) of a CEF phase along its composition line: y is the
        site-weighted fraction of the second constituent of its first mixing sublattice.
        Two sublattices mixing the same pair (M1/M2 ordering) are taken at internal
        equilibrium. Raises for any other layout."""
        p = self._phase(p, cef=True)
        n = _lib.mqmqa_ph_cef_num_constituents(self._db, p)
        Yc = _ffi.new("double[]", max(n, 1))
        g = _lib.mqmqa_ph_cef_line_gibbs(self._db, p, float(y), float(T),
                                         1 if per_mole_atoms else 0, Yc)
        if g != g:
            raise ValueError(_s(_lib.mqmqa_db_error()) or "cef_line_gibbs failed")
        return g, [Yc[i] for i in range(n)]

    @property
    def stoich(self):
        return [_s(_lib.mqmqa_db_stoich_name(self._db, i))
                for i in range(_lib.mqmqa_db_num_stoich(self._db))]

    def stoich_dummy(self, i):
        """True for a dummy compound (marked # in a ChemSage file), listed but never formed."""
        return bool(_lib.mqmqa_db_stoich_dummy(self._db, i))

    def stoich_gibbs(self, i, T):
        return _lib.mqmqa_db_stoich_gibbs(self._db, i, T)

    def stoich_elements(self, i):
        """Element amounts of stoichiometric phase i, in database element order."""
        out = _ffi.new("double[]", _lib.mqmqa_db_num_elements(self._db))
        _lib.mqmqa_db_stoich_elems(self._db, i, out)
        return list(out)

    # --- writers: each returns the file text and also saves it when a path is given.
    # A model the format cannot hold raises ConversionError; no file is written then.
    def _write(self, fn, path, source_name):
        src = source_name if source_name is not None else (self.source or "")
        return _save(_take_text(fn(self._db, src.encode()), _lib.mqmqa_db_error), path)

    def write_tdb(self, path=None, source_name=None):
        """Thermo-Calc .tdb: CEF solutions (with the Inden magnetic model) and compounds."""
        return self._write(_lib.mqmqa_db_write_tdb, path, source_name)

    def write_utdb(self, path=None, source_name=None):
        """Unified .utdb: the .tdb content plus MQMQA (SUBQ) liquids as MQ* statements."""
        return self._write(_lib.mqmqa_db_write_utdb, path, source_name)

    def write_dat(self, path=None, source_name=None):
        """ChemSage .dat (plain text): SUBQ/SUBG liquids, SUBL solutions, compounds."""
        return self._write(_lib.mqmqa_db_write_dat, path, source_name)

    def write_xtdb(self, path=None, source_name=None):
        """XTDB (XML): CEF solutions and compounds."""
        return self._write(_lib.mqmqa_db_write_xtdb, path, source_name)


def enumerate_quadruplets(n_cat, n_an):
    """The full quadruplet set: every unordered cation pair crossed with every
    unordered anion pair. Returns four aligned index lists (ca, cb, ax, ay)."""
    n = _lib.mqmqa_num_quadruplets(n_cat, n_an)
    ca = _ffi.new("int[]", n)
    cb = _ffi.new("int[]", n)
    ax = _ffi.new("int[]", n)
    ay = _ffi.new("int[]", n)
    _lib.mqmqa_enumerate_quadruplets(n_cat, n_an, ca, cb, ax, ay)
    return list(ca), list(cb), list(ax), list(ay)
