"""The offline worker must list every file the deployed calculator needs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_service_worker_lists_the_current_web_files():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_offline.py"), "--check"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_manifest_icons_are_images_of_their_stated_size():
    import json
    from PIL import Image
    manifest = json.loads((ROOT / "web" / "manifest.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        with Image.open(ROOT / "web" / icon["src"]) as im:
            im.load()   # a damaged file fails here, not only one that is missing
            assert "%dx%d" % im.size == icon["sizes"], icon["src"]
