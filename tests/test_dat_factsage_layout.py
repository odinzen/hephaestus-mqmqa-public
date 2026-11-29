"""The .dat writer writes FactSage's line layout, which Thermochimica reads.

Hephaestus and pycalphad read a ChemSage file as a stream of tokens, so any line breaking
loads there. Thermochimica reads it record by record: each list-directed read takes what it
needs from one or more lines and drops the rest of the last, and SUBL and SUBQ constituent
names are cut from 25-column fields. A file in any other layout is misread or refused.

`TCRecords` below reads a written file under those rules, for the phase types the writer
produces, and the tests check that what it gets is what Hephaestus reads: the names, the
counts, and every Gibbs energy recomputed from the coefficients it found. The rules were
learned by reading Thermochimica's parser (src/parser/ParseCSDataBlock*.f90, ParseCSHeader.f90,
BSD-3-Clause); no code was taken from it. The FactSage-made Shishin slag file must come back
with every line holding as many fields as FactSage wrote.
"""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import roundtrip_util as U  # noqa: E402
from mqmqa import Database  # noqa: E402

SHISHIN = U.pycalphad_fixtures(["Shishin_Fe-Sb-O-S_slag.dat"])
# Fe-O's iron (SGTE, with its magnetic part as power terms) has four additional terms in some
# ranges. Thermochimica reads three, and no FactSage-made file seen holds more; the writer has
# no exact way to recast them, so the file stays readable by Hephaestus and pycalphad only.
FOUR_TERMS = pytest.mark.xfail(strict=True, raises=AssertionError,
                               reason="four additional Gibbs terms in a range; Thermochimica reads three")
DATS = [pytest.param(f, id=os.path.relpath(f, U.ROOT).replace("\\", "/"),
                     marks=[FOUR_TERMS] if os.path.basename(f) == "Fe-O.dat" else [])
        for f in U.shipped_databases() if f.endswith(".dat") and not U.is_nasa_thermo(f)]
DATS += [pytest.param(f, id="pycalphad/" + os.path.basename(f)) for f in SHISHIN]
T_CHECK = (400.37, 1100.37, 1900.37, 2600.37)


class TCRecords:
    """A .dat file read record by record, the way Thermochimica reads one."""

    def __init__(self, text):
        self.lines = text.splitlines()
        self.i = 0

    def line(self):
        s = self.lines[self.i]
        self.i += 1
        return s

    def read(self, n, conv=float):
        """n list-directed items from the next lines; the rest of the last line is dropped."""
        out = []
        while len(out) < n:
            out += self.line().split()
        return [conv(v) for v in out[:n]]

    def fields(self, n):
        """n names from 25-column fields, three to a line."""
        names = []
        while len(names) < n:
            s = self.line()
            names += [s[k * 25:(k + 1) * 25].strip() for k in range(min(3, n - len(names)))]
        return names

    def species(self, n_el):
        head = self.line()
        name, dummy = head[:26].replace("#", "").strip(), "#" in head[:26]
        kind, n_int, *stoich = self.read(2 + n_el)
        assert kind in (1, 4), (name, kind)
        intervals = []
        for _ in range(int(n_int)):
            coeff = self.read(7)
            add = []
            if kind == 4:
                rec = self.line().split()
                l = int(rec[0])
                assert 0 <= l <= 3, (name, "Thermochimica reads at most 3 additional terms")
                vals = [float(v) for v in rec[1:]]
                while len(vals) < 2 * l:
                    vals += [float(v) for v in self.line().split()]
                add = [(vals[2 * k], vals[2 * k + 1]) for k in range(l)]
            intervals.append((coeff, add))
        return dict(name=name, dummy=dummy, stoich=stoich, intervals=intervals)


def gibbs(sp, T):
    """G from the record's coefficients, basis 1 T TlnT T^2 T^3 1/T as the header states."""
    for coeff, add in sp["intervals"]:
        if T < coeff[0]:
            break
    a, b, c, d, e, f = coeff[1:]
    g = a + b * T + c * T * math.log(T) + d * T ** 2 + e * T ** 3 + f / T
    return g + sum(k * (math.log(T) if x == 99 else T ** x) for k, x in add)


