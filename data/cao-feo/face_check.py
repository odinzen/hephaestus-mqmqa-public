"""What the assessed CaO-FeO edge does to the CaO-FeO-SiO2 face of the shipped quaternary liquid.

The shipped data/cao-feo-mgo-sio2 liquid has an ideal CaO-FeO edge, and its PROVENANCE reports
a two-liquid region on the CaO-FeO-SiO2 face that no measurement supports (about 100 nodes of a
1/40 grid at 1700 K, liquid only). This builds that face twice in memory, as shipped and with
the CaO-FeO terms of data/cao-feo added, and counts the grid nodes where the liquid alone
splits in two. Nothing is written into data/cao-feo-mgo-sio2: changing the shipped quaternary
is a separate decision.

Run:  python face_check.py [T_K] [n]
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
import mqmqa  # noqa: E402
from mqmqa import gem  # noqa: E402


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


quat = _load("fc_quat", HERE.parent / "cao-feo-mgo-sio2" / "build_dat.py")
cf = _load("fc_cf", HERE / "build_dat.py")

# CaO-FeO on the quaternary's indices: Ca = 1, Fe = 2, O = 5
CAFE = cf.assessed_excess(li=(1, 2, 5, 5))


def face_db(with_edge):
    excess = quat.EXCESS + (CAFE if with_edge else [])
    return mqmqa.Database.read_string(quat.build(excess=excess, cations=["Ca", "Fe", "Si"]))


_DB = None


def _init(with_edge):
    global _DB
    _DB = face_db(with_edge)


def _node(args):
    T, ca, fe, si = args
    r = gem.equilibrium(_DB, T, {"CA": ca, "FE": fe, "SI": si, "O": ca + fe + 2 * si})
    if len(r.sets) < 2:
        return None
    ox = []
    for s in r.sets:
        c, f, q = s.x.get("CA", 0.0), s.x.get("FE", 0.0), s.x.get("SI", 0.0)
        t = c + f + q
        ox.append((round(c / t, 3), round(f / t, 3), round(q / t, 3)))
    return ca, fe, si, ox


def two_liquid_nodes(with_edge, T, n=40, workers=None):
    """Grid nodes (oxide mole fractions, all three present) where the liquid alone is two
    liquids, as (x_CaO, x_FeO, x_SiO2, the two liquids' oxide fractions)."""
    from concurrent.futures import ProcessPoolExecutor
    grid = [(T, i / n, j / n, (n - i - j) / n) for i in range(1, n) for j in range(1, n - i)]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(with_edge,)) as ex:
        return [r for r in ex.map(_node, grid, chunksize=8) if r]


SILICA_RICH = 0.85    # a liquid above this x_SiO2 marks the measured silica-side gap


def classify(nodes):
    """Split nodes into the silica-rich gap (one liquid nearly silica, as in the FeO-SiO2 and
    CaO-SiO2 binaries) and the basic split no measurement supports."""
    silica = [p for p in nodes if max(l[2] for l in p[3]) > SILICA_RICH]
    return silica, [p for p in nodes if p not in silica]


def main():
    T = float(sys.argv[1]) if len(sys.argv) > 1 else 1700.0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    for tag, edge in (("shipped (CaO-FeO ideal)", False), ("with the CaO-FeO edge", True)):
        silica, basic = classify(two_liquid_nodes(edge, T, n))
        print(f"{tag}, {T:.0f} K, {(n - 1) * (n - 2) // 2} interior nodes: {len(silica)} in the "
              f"silica-rich gap, {len(basic)} in a basic two-liquid split")
        if basic:
            w = max(basic, key=lambda p: abs(p[3][0][2] - p[3][1][2]) + abs(p[3][0][0] - p[3][1][0]))
            print(f"   widest basic split at CaO/FeO/SiO2 {w[:3]}: liquids {w[3]}")


if __name__ == "__main__":
    main()
