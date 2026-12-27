"""Build the whole Sol package folder from this working tree (committed and uncommitted files alike).

    python scripts/sol_slag/build_package.py [OUT]     (default ~/Downloads/hephaestus-slag-sol)

The folder is always rebuilt whole, because Michael replaces the package on Sol whole. Each entry of
VARIANTS is one copy of the tree under trees/, differing only in the CaO fusion enthalpy
(data/slag5/ENDMEMBER_RULE.md, stage B); JOBS lists what runs in which copy. Text files go out with
LF endings (the Windows checkout has CRLF, which breaks the shell scripts). The manifest records the
base commit, the uncommitted files and a SHA-256 for every file.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KIT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads" / "hephaestus-slag-sol"
SKIP = (".dll", ".pyd", ".so", ".pyc")
# The CaO fusion enthalpy is written twice: data/cao-sio2 (CaO-SiO2, CaO-MgO, CaO-FeO, the five-oxide
# liquid) and dbbuild's starter library (CaO-Al2O3, CaO-Al2O3-SiO2). Every variant changes both.
CAO_FUSION = {"data/cao-sio2/build_dat.py": ("Tm=2845.0, dHfus=79500.0,", "Tm=2845.0, dHfus={:.1f},"),
              "python/mqmqa/dbbuild.py": ("2845.0, 79500.0,", "2845.0, {:.1f},")}
VARIANTS = {"h795": 79500.0, "h740": 74000.0, "h680": 68000.0, "h620": 62000.0, "h567": 56700.0}
# name, tree, working directory, command (CPUS becomes the job's core count)
JOBS = [row for v in VARIANTS for row in (
    (f"caosio2-{v}", v, "data/cao-sio2/assessment", "assess.py --fit"),
    (f"caoal2o3-{v}", v, "data/cao-al2o3/assessment", "assess.py --fit"),
    (f"caomgo-{v}", v, "data/cao-mgo/assessment", "assess.py --fit-joint"),
    (f"caofeo-{v}", v, "data/cao-feo/assessment", "assess.py --select --workers=CPUS"))] + [
    ("feoal2o3", "h795", "data/feo-al2o3/assessment", "assess.py --stage=liquid --fit"),
    ("feo-liquid", "h795", "data/fe-o/assessment", "assess.py liquid"),
    ("feomgosio2", "h795", "data/feo-mgo-sio2/assessment", "assess.py --fit")]


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout


def put(raw, dst):
    if b"\0" not in raw[:8192]:
        raw = raw.replace(b"\r\n", b"\n")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


if OUT.exists():
    sys.exit(f"{OUT} exists; move it to the Recycle Bin first so only one package is there to pick")
files = [f for f in git("ls-files", "-co", "--exclude-standard", "src", "python", "data").splitlines()
         if not f.endswith(SKIP) and "__pycache__" not in f]
dirty = set(git("status", "--porcelain", "--untracked-files=all", "src", "python", "data").splitlines())
rows = []
for v, dh in VARIANTS.items():
    for f in files:
        raw = (ROOT / f).read_bytes()
        if f in CAO_FUSION:
            old, new = CAO_FUSION[f]
            text = raw.decode("utf-8")
            assert text.count(old) == 1, f"CaO fusion line moved in {f}; update CAO_FUSION"
            raw = text.replace(old, new.format(dh)).encode("utf-8")
        rows.append(f"{put(raw, OUT / 'trees' / v / f)}  trees/{v}/{f}")
(OUT / "jobs.txt").write_text("# name  tree  working directory  command\n"
                              + "".join(f"{n}  {t}  {w}  {c}\n" for n, t, w, c in JOBS), encoding="utf-8",
                              newline="\n")
for f in ("sol_config.sh", "setup.sh", "submit.sh", "run_job.slurm", "CHECKLIST.md"):
    rows.append(f"{put((KIT / f).read_bytes(), OUT / f)}  {f}")
head = git("rev-parse", "--short", "HEAD").strip()
(OUT / "MANIFEST.txt").write_text(
    f"Built from {ROOT.name} at {head} plus the uncommitted changes listed below.\n"
    f"Trees (CaO fusion enthalpy, J): {VARIANTS}\n\n"
    "Uncommitted:\n" + "\n".join(sorted(dirty)) + "\n\nFiles:\n" + "\n".join(rows) + "\n",
    encoding="utf-8", newline="\n")
print(f"{len(rows)} files, {len(JOBS)} jobs -> {OUT}")