def read_records(text):
    r = TCRecords(text)
    out = dict(title=r.line())
    n_el, n_soln, gas = r.read(3, int)
    r.i -= 1
    head = r.read(len(r.lines[r.i].split()), int)
    assert gas == 0, "the first solution phase, the gas, holds no species"
    counts, n_stoich = head[3:3 + n_soln - 1], head[2 + n_soln]
    assert len(head) == 3 + n_soln
    out["elements"] = r.fields(n_el)
    r.read(n_el)
    assert r.read(7, int) == [6, 1, 2, 3, 4, 5, 6]
    assert r.read(7, int) == [6, 1, 2, 3, 4, 5, 6]
    out["phases"] = []
    for count in counts:
        ph = dict(name=r.line()[:25].strip(), type=r.read(1, str)[0], count=count)
        out["phases"].append(ph)
        if ph["type"] in ("SUBQ", "SUBG"):
            if ph["type"] == "SUBG":
                r.read(1)
            n_pair, n_z = r.read(2, int)
            ph["pairs"] = []
            for _ in range(n_pair):
                ph["pairs"].append(r.species(n_el))
                r.read(5)
                if ph["type"] == "SUBQ":
                    r.read(1)
            n_cat, n_an = r.read(2, int)
            ph["cations"], ph["anions"] = r.fields(n_cat), r.fields(n_an)
            for n in (n_cat, n_cat, n_an, n_an, n_pair, n_pair):
                r.read(n)
            for _ in range(n_z):
                r.read(8)
            ph["mix"] = []
            while (k := r.read(1, int)[0]) != 0:
                assert k in (3, 4), f"mixing type {k}: Thermochimica reads 3 or 4"
                code = r.read(9, str)
                assert code[0] in "QGRB"
                r.read(6)
                r.read(6)
                r.read(8)
                ph["mix"].append(k)
        elif ph["type"] == "SUBL":
            ph["species"] = [r.species(n_el) for _ in range(count)]
            n_sub = r.read(1, int)[0]
            r.read(n_sub)
            ncon = r.read(n_sub, int)
            ph["sublattices"] = [r.fields(n) for n in ncon]
            for _ in range(n_sub):
                r.read(count)
            while (j := r.read(1, int)[0]) != 0:
                *_, n_order = r.read(j + 1, int)
                for _ in range(n_order):
                    r.read(6)
        elif ph["type"] == "RKMP":
            ph["species"] = [r.species(n_el) for _ in range(count)]
            while (k := r.read(1, int)[0]) != 0:
                assert k == 2
                *_, n_order = r.read(3, int)
                for _ in range(n_order):
                    r.read(6)
        else:
            raise AssertionError(f"the writer wrote phase type {ph['type']}")
    out["compounds"] = [r.species(n_el) for _ in range(n_stoich)]
    assert all(not s.strip() for s in r.lines[r.i:]), "text left after the last compound"
    return out


@pytest.mark.parametrize("path", DATS)
def test_written_dat_reads_record_by_record(path):
    db = Database.read(path)
    text = db.write_dat()
    rec = read_records(text)
    back = Database.read_string(text)

    assert [e.upper() for e in rec["elements"]] == [e for e, _ in db.elements]
    assert all(e[0].isupper() and e[1:] == e[1:].lower() for e in rec["elements"])
    assert [p["name"] for p in rec["phases"]] == db.phase_names
    for p, ph in enumerate(rec["phases"]):
        if ph["type"] in ("SUBQ", "SUBG"):
            cats, ans = db.cations(p), db.anions(p)
            assert ph["cations"] == [c["name"] for c in cats]
            assert ph["anions"] == [a["name"] for a in ans]
            nc, na = len(cats), len(ans)
            assert ph["count"] == nc * (nc + 1) // 2 * (na * (na + 1) // 2), "species count is every quadruplet"
            assert len(ph["mix"]) == len(db.mqmx(p, 1000.0)["A"])
            for T in T_CHECK:
                G = db.pairs(p, T)["G"]
                assert [U.rel(gibbs(s, T), g) < 1e-12 for s, g in zip(ph["pairs"], G)] == [True] * len(G)
        elif ph["type"] == "SUBL":
            assert ph["sublattices"] == [s["constituents"] for s in db.cef_sublattices(p)]
        else:
            assert ph["species"] and [s["name"] for s in ph["species"]] == db.cef_sublattices(p)[0]["constituents"]

    n = len(db.stoich)
    assert [s["name"] for s in rec["compounds"][:n]] == db.stoich
    for i, s in enumerate(rec["compounds"][:n]):
        assert s["dummy"] == db.stoich_dummy(i)
        for T in T_CHECK:
            assert U.rel(gibbs(s, T), db.stoich_gibbs(i, T)) < 1e-12, (s["name"], T)
    # every element alone in some compound, a dummy where the data have none (Thermochimica's rule)
    for e in range(len(rec["elements"])):
        assert any(s["stoich"][e] > 0 and sum(v != 0 for v in s["stoich"]) == 1 for s in rec["compounds"]), \
            rec["elements"][e]
    assert all(s["dummy"] for s in rec["compounds"][n:])

    # and Hephaestus reads the same model back
    U.compare(db, back)


