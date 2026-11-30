"""Build the Windows desktop installer and copy it to desktop/dist/ under the fixed name the
website's download link expects (web/app_install.js, DESKTOP_URL).

Needs the `desktop` conda env (conda-forge rust + nodejs) and, once, `npm install` in desktop/.
The app shows the tracked web/ folder as it is, so build after web/ is final:

    python scripts/build_desktop.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESK = ROOT / "desktop"
ENV = Path(os.environ.get("HEPH_DESKTOP_ENV", Path.home() / "miniforge3" / "envs" / "desktop"))
NAME = "hephaestus-mqmqa-Windows-x64-setup.exe"


def third_party_licenses(env):
    """Every Rust library compiled into the app, with its license texts, for the installer.
    The permissive licenses they carry (MIT, Apache-2.0, BSD, Zlib, MPL-2.0, Unicode) ask for
    their notices to travel with the binary."""
    meta = json.loads(subprocess.run(
        [shutil.which("cargo", path=env["PATH"]), "metadata", "--format-version", "1",
         "--filter-platform", "x86_64-pc-windows-msvc"],
        cwd=DESK / "src-tauri", env=env, check=True, capture_output=True, text=True, encoding="utf-8").stdout)
    used = {n["id"] for n in meta["resolve"]["nodes"]}
    pkgs = sorted((p for p in meta["packages"] if p["id"] in used and p["name"] != "hephaestus-desktop"),
                  key=lambda p: (p["name"], p["version"]))
    parts = ["Third-party software in the Hephaestus desktop app\n",
             "The app is built with Tauri and the Rust libraries below. Each is listed with its "
             "license and the license files it ships.\n"]
    for p in pkgs:
        parts.append("=" * 78 + f"\n{p['name']} {p['version']}\nLicense: {p.get('license') or 'see files'}\n"
                     f"Source: {p.get('repository') or 'https://crates.io/crates/' + p['name']}\n")
        folder = Path(p["manifest_path"]).parent
        files = sorted(f for f in folder.iterdir() if f.is_file() and re.match(r"(LICEN[CS]E|COPYING|NOTICE)", f.name, re.I))
        for f in files:
            parts.append(f"--- {f.name} ---\n{f.read_text(encoding='utf-8', errors='replace').strip()}\n")
        if not files:
            parts.append("(no license file in the published package; the license above applies)\n")
    out = DESK / "src-tauri" / "THIRD_PARTY_LICENSES.txt"
    out.write_text("\n".join(parts), encoding="utf-8")
    return len(pkgs)


def main():
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(ENV), str(ENV / "Library" / "bin"), env["PATH"]])
    npx = shutil.which("npx", path=env["PATH"])
    if not npx:
        sys.exit(f"npx not found; create the env first: conda create -n desktop -c conda-forge rust nodejs")
    if not (DESK / "node_modules").exists():
        subprocess.run([shutil.which("npm", path=env["PATH"]), "install"], cwd=DESK, env=env, check=True)
    print(f"{third_party_licenses(env)} third-party libraries listed in THIRD_PARTY_LICENSES.txt")
    subprocess.run([npx, "tauri", "build"], cwd=DESK, env=env, check=True)
    built = sorted((DESK / "src-tauri" / "target" / "release" / "bundle" / "nsis").glob("*-setup.exe"),
                   key=lambda p: p.stat().st_mtime)
    if not built:
        sys.exit("tauri build finished but produced no installer")
    out = DESK / "dist" / NAME
    out.parent.mkdir(exist_ok=True)
    shutil.copy2(built[-1], out)
    print(f"{out} ({out.stat().st_size / 1048576:.1f} MB), from {built[-1].name}")


if __name__ == "__main__":
    main()
