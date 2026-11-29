"""Every shipped .dat, as laid out by Hephaestus's .dat writer, loaded in Thermochimica.

For each file: load it in Thermochimica unchanged (InputScriptMode, under WSL; --rewrite loads
Database.write_dat's output instead) at one condition, and compare the Gibbs energy at Thermochimica's own converged state, the
quadruplet amounts, site fractions, species fractions and compound moles it reports, with
Hephaestus's energy of that same state. Thermochimica's energy there is the sum of moles times
chemical potential over its species; its "integral Gibbs energy" is the element potentials
times the element amounts, a dual estimate that carries its convergence error, and is listed
beside it. Both codes use Thermochimica's R = 8.314472 (set in the written file's R sentence
for the Hephaestus side).

Usage, from the repository root:
    THERMOCHIMICA_DIR=C:/path/to/thermochimica python validation/thermochimica/writer_check/run.py
Writes RESULTS.md beside this script; the written files and Thermochimica's output go to
writer_check/out/ (not tracked).
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tests"))
from mqmqa import Database  # noqa: E402
from mqmqa.dbbuild import factsage_layout  # noqa: E402
from mqmqa.equilibrium import build_inputs, gibbs_per_quad  # noqa: E402
import roundtrip_util as U  # noqa: E402

# --rewrite: load what Database.write_dat writes from each file (the check before the shipped
# files were laid out); by default the shipped files are loaded as they are.
SHIPPED_AS_IS = "--rewrite" not in sys.argv
OUT = HERE / "out"
# a thermochimica-ref checkout beside the repository (or beside the checkout a worktree belongs to)
TC = Path(os.environ["THERMOCHIMICA_DIR"]) if "THERMOCHIMICA_DIR" in os.environ else next(
    (p / "thermochimica-ref" for p in ROOT.parents if (p / "thermochimica-ref").is_dir()),
    ROOT.parent / "thermochimica-ref")
R_TC = "8.314472"
Z = {s.upper(): i + 1 for i, s in enumerate(
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn".split())}
# files with no MQMQA liquid: a composition inside their solids
CONDITIONS = {
    "Olivine-CEF.dat": ({"FE": 1.0, "MG": 1.0, "SI": 1.0, "O": 4.0}, 1200.0),
    "Olivine-Opx-CEF.dat": ({"FE": 0.5, "MG": 1.5, "SI": 1.0, "O": 4.0}, 1500.0),
    "Olivine-Opx-Cpx-CEF.dat": ({"CA": 0.25, "FE": 0.25, "MG": 1.5, "SI": 1.5, "O": 5.0}, 1400.0),
    "Clinopyroxene-CEF.dat": ({"CA": 1.0, "MG": 0.8, "FE": 0.2, "SI": 2.0, "O": 6.0}, 1300.0),
    "Spinel-CEF.dat": ({"MG": 0.8, "FE": 0.2, "AL": 2.0, "O": 4.0}, 1300.0),
}


def wsl(p):
    p = str(Path(p).resolve()).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def element_of(ion):
    return re.match(r"[A-Za-z]+", ion).group(0).upper()


def condition(db, name):
    """One formula unit of each liquid pair (cation with its share of the anion)."""
    if name in CONDITIONS:
        return CONDITIONS[name]
    p = next(i for i in range(len(db.phase_names)) if db.phase_kind(i) == 0)
    an = db.anions(p)[0]
    amounts = {}
    for c in db.cations(p):
        amounts[element_of(c["name"])] = amounts.get(element_of(c["name"]), 0.0) + 1.0
        amounts[element_of(an["name"])] = amounts.get(element_of(an["name"]), 0.0) + c["charge"] / an["charge"]
    return amounts, (1100.0 if element_of(an["name"]) == "CL" else 1900.0)


def run_thermochimica(dat, amounts, T):
    out = OUT / (dat.stem + ".json")
    out.unlink(missing_ok=True)
    lines = [f"data file         = {wsl(dat)}", f"temperature       = {T!r}", "pressure          = 1",
             "temperature unit  = K", "pressure unit     = atm", "mass unit         = moles",
             *[f"mass({Z[e]})".ljust(18) + f"= {a!r}" for e, a in amounts.items()],
             "print mode        = 0", "write json        = .TRUE.", f"output            = {wsl(out)}"]
    ti = OUT / (dat.stem + ".ti")
    ti.write_text("\n".join(lines) + "\n", newline="\n")
    cmd = (f"source ~/miniforge3/etc/profile.d/conda.sh && conda activate thermochimica && "
           f"cd {wsl(TC)} && ./bin/InputScriptMode {wsl(ti)}")
    r = subprocess.run(["wsl", "bash", "-lc", cmd], capture_output=True, text=True, timeout=600,
                       stdin=subprocess.DEVNULL)
    d = json.loads(out.read_text()).get("1", {}) if out.exists() else {}
    if "integral Gibbs energy" not in d:
        msg = [s.strip() for s in (r.stdout + r.stderr).splitlines() if "DEBUG" in s or "rror" in s]
        return None, " ".join(msg)[:160] or "no result"
    return d, ""


def tc_energy(d):
    s = 0.0
    for ph in d["solution phases"].values():
        if ph["moles"] > 0:
            s += sum(q["moles"] * q["chemical potential"] for q in (ph.get("quadruplets") or ph["species"]).values())
    return s + sum(ph["moles"] * ph["chemical potential"] for ph in d["pure condensed phases"].values() if ph["moles"] > 0)


def heph_energy(db, d, T):
    total = 0.0
    for name, ph in d["solution phases"].items():
        if ph["moles"] <= 0:
            continue
        p = db.phase_index(name)
        if db.phase_kind(p) == 0:
            inp = build_inputs(db, p, T)
            cats, ans = [c["name"] for c in db.cations(p)], [a["name"] for a in db.anions(p)]
            key = {(inp["qca"][k], inp["qcb"][k], inp["qax"][k], inp["qay"][k]): k for k in range(len(inp["qca"]))}
            X = [0.0] * len(key)
            for q in ph["quadruplets"].values():
                a, b, x, y = q["constituents"]
                X[key[tuple(sorted([cats.index(a), cats.index(b)]) + sorted([ans.index(x), ans.index(y)]))]] += q["moles"]
            n = sum(X)
            total += gibbs_per_quad(inp, [v / n for v in X]) * n
        else:
            subl = db.cef_sublattices(p)
            if "sublattices" in ph:
                tc_sub = list(ph["sublattices"].values())
                Y = [tc_sub[s]["constituents"].get(c, 0.0) for s, sl in enumerate(subl) for c in sl["constituents"]]
            else:
                Y = [ph["species"][c]["mole fraction"] if c in ph["species"] else 0.0 for c in subl[0]["constituents"]]
            total += db.cef_gibbs(p, Y, T, per_mole_atoms=False) * sum(q["moles"] for q in ph["species"].values())
    for name, ph in d["pure condensed phases"].items():
        if ph["moles"] > 0:
            total += ph["moles"] * db.stoich_gibbs(db.stoich.index(name), T)
    return total


def main():
    OUT.mkdir(exist_ok=True)
    files = [Path(f) for f in U.shipped_databases()
             if f.endswith(".dat") and not U.is_nasa_thermo(f)
             and Path(f).relative_to(ROOT).parts[0] == "data"]   # web/ holds copies of these
    rows = []
    for f in files:
        db = Database.read(str(f))
        text = f.read_text(encoding="ascii")
        if SHIPPED_AS_IS:
            # the builders lay every shipped file out with the writer: check, then load it unchanged
            assert factsage_layout(text) == text, f"{f} is not in the writer's layout"
            dat = f
        else:
            text = db.write_dat()
            dat = OUT / f.name
            dat.write_text(text, newline="\n")
        title, rest = text.split("\n", 1)
        if "Gas constant R" in title:
            title = re.sub(r"Gas constant R = \S+ J", f"Gas constant R = {R_TC} J", title, count=1)
        else:
            title += f" Gas constant R = {R_TC} J/(mol K)."
        same_r = Database.read_string(title + "\n" + rest)
        assert same_r.R == float(R_TC)
        amounts, T = condition(db, f.name)
        d, why = run_thermochimica(dat, amounts, T)
        rel_path = f.relative_to(ROOT).as_posix()
        if d is None:
            rows.append(f"| `{rel_path}` | {T:g} | not solved: {why} | | |")
            print(rows[-1], flush=True)
            continue
        g_tc, g_h, g_dual = tc_energy(d), heph_energy(same_r, d, T), d["integral Gibbs energy"]
        stable = ", ".join(sorted([k for k, v in d["solution phases"].items() if v["moles"] > 0]
                                  + [k for k, v in d["pure condensed phases"].items() if v["moles"] > 0]))
        rows.append(f"| `{rel_path}` | {T:g} | {stable} | {(g_h - g_tc) / abs(g_tc):+.1e} | "
                    f"{(g_dual - g_tc) / abs(g_tc):+.1e} |")
        print(rows[-1], flush=True)
    head = ["# The .dat writer's files in Thermochimica", "",
            "Written by `run.py` (see its docstring). Relative differences against Thermochimica's",
            "energy at its own converged state (moles times chemical potential, summed).", "",
            "| file | T (K) | stable in Thermochimica | Hephaestus at that state | Thermochimica's dual estimate |",
            "|---|---|---|---|---|"]
    (HERE / "RESULTS.md").write_text("\n".join(head + rows) + "\n", newline="\n")


if __name__ == "__main__":
    main()
