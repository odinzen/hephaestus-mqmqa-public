"""Draw the app icons from the 16x16 pixel-art favicon in web/index.html.

One source for every icon: the browser tab, the home-screen and installed-app icons
(web/icons/) and the desktop app's master image (desktop/src-tauri/icons/source.png,
which `npx tauri icon` turns into the .ico and the rest). Run from the repo root:

    python scripts/build_icons.py
"""
import re
import urllib.parse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GRID = 16


def favicon_pixels():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"<link rel=\"icon\" href='data:image/svg\+xml,(.*?)'>", html)
    if not m:
        raise SystemExit("favicon link not found in web/index.html")
    svg = urllib.parse.unquote(m.group(1))
    bg = re.search(r'<rect width="16" height="16" fill="(#[0-9a-f]{6})"', svg).group(1)
    cells = [(int(float(x)), int(float(y)), c) for x, y, c in
             re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="\.82" height="\.82" fill="(#[0-9a-f]{6})"', svg)]
    if not cells:
        raise SystemExit("no pixels parsed from the favicon")
    return bg, cells


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def draw(size, bg, cells, pad=0.0):
    """A size x size icon; pad is the fraction of each edge left as background (maskable
    icons keep their art inside the central 80%)."""
    img = Image.new("RGB", (size, size), rgb(bg))
    inner = size * (1 - 2 * pad)
    cell = inner / GRID
    gap = cell * 0.09
    for x, y, colour in cells:
        x0 = size * pad + x * cell + gap
        y0 = size * pad + y * cell + gap
        img.paste(rgb(colour), (round(x0), round(y0), round(x0 + cell - 2 * gap), round(y0 + cell - 2 * gap)))
    return img


def main():
    bg, cells = favicon_pixels()
    web = ROOT / "web" / "icons"
    web.mkdir(exist_ok=True)
    draw(192, bg, cells).save(web / "icon-192.png", optimize=True)
    draw(512, bg, cells).save(web / "icon-512.png", optimize=True)
    draw(512, bg, cells, pad=0.12).save(web / "icon-maskable-512.png", optimize=True)
    draw(180, bg, cells, pad=0.06).save(web / "apple-touch-icon.png", optimize=True)
    desk = ROOT / "desktop" / "src-tauri" / "icons"
    desk.mkdir(parents=True, exist_ok=True)
    draw(1024, bg, cells, pad=0.06).save(desk / "source.png", optimize=True)
    print(f"{len(cells)} pixels; icons written to {web} and {desk}")


if __name__ == "__main__":
    main()
