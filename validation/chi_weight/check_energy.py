"""The engine's liquid energy against paper_energy.py (MQM Part IV with Lambotte and Chartrand's
modifications, written from the papers without the engine's code), Eqs. 21 and 22 off.

    python validation/chi_weight/check_energy.py

1. Each quadruplet alone, at both chi weights.
2. Random mixtures of the six quadruplets with a single anion pair (no F-O quadruplet), at both
   weights: here the two must agree.
3. Random mixtures over all nine: here they do not, and the difference is exactly linear in the
   quadruplet amounts, sum_k n_k d_k with d_k the difference for one mole of quadruplet k alone:
   the excess, the chi variables and their weight agree, and only the standard energies of
   quadruplets differ (nonzero d_k: Na2/FO and NaSi/FO, those whose cation has a different
   coordination number in its two unary quadruplets). Since the 1 December 2026 fix
   (ENGINE_FINDING.md) the d_k are zero and all nine agree.
4. The weight is visible: with the d_k removed, the engine at one weight against paper_energy at
   the other differs.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "python"), str(HERE)]
import mqmqa  # noqa: E402
from mqmqa import equilibrium as eq  # noqa: E402
import build_case as B  # noqa: E402
import liquid as Lq  # noqa: E402
import paper_energy as P  # noqa: E402

MIXED_ANION = [i for i, q in enumerate(P.QUADS) if q[2] != q[3]]


def engine_G(L, n):
    ne = L.to_engine @ n
    s = ne.sum()
    with Lq._engine_weight(L.w):
        return s * eq.gibbs_per_quad(L.inp, ne / s)


def main():
    db = B.load()
    rng = np.random.default_rng(2011)
    T = 1300.0
    ok = True
    print("1. one mole of each quadruplet at 1300 K, J (engine - paper_energy), both weights:")
    for w in (0.5, 1.0):
        L = Lq.Liquid(T, w, "engine", db)
        row = []
        for k, q in enumerate(P.QUADS):
            n = np.zeros(9)
            n[k] = 1.0
            row.append(f"{P._label(q)} {engine_G(L, n) - P.gibbs(n, T, weight=w, eq21=False, eq22=False):+.3g}")
        print(f"   w={w}: " + ", ".join(row))
    single, full, swapped, cross = 0.0, 0.0, 0.0, np.inf
    for w in (0.5, 1.0):
        for T in (900.0, 1300.0, 1800.0):
            L = Lq.Liquid(T, w, "engine", db)
            one = np.array([engine_G(L, e) - P.gibbs(e, T, weight=w, eq21=False, eq22=False)
                            for e in np.eye(9)])
            print(f"   d_k at {T:.0f} K, w={w}: " + ", ".join(
                f"{P._label(q)} {one[k]:+.4g}" for k, q in enumerate(P.QUADS) if abs(one[k]) > 1e-6))
            for _ in range(40):
                n = rng.dirichlet(np.full(9, 0.7)) * rng.uniform(0.5, 3.0)
                m = n.copy()
                m[MIXED_ANION] = 0.0
                single = max(single, abs(engine_G(L, m) / P.gibbs(m, T, weight=w, eq21=False, eq22=False) - 1))
                theirs = P.gibbs(n, T, weight=w, eq21=False, eq22=False)
                full = max(full, abs(engine_G(L, n) / theirs - 1))
                swapped = max(swapped, abs((engine_G(L, n) - one @ n) / theirs - 1))
                cross = min(cross, abs(engine_G(L, n) - one @ n
                                       - P.gibbs(n, T, weight=1.5 - w, eq21=False, eq22=False)) / abs(theirs))
    print(f"2. no F-O quadruplets, 240 mixtures: worst relative difference {single:.1e}")
    print(f"3. all nine quadruplets: worst relative difference {full:.1e}; after taking off sum_k n_k d_k "
          f"{swapped:.1e}")
    print(f"4. engine at one weight against paper_energy at the other (d_k taken off as in 3): "
          f"smallest relative difference {cross:.1e}")
    ok = single < 1e-12 and swapped < 1e-12 and cross > 1e-8
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
