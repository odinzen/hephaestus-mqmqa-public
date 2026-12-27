"""Trace the FetO iso-activity curves of Elliott 1955, Fig. 4, into elliott_1955_fig4.csv.

The page is rendered at 400 dpi and cropped to the figure. The triangle's corners come from
least-squares lines through the two sloping sides and the base. Each solid curve is a connected
set of dark pixels inside the triangle; the label of each piece was assigned by eye on an overlay
(written next to the csv with --overlay) and is fixed in LABEL below, keyed on the piece's size
rank, with the sizes asserted so a different render fails loudly. Points are taken one every 0.02
along each curve, each the centre of the stroke within 0.012 of it.

Run:  python digitize.py [PDF] [--overlay]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
PDF = Path.home() / "Code/juno/literature/oxide-slag/Elliott_1955_JOM7_485_Activities_iron_oxide-silica-lime.pdf"
OUT = HERE / "elliott_1955_fig4.csv"
PAGE, DPI, CROP = 4, 400, (0.10, 0.03, 0.50, 0.37)     # fractions of the page: x0, y0, x1, y1

# piece rank by size -> curve value; pieces 7+9, 8+11, 10+12 and 4+6 are one curve broken at its label
LABEL = {0: .5, 1: .4, 2: .6, 3: .8, 4: .7, 5: .9, 6: .7, 7: .3, 8: .2, 9: .3, 10: .1, 11: .2, 12: .1}
SIZES = [4092, 3851, 3826, 3075, 2615, 2497, 1636, 1239, 1187, 1097, 927, 374, 367]


def render(pdf):
    import fitz
    p = fitz.open(str(pdf))[PAGE]
    r = p.rect
    clip = fitz.Rect(r.x0 + r.width * CROP[0], r.y0 + r.height * CROP[1],
                     r.x0 + r.width * CROP[2], r.y0 + r.height * CROP[3])
    pix = p.get_pixmap(dpi=DPI, clip=clip)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")


def corners(im):
    """(apex SiO2, CaO, FeO) in pixels."""
    ys, xs = np.nonzero(im < 190)

    def side(p0, p1):
        (x0, y0), (x1, y1) = p0, p1
        t = ((xs - x0) * (x1 - x0) + (ys - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)
        band = (ys > 250) & (ys < 880)
        m = band & (np.hypot(xs - x0 - t * (x1 - x0), ys - y0 - t * (y1 - y0)) < 8)
        for _ in range(3):
            c = np.linalg.lstsq(np.c_[ys[m], np.ones(m.sum())], xs[m], rcond=None)[0]   # x = c0 y + c1
            m = band & (np.abs(xs - c[0] * ys - c[1]) < 4)
        return c
    # starting guesses read off the render; the fit moves them by a few pixels
    L, R = side((577, 180), (158, 912)), side((577, 180), (1000, 912))
    yb = float(np.median(ys[(xs > 250) & (xs < 900) & (ys > 900) & (ys < 920)]))
    ya = (R[1] - L[1]) / (L[0] - R[0])
    return (np.array([L[0] * ya + L[1], ya]), np.array([L[0] * yb + L[1], yb]),
            np.array([R[0] * yb + R[1], yb]))


def trace(im):
    A, C, F = corners(im)
    H, W = im.shape
    yy, xx = np.mgrid[0:H, 0:W]
    Ti = np.linalg.inv(np.array([[A[0] - C[0], F[0] - C[0]], [A[1] - C[1], F[1] - C[1]]]))
    dx, dy = xx - C[0], yy - C[1]
    XS = Ti[0, 0] * dx + Ti[0, 1] * dy
    XF = Ti[1, 0] * dx + Ti[1, 1] * dy
    inside = (XS > 0.012) & (XF > 0.012) & (1 - XS - XF > 0.012) & (XS < 0.55)
    dark = ndi.binary_closing((im < 185) & inside, iterations=1)
    lab, n = ndi.label(dark, structure=np.ones((3, 3)))
    sizes = ndi.sum(dark, lab, range(1, n + 1))
    keep = [i + 1 for i in np.argsort(sizes)[::-1] if sizes[i] > 250]
    assert [int(sizes[k - 1]) for k in keep] == SIZES, [int(sizes[k - 1]) for k in keep]
    rows = []
    for j, k in enumerate(keep):
        ys, xs = np.nonzero(lab == k)
        pts = np.c_[XS[ys, xs], XF[ys, xs]]
        picked = []
        for p in pts[np.argsort(pts[:, 1])]:
            if all(np.hypot(*(p - q)) >= 0.02 for q in picked):
                picked.append(p)
        for p in picked:
            c = pts[np.hypot(*(pts - p).T) < 0.012].mean(0)
            rows.append((LABEL[j], round(float(c[0]), 4), round(float(c[1]), 4)))
    return sorted(rows), (A, C, F)


if __name__ == "__main__":
    pdf = next((Path(a) for a in sys.argv[1:] if not a.startswith("--")), PDF)
    im = render(pdf)
    rows, (A, C, F) = trace(np.array(im, float))
    np.savetxt(OUT, np.array(rows), delimiter=",", fmt="%.4f", header="a_FeO,x_SiO2,x_FeO", comments="")
    print(f"{len(rows)} points -> {OUT.name}")
    if "--overlay" in sys.argv:
        rgb = im.convert("RGB")
        d = ImageDraw.Draw(rgb)
        for a, xs, xf in rows:
            x, y = (1 - xs - xf) * C + xf * F + xs * A
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 0, 0))
            d.text((x + 4, y - 12), f"{a:.1f}", fill=(0, 0, 255))
        rgb.save(HERE / "elliott_1955_fig4_overlay.png")
