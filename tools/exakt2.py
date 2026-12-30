"""Exakter Wert ohne gemeinsames Los für zwei Wachen und zwei Türen (nur numpy, kein Löser): alle Kandidatenpunkte werden aufgezählt.

U hat die Form (2, 2, K). p = Wahrscheinlichkeit, dass Wache 1 Tür 1 nimmt, q = dasselbe für Wache 2.
f_b(p, q) = c0 + c1 p + c2 q + c3 pq; der Plan (p, q) ist min_b f_b(p, q) wert."""

import numpy as np


def koeffizienten(U):
    u00, u01, u10, u11 = U[0, 0], U[0, 1], U[1, 0], U[1, 1]
    return np.stack([u11, u01 - u11, u10 - u11, u00 - u01 - u10 + u11], axis=1)   # (K, 4)


def wert(C, p, q):
    """min_b f_b(p, q); p und q dürfen Felder sein."""
    p = np.asarray(p, dtype=float)[..., None]
    q = np.asarray(q, dtype=float)[..., None]
    return (C[:, 0] + C[:, 1] * p + C[:, 2] * q + C[:, 3] * p * q).min(axis=-1)


def _quad(A, B, C):
    if abs(A) < 1e-14:
        return [] if abs(B) < 1e-14 else [-C / B]
    D = B * B - 4 * A * C
    if D < -1e-14:
        return []
    r = np.sqrt(max(D, 0.0))
    return [(-B + r) / (2 * A), (-B - r) / (2 * A)]


def kandidaten(C):
    """Alle Punkte, an denen das Maximum von min_b f_b liegen kann."""
    K = len(C)
    pts = [(0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0)]
    # Ränder: eine Wache rein, die andere frei -> Schnittpunkte zweier Geraden
    for fest in (0.0, 1.0):
        for a in range(K):
            for b in range(a + 1, K):
                d = C[a] - C[b]
                s, t = d[0] + d[1] * fest, d[2] + d[3] * fest          # p fest: s + t q
                if abs(t) > 1e-14:
                    pts.append((fest, -s / t))
                s, t = d[0] + d[2] * fest, d[1] + d[3] * fest          # q fest: s + t p
                if abs(t) > 1e-14:
                    pts.append((-s / t, fest))
    # Innen, zwei Züge gleich schlecht: f_a = f_b und Gradienten parallel (letzteres ist eine Gerade)
    for a in range(K):
        for b in range(K):
            if a == b:
                continue
            a0, a1, a2, a3 = C[a]
            d0, d1, d2, d3 = C[a] - C[b]
            al, be, ga = a1 * d2 - a2 * d1, a1 * d3 - a3 * d1, a3 * d2 - a2 * d3
            if abs(ga) > 1e-14:
                for p in _quad(-d3 * be, ga * d1 - d2 * be - d3 * al, ga * d0 - d2 * al):
                    pts.append((p, -(al + be * p) / ga))
            elif abs(be) > 1e-14:
                p = -al / be
                nen = d2 + d3 * p
                if abs(nen) > 1e-14:
                    pts.append((p, -(d0 + d1 * p) / nen))
    # Innen, drei Züge gleich schlecht: zwei bilineare Gleichungen
    for a in range(K):
        for b in range(a + 1, K):
            for c in range(b + 1, K):
                d0, d1, d2, d3 = C[a] - C[b]
                e0, e1, e2, e3 = C[a] - C[c]
                for p in _quad(e1 * d3 - e3 * d1, e0 * d3 + e1 * d2 - e2 * d1 - e3 * d0, e0 * d2 - e2 * d0):
                    nen = d2 + d3 * p
                    if abs(nen) > 1e-12:
                        pts.append((p, -(d0 + d1 * p) / nen))
                    else:
                        nen2 = e2 + e3 * p
                        if abs(nen2) > 1e-12:
                            pts.append((p, -(e0 + e1 * p) / nen2))
    P = np.array(pts, dtype=float)
    ok = np.all((P > -1e-9) & (P < 1 + 1e-9), axis=1)
    return np.clip(P[ok], 0.0, 1.0)


def exakt(U):
    """(höchster Wert ohne Los, p, q). Gleichstand: kleinstes p, dann kleinstes q (auf 9 Stellen)."""
    C = koeffizienten(U)
    P = kandidaten(C)
    v = wert(C, P[:, 0], P[:, 1])
    best = float(v.max())
    top = P[v > best - 1e-10]
    i = np.lexsort((np.round(top[:, 1], 9), np.round(top[:, 0], 9)))[0]
    return best, float(top[i, 0]), float(top[i, 1])
