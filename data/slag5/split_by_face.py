"""Which face's ternary terms drive the five-oxide split?

Writes the five-oxide file once per face with that face's ternary terms set to zero (and once with
none at all), then runs split_full.py on each, so the two-liquid counts can be set side by side.

Run:  python split_by_face.py OUTDIR [--T=1673] [--n=20] [--workers=N] [--only=CAS,CMA] [--at=JSON]
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
sys.path.insert(0, str(HERE))

import build_dat  # noqa: E402
import liquid  # noqa: E402

# (pair, additional cation) of every ternary term liquid.ternary_terms() assembles, by face
FACES = {
    "CAS": [(("CaO", "SiO2"), "AlO1.5"), (("SiO2", "AlO1.5"), "CaO"), (("CaO", "AlO1.5"), "SiO2")],
    "CMA": [(("CaO", "MgO"), "AlO1.5"), (("CaO", "AlO1.5"), "MgO"), (("MgO", "AlO1.5"), "CaO")],
    "CFA": [(("CaO", "FeO"), "AlO1.5"), (("FeO", "AlO1.5"), "CaO")],
    "MAS": [(("MgO", "SiO2"), "AlO1.5")],
    "CMS": [(("CaO", "SiO2"), "MgO"), (("MgO", "SiO2"), "CaO")],
    "CFS": [(("CaO", "FeO"), "SiO2"), (("CaO", "SiO2"), "FeO")],          # Fe-Si with Ca is stored as 0
    "FMS": [(("FeO", "SiO2"), "MgO"), (("MgO", "SiO2"), "FeO")],
}


def zero(faces):
    new = {}
    for f in faces:
        for pair, add in FACES[f]:
            new.setdefault(pair, []).append((0.0, 0.0, add))
    return new


def main():
    a = sys.argv[1:]
    out = Path(next(s for s in a if not s.startswith("--")))
    only = next((s[7:].split(",") for s in a if s.startswith("--only=")), None)
    passed = [s for s in a if s.startswith(("--T=", "--n=", "--workers=", "--at="))]
    out.mkdir(parents=True, exist_ok=True)
    stored = {k: {t.add_cat for t in v} for k, v in liquid.ternary_terms().items()}
    for pair, add in (t for f in FACES.values() for t in f):
        assert add in stored.get(pair, set()), f"no stored term {pair} with {add}"
    runs = {"all": list(FACES)} if not only or "all" in only else {}
    runs.update({f: [f] for f in FACES if not only or f in only})
    for name, faces in runs.items():
        path = out / f"no_{name}.dat"
        build_dat.build(out=path, new=zero(faces))
        print(f"=== {name} terms at zero", flush=True)
        subprocess.run([sys.executable, str(HERE / "split_full.py"), str(path), *passed,
                        f"--json={out / f'no_{name}.json'}"], check=True)


if __name__ == "__main__":
    main()