def test_decreasing_pair_is_written_increasing_with_the_same_energy(tmp_path, monkeypatch):
    """The CaO-Al2O3-SiO2 builder lists its Al-Si terms Si first (Q 3 2 ...), an order
    FactSage is said to skip. The writer lists the pair increasing with its two exponents
    swapped along, and the liquid's energy at fixed quadruplet fractions does not change."""
    import importlib.util
    import numpy as np
    from mqmqa import dbbuild
    from mqmqa.equilibrium import build_inputs, gibbs_per_quad

    spec = importlib.util.spec_from_file_location(
        "cas_bd_layout", os.path.join(U.ROOT, "data", "cao-al2o3-sio2", "build_dat.py"))
    bd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bd)
    monkeypatch.setattr(dbbuild, "factsage_layout", lambda t: t)   # the builder's own text
    path = bd.build(out=str(tmp_path / "raw.dat"))
    assert "\n Q   3   2 " in open(path, encoding="ascii").read()
    orig = Database.read(str(path))
    text = orig.write_dat()
    back = Database.read_string(text)
    codes = [s.split() for s in text.splitlines() if s[:3] in (" Q ", " G ", " R ", " B ")]
    assert codes and all(int(c[1]) <= int(c[2]) and int(c[3]) <= int(c[4]) for c in codes)
    rng = np.random.default_rng(5)
    for T in (1273.37, 1873.37, 2273.37):
        io, ib = build_inputs(orig, 0, T), build_inputs(back, 0, T)
        for _ in range(8):
            X = rng.dirichlet(np.ones(len(io["qca"])))
            assert U.rel(gibbs_per_quad(io, X), gibbs_per_quad(ib, X)) < 1e-14


@pytest.mark.skipif(not SHISHIN, reason="pycalphad's test databases are not installed")
def test_factsage_file_keeps_its_line_layout():
    """FactSage's own Shishin slag file comes back line for line: every line after the title
    holds as many fields as FactSage wrote there."""
    orig = open(SHISHIN[0], encoding="ascii").read().splitlines()
    new = Database.read(SHISHIN[0]).write_dat().splitlines()
    assert len(new) == len(orig)
    diff = [(k + 1, a, b) for k, (a, b) in enumerate(zip(orig, new)) if k and len(a.split()) != len(b.split())]
    assert not diff, diff[:5]


def test_record_reader_catches_a_token_layout():
    """The checker itself: the layout the writer used before (excess-term size and indices on
    one line, mixing type 1) is what Thermochimica misreads, and the reader here must fail on it."""
    text = Database.read(os.path.join(U.ROOT, "data", "licl-kcl", "LiCl-KCl.dat")).write_dat()
    with pytest.raises(AssertionError, match="mixing type 1"):
        read_records(text.replace("\n   3\n Q ", "\n   1\n Q ", 1))
    lines = text.splitlines()
    k = next(i for i, s in enumerate(lines) if s.split() == ["LI+1", "K+1"])
    assert read_records(text)["phases"][0]["cations"] == ["LI+1", "K+1"]
    lines[k] = " LI+1 K+1"     # names apart by a space, not in their fields
    assert read_records("\n".join(lines))["phases"][0]["cations"] != ["LI+1", "K+1"]
