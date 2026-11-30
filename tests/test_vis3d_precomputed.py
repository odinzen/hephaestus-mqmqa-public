"""The 3D view's shipped liquidus surfaces (web/vis3d_precomputed.json, written by
scripts/precompute_vis3d.cjs) belong to the databases the page ships, and are what the engine
computes: the slag surface is recomputed here with the native library and compared."""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import mqmqa  # noqa: E402
from mqmqa import vis3d  # noqa: E402

WEB = ROOT / "web"
SHIPPED = json.loads((WEB / "vis3d_precomputed.json").read_text())["entries"]


def _view_systems():
    """name -> database file, as web/vis3d_view.js lists its built-in systems."""
    src = (WEB / "vis3d_view.js").read_text(encoding="utf-8")
    return dict(re.findall(r"(\w+): \{ dat: '\./([^']+)'", src))


def _text(dat):
    return (WEB / dat).read_text(encoding="utf-8").replace("\r\n", "\n")


def _hash(text):
    return hashlib.sha256(text.encode()).digest()[:12].hex()


def _array(enc, dtype):
    return np.frombuffer(base64.b64decode(enc["b64"]), dtype=dtype)


def test_every_built_in_system_has_a_surface_for_its_current_database():
    systems = _view_systems()
    assert set(systems) == {"slag", "cas"}
    for name, dat in systems.items():
        keys = [k for k, e in SHIPPED.items() if e["system"] == name]
        assert len(keys) == 1, name
        assert keys[0].split("|")[0] == _hash(_text(dat)), (
            f"{dat} changed since its 3D surface was computed; run node scripts/precompute_vis3d.cjs")


def test_the_key_is_what_the_view_looks_up():
    for key, e in SHIPPED.items():
        assert key.split("|", 2)[1:] == [e["cmd"], json.dumps(e["args"], separators=(",", ":"))]


def test_slag_surface_matches_the_native_engine():
    name, dat = "slag", _view_systems()["slag"]
    e = next(v for v in SHIPPED.values() if v["system"] == name)
    a, m = e["args"], e["mesh"]
    db = mqmqa.Database.read_string(_text(dat))
    ours = vis3d.liquidus_surface(db, a["tLo"], a["tHi"], n_temps=a["nTemps"], lattice_n=a["latticeN"],
                                  x_tol=a["xTol"], z_per_kelvin=a["zPerKelvin"])
    pos = _array(m["pos"], np.float32).reshape(-1, 3)
    tri = _array(m["tri"], np.uint32).reshape(-1, 3)
    assert m["labels"] == list(ours.labels)
    assert pos.shape == ours.pos.shape and np.array_equal(tri, ours.tri)
    # liquidus temperatures are located to 1 K (the default tTol); the browser and native builds
    # differ in the last digits, which moves one vertex of this surface by 0.04 K (2026-11-30
    # file). The height is temperature times zPerKelvin, so it gets the same 0.1 K bound.
    assert np.abs(pos[:, :2] - ours.pos[:, :2]).max() < 1e-5
    assert np.abs(pos[:, 2] - ours.pos[:, 2]).max() < 0.1 * a["zPerKelvin"]
    temp = _array(m["temp"], np.float64)
    assert np.abs(temp - ours.temp).max() < 0.1
