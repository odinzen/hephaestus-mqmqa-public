"""Read the SiO2-free points of Taniguchi, Morita & Sano 1997 (ISIJ Int. 37, 956), Fig. 4, into taniguchi_1997.csv.

Fig. 4 (p. 958) plots a(FeO) against N(FeO) at 1673 K; the filled circles are the 48.2 CaO, 51.8 Al2O3
mass% melt. The page is rendered at 600 dpi, the frame's four sides and the tick marks are located
in the scan (it is turned about 0.7 degrees), an affine map is fitted to them, and each filled circle
is the centroid of a blob that survives an erosion removing lines and open markers. Circles are told
from the filled triangles by size. Table 5, sample 401 (no CaF2), is written beside them as printed.

Run:  python digitize.py PATH_TO_PAPER.pdf   (needs PyMuPDF, Pillow, scipy)
"""
import sys
from pathlib import Path

import fitz
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE / "taniguchi_1997.csv"
PAGE, CLIP, DPI = 2, (296.0, 50.16, 592.0, 275.88), 600


def _image(pdf):
    pm = fitz.open(pdf)[PAGE].get_pixmap(dpi=DPI, clip=fitz.Rect(*CLIP))
    img = Image.frombytes("RGB", (pm.width, pm.height), pm.samples).convert("L")
    return np.array(img) < 128


def _line(im, at, across, vertical):
    """Pixel position of the darkest line within 25 px of `at`, in a 30 px band around `across`."""
    if vertical:
        band = im[across - 15:across + 15, at - 25:at + 25].sum(0)
    else:
        band = im[at - 25:at + 25, across - 15:across + 15].sum(1)
    return at - 25 + int(np.argmax(band))


def calibration(im):
    """Affine map pixel -> (N_FeO, a_FeO) from the frame corners and the ticks."""
    def side(at, a1, a2, vertical):
        p1, p2 = _line(im, at, a1, vertical), _line(im, at, a2, vertical)
        return lambda u: p1 + (p2 - p1) * (u - a1) / (a2 - a1)
    left, right = side(668, 700, 1500, True), side(1841, 700, 1500, True)
    bot, top = side(1568, 760, 1750, False), side(622, 760, 1750, False)

    def meet(fx, fy):
        x = 0.0
        for _ in range(50):
            x = fx(fy(x))
        return x, fy(x)
    pts = [(meet(left, bot), (0, 0)), (meet(right, bot), (0.08, 0)),
           (meet(left, top), (0, 0.2)), (meet(right, top), (0.08, 0.2))]
    for x0, v in ((960, 0.02), (1250, 0.04), (1545, 0.06)):
        xt = _line(im, x0, 1545, True)
        pts.append(((xt, bot(xt)), (v, 0)))
    for x0, v in ((690, 0.0), (1820, 0.08)):
        yt = _line(im, 1092, x0, False)
        pts.append((((left if v == 0 else right)(yt), yt), (v, 0.1)))
    A = np.array([[px, py, 1.0] for (px, py), _ in pts])
    B = np.array([d for _, d in pts], float)
    M = np.linalg.lstsq(A, B, rcond=None)[0]
    return M, float(np.abs(A @ M - B).max())


def filled_circles(im):
    lab, n = ndimage.label(ndimage.binary_erosion(im, iterations=6))
    out = []
    for i in range(1, n + 1):
        blob = lab == i
        cy, cx = ndimage.center_of_mass(blob)
        if blob.sum() > 1000 and 740 < cy < 1580 and 666 < cx < 1850:   # inside the frame; triangles are < 900
            out.append((cx, cy))
    return sorted(out)


def main(pdf):
    im = _image(pdf)
    M, err = calibration(im)
    lines = ["# Taniguchi, Morita, Sano, ISIJ Int. 37 (1997) 956-961, doi:10.2355/isijinternational.37.956.",
             "# CaO-Al2O3-FeO melts equilibrated with Cu-Fe alloy under CO-CO2; gamma_FeO against stoichiometric",
             "# liquid FeO through the paper's Eq. (10). fig4 rows: Fig. 4 (p. 958), filled circles, base 48.2 CaO",
             "# 51.8 Al2O3 mass%, N_FeO on CaO + Al2O3 + FeO molecules, digitized by digitize.py",
             f"# (calibration residual {err:.5f}). table5 row: Table 5 (p. 959) sample 401, CaF2 0, as printed.",
             "where,T_K,CaO_mass,Al2O3_mass,TFe_mass,N_FeO,a_FeO,gamma_FeO"]
    for cx, cy in filled_circles(im):
        n, a = np.array([cx, cy, 1.0]) @ M
        lines.append(f"fig4,1673,48.2,51.8,,{n:.4f},{a:.4f},")
    lines.append("table5_401,1723,39.9,59.6,0.435,,,1.75")
    OUT.write_text("\n".join(lines) + "\n", encoding="ascii")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
