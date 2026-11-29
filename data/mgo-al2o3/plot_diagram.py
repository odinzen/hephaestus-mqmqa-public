"""Draw the MgO-Al2O3 diagram from the written file (gem, all phases) over the measured data.

Run:  python plot_diagram.py OUT.png [path.dat]
Phase boundaries are the compositions of the coexisting phases gem returns on a grid of bulk
compositions and temperatures. Filled symbols were fitted, open ones held out.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                  # noqa: E402
import numpy as np                               # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assessment"))
sys.path.insert(0, str(HERE.parents[1] / "python"))

import mqmqa                                     # noqa: E402
import dataset as ds                             # noqa: E402
from phase_diagram import mol_al2o3              # noqa: E402
from validate import eq, x_al                    # noqa: E402


def boundaries(db):
    pts = []
    for T in np.arange(1500.0, 3120.0, 20.0):
        for xb in np.linspace(0.005, 0.995, 70):
            ph, _ = eq(db, T, float(xb))
            if len(ph) == 2:
                pts += [(mol_al2o3(x_al(s)), T) for s in ph.values()]
    return np.array(pts)


def main(out, path):
    db = mqmqa.Database.read(str(path))
    b = boundaries(db)
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    ax.plot(b[:, 0], b[:, 1] - 273.15, ".", ms=1.2, color="0.35")

    def mark(x, T, held, color, label=None):
        ax.plot(mol_al2o3(x), T - 273.15, "o" if not held else "s", ms=5, color=color,
                mfc=color if not held else "white", label=label)

    seen = set()
    def lab(name):
        if name in seen:
            return None
        seen.add(name)
        return name

    for r in ds.LIQUIDUS:
        mark(r["x"], r["T"], r["held"], "tab:red", lab("Alper 1962 liquidus"))
    for r in ds.EUTECTICS:
        if r["x"] is not None:
            mark(r["x"], r["T"], r["held"], "tab:red" if "Alper" in r["src"] else "tab:purple",
                 lab(r["src"] + " eutectic"))
        for ph, (xm, _) in r["x_solid"].items():
            mark(xm, r["T"], r["held"], "tab:blue", lab("Alper 1962 solid solutions"))
    for r in ds.SPINEL_MELTING:
        mark(2 / 3, r["T"], r["held"], "tab:red" if "Alper" in r["src"] else "tab:purple",
             lab(r["src"] + " spinel melting"))
    for r in ds.BOUNDARIES:
        c = {"Fujii 2000 Table 4": "tab:green", "Alper 1962": "tab:blue"}.get(r["src"], "tab:orange")
        mark(r["x"], r["T"], r["held"], c, lab(r["src"]))
    for r in ds.PERICLASE_SOLIDUS:
        mark(r["x"], r["T"], False, "tab:blue")
    ax.axhline(1925, xmin=0.75, color="tab:purple", lw=1, ls="--")
    ax.set_xlabel("Al$_2$O$_3$ (mol%)")
    ax.set_ylabel("Temperature (°C)")
    ax.set_xlim(0, 100)
    ax.set_ylim(1200, 2900)
    ax.legend(fontsize=7, loc="upper right", frameon=False)
    ax.set_title("MgO-Al$_2$O$_3$ Assessment")
    fig.tight_layout()
    fig.savefig(out, dpi=160)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else HERE / "MgO-Al2O3.dat")
