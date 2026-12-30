"""Werte mit und ohne gemeinsames Los für Matrixspiele (nur Offline: Messung und Gegenprobe, braucht scipy).

U hat die Form (m,)*n + (K,): Gewinnwahrscheinlichkeit des Teams, letzte Achse = Aktion des Gegners.
`cor_value` ist ein LP über alle gemeinsamen Züge (mit Los). `global_value` sucht den besten Plan ohne Los (unabhängige Würfel) mit Verzweigen
und Schranken: `low` ist ein nachgerechneter Plan (erreichbar), `up` eine obere Schranke aus einer linearen Relaxation.
Kopie des Messkerns, mit dem die Tabelle data/zufall.csv erzeugt wurde."""

import heapq
import itertools
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import linprog, minimize

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zwn_rng import SplitMix64  # noqa: E402

LETTERS = "abcdefg"


def payoff_vector(U, xs):
    """Erwartete Auszahlung je Gegneraktion bei unabhängig gemischten Teammitgliedern."""
    n = len(xs)
    T = U
    for i in range(n):
        T = np.tensordot(xs[i], T, axes=(0, 0))
    return T


def value(U, xs):
    return float(payoff_vector(U, xs).min())


def reply_matrix(U, xs, i):
    """G[a_i, b]: Auszahlung je eigener Aktion des Mitglieds i, die anderen fest."""
    n = len(xs)
    sub = LETTERS[:n] + "z"
    terms = [sub] + [LETTERS[j] for j in range(n) if j != i]
    ops = [U] + [xs[j] for j in range(n) if j != i]
    return np.einsum(",".join(terms) + "->" + LETTERS[i] + "z", *ops)


def maxmin_lp(G):
    """max_x min_b x^T G[:, b]. Gibt (Wert, x, q) zurück; q = Gegnerstrategie aus den Schattenpreisen."""
    m, K = G.shape
    c = np.zeros(m + 1)
    c[-1] = -1.0
    A = np.hstack([-G.T, np.ones((K, 1))])
    Aeq = np.zeros((1, m + 1))
    Aeq[0, :m] = 1.0
    res = linprog(c, A_ub=A, b_ub=np.zeros(K), A_eq=Aeq, b_eq=[1.0],
                  bounds=[(0, None)] * m + [(None, None)], method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    x = np.clip(res.x[:m], 0, None)
    x = x / x.sum()
    q = np.clip(-res.ineqlin.marginals, 0, None)
    q = q / q.sum() if q.sum() > 0 else np.ones(K) / K
    return float(-res.fun), x, q


def cor_value(U):
    """Wert mit gemeinsamem Los (korrelierte Teamstrategie). Rückgabe: Wert, x (flach), Zertifikatslücke."""
    K = U.shape[-1]
    M = U.reshape(-1, K)
    v, x, q = maxmin_lp(M)
    primal = float((x @ M).min())          # untere Schranke, reine Arithmetik
    dual = float((M @ q).max())            # obere Schranke, reine Arithmetik
    return v, x, dual - primal


def random_simplex(rng, m):
    v = np.array([rng.expovariate(1.0) for _ in range(m)])
    return v / v.sum()


def random_start(rng, n, m):
    return [random_simplex(rng, m) for _ in range(n)]


def alternate(U, xs, max_rounds=200, tol=1e-9):
    """Abwechselnde beste Antwort: ein Mitglied löst sein Maxmin-LP, die anderen sind fest."""
    xs = [x.copy() for x in xs]
    cur = value(U, xs)
    for _ in range(max_rounds):
        before = cur
        for i in range(len(xs)):
            _, x, _ = maxmin_lp(reply_matrix(U, xs, i))
            old = xs[i]
            xs[i] = x
            new = value(U, xs)
            if new > cur + 1e-12:
                cur = new
            else:
                xs[i] = old
        if cur - before < tol:
            break
    return cur, xs


def slsqp(U, xs, maxiter=200):
    n = len(xs)
    m = len(xs[0])
    K = U.shape[-1]

    def split(z):
        return [z[i * m:(i + 1) * m] for i in range(n)]

    def cons(z):
        return payoff_vector(U, split(z)) - z[-1]

    def jac(z):
        parts = split(z)
        J = np.zeros((K, n * m + 1))
        for i in range(n):
            J[:, i * m:(i + 1) * m] = reply_matrix(U, parts, i).T
        J[:, -1] = -1
        return J

    eq = []
    for i in range(n):
        row = np.zeros(n * m + 1)
        row[i * m:(i + 1) * m] = 1
        eq.append(row)
    E = np.array(eq)
    z0 = np.concatenate(list(xs) + [[value(U, xs)]])
    lo, hi = float(U.min()) - 1, float(U.max()) + 1
    res = minimize(lambda z: -z[-1], z0, jac=lambda z: np.eye(n * m + 1)[-1] * -1, method="SLSQP",
                   bounds=[(0, 1)] * (n * m) + [(lo, hi)],
                   constraints=[{"type": "ineq", "fun": cons, "jac": jac},
                                {"type": "eq", "fun": lambda z: E @ z - 1, "jac": lambda z: E}],
                   options={"maxiter": maxiter, "ftol": 1e-10})
    out = [np.clip(p, 0, None) for p in split(res.x)]
    out = [p / p.sum() if p.sum() > 0 else np.ones(m) / m for p in out]
    return value(U, out), out


class Relaxation:
    """Variablen w (gemeinsame Verteilung) und t. Verzweigt wird über die Boxen der ersten n-1 Mitglieder."""

    def __init__(self, U, symmetric=False, place_symmetric=False):
        self.U = U
        self.n = U.ndim - 1
        self.m = U.shape[0]
        self.K = U.shape[-1]
        N = self.m ** self.n
        self.N = N
        idx = np.array(list(itertools.product(range(self.m), repeat=self.n)))
        self.idx = idx
        self.S = []
        for i in range(self.n):
            others = [j for j in range(self.n) if j != i]
            eq = np.ones((N, N), dtype=bool)
            for j in others:
                eq &= idx[:, j][:, None] == idx[:, j][None, :]
            self.S.append(eq.astype(float))
        self.S2 = {}
        for i, j in itertools.combinations(range(self.n - 1), 2):
            others = [h for h in range(self.n) if h not in (i, j)]
            eq = np.ones((N, N), dtype=bool)
            for h in others:
                eq &= idx[:, h][:, None] == idx[:, h][None, :]
            self.S2[(i, j)] = eq.astype(float)
        M = U.reshape(N, self.K)
        self.base = np.hstack([-M.T, np.ones((self.K, 1))])
        # Symmetriebrechung (nur für Spiele, die unter Vertauschen der Mitglieder bzw. der Orte gleich bleiben):
        # Mitglieder nach ihrem größten Anteil ordnen, danach die Orte so, dass x_1 absteigend ist.
        self.sym_rows = None
        rows = []
        if symmetric:
            for i in range(self.n - 1):
                r = np.zeros(N + 1)
                r[:N] += (idx[:, i + 1] == 0).astype(float) - (idx[:, i] == 0).astype(float)
                rows.append(r)
        if place_symmetric:
            for a in range(self.m - 1):
                r = np.zeros(N + 1)
                r[:N] += (idx[:, 0] == a + 1).astype(float) - (idx[:, 0] == a).astype(float)
                rows.append(r)
        if rows:
            self.sym_rows = np.array(rows)
        self.c = np.zeros(N + 1)
        self.c[-1] = -1
        self.Aeq = np.ones((1, N + 1))
        self.Aeq[0, -1] = 0

    def solve(self, lo, hi):
        N = self.N
        I = np.eye(N)
        blocks = []
        L, H = [], []
        for i in range(self.n - 1):
            l = lo[i][self.idx[:, i]]
            u = hi[i][self.idx[:, i]]
            L.append(l)
            H.append(u)
            blocks.append(l[:, None] * self.S[i] - I)
            blocks.append(I - u[:, None] * self.S[i])
        for (i, j), S2 in self.S2.items():
            Si, Sj = self.S[i], self.S[j]
            li, ui, lj, uj = L[i][:, None], H[i][:, None], L[j][:, None], H[j][:, None]
            blocks.append(-(I - li * Si - lj * Sj + li * lj * S2))
            blocks.append(-(I - ui * Si - uj * Sj + ui * uj * S2))
            blocks.append(-(-I + uj * Sj + li * Si - li * uj * S2))
            blocks.append(-(-I + ui * Si + lj * Sj - ui * lj * S2))
        A = np.vstack(blocks)
        A = np.hstack([A, np.zeros((A.shape[0], 1))])
        A = np.vstack([self.base, A] + ([self.sym_rows] if self.sym_rows is not None else []))
        res = linprog(self.c, A_ub=A, b_ub=np.zeros(A.shape[0]), A_eq=self.Aeq, b_eq=[1.0],
                      bounds=[(0, 1)] * N + [(None, None)], method="highs")
        if res.status == 2:
            return None
        if res.status != 0:
            raise RuntimeError(res.message)
        return float(-res.fun), res.x[:N]


def tighten(lo, hi):
    lo, hi = lo.copy(), hi.copy()
    for _ in range(2):
        lo = np.maximum(lo, 1 - (hi.sum() - hi))
        hi = np.minimum(hi, 1 - (lo.sum() - lo))
    if lo.sum() > 1 + 1e-12 or hi.sum() < 1 - 1e-12 or np.any(lo > hi + 1e-12):
        return None
    return lo, np.maximum(hi, lo)


def global_value(U, tol=1e-4, max_nodes=20000, max_seconds=60.0, symmetric=False, starts=6, seed=12345, vcor=None,
                 place_symmetric=False):
    """Wert ohne gemeinsamen Zufall: untere Schranke (Punkt, nachgerechnet) und obere Schranke (Relaxation)."""
    t0 = time.perf_counter()
    n = U.ndim - 1
    m = U.shape[0]
    if vcor is None:
        vcor = cor_value(U)[0]
    rng = SplitMix64(seed)
    best = -np.inf
    best_xs = None
    for s in range(starts + 1):
        xs = [np.ones(m) / m for _ in range(n)] if s == 0 else random_start(rng, n, m)
        for method in (slsqp, alternate):
            v, out = method(U, xs)
            if v > best:
                best, best_xs = v, out
    if vcor - best <= tol:
        return dict(low=best, up=vcor, nodes=0, seconds=time.perf_counter() - t0, xs=best_xs, done=True)
    R = Relaxation(U, symmetric, place_symmetric)
    lo0 = [np.zeros(m) for _ in range(n - 1)]
    hi0 = [np.ones(m) for _ in range(n - 1)]
    out = R.solve(lo0, hi0)
    nodes = 1
    counter = itertools.count()
    heap = [(-min(out[0], vcor), next(counter), lo0, hi0, out[1])]
    while heap:
        up = -heap[0][0]
        if up <= best + tol:
            return dict(low=best, up=max(up, best), nodes=nodes, seconds=time.perf_counter() - t0, xs=best_xs, done=True)
        if nodes >= max_nodes or time.perf_counter() - t0 > max_seconds:
            return dict(low=best, up=up, nodes=nodes, seconds=time.perf_counter() - t0, xs=best_xs, done=False)
        _, _, lo, hi, w = heapq.heappop(heap)
        W = w.reshape((m,) * n)
        x = [W.sum(axis=tuple(j for j in range(n) if j != i)) for i in range(n - 1)]
        # Verzweigungsvariable: größte Verletzung der Produktbedingung
        score, pick = -1.0, None
        for i in range(n - 1):
            Wi = np.moveaxis(W, i, 0).reshape(m, -1)
            viol = np.abs(Wi - np.outer(x[i], Wi.sum(axis=0))).sum(axis=1)
            width = hi[i] - lo[i]
            s = viol + 1e-6 * width
            s[width < 1e-7] = -1
            a = int(np.argmax(s))
            if s[a] > score:
                score, pick = s[a], (i, a)
        i, a = pick
        width = hi[i][a] - lo[i][a]
        cut = min(max(x[i][a], lo[i][a] + 0.2 * width), hi[i][a] - 0.2 * width)
        for side in (0, 1):
            lo2 = [v.copy() for v in lo]
            hi2 = [v.copy() for v in hi]
            if side == 0:
                hi2[i][a] = cut
            else:
                lo2[i][a] = cut
            t = tighten(lo2[i], hi2[i])
            if t is None:
                continue
            lo2[i], hi2[i] = t
            out = R.solve(lo2, hi2)
            nodes += 1
            if out is None:
                continue
            u_node = min(out[0], vcor, up)
            if u_node <= best + tol:
                continue
            # Kandidat: erste n-1 Mitglieder aus der Relaxation, letztes per LP
            W2 = out[1].reshape((m,) * n)
            xs = [np.clip(W2.sum(axis=tuple(j for j in range(n) if j != h)), 0, None) for h in range(n)]
            xs = [p / p.sum() for p in xs]
            _, last, _ = maxmin_lp(reply_matrix(U, xs, n - 1))
            xs[n - 1] = last
            v = value(U, xs)
            if v > best + 1e-7:
                v2, xs2 = alternate(U, xs, max_rounds=20)
                v3, xs3 = slsqp(U, xs2, maxiter=60)
                best, best_xs = (v3, xs3) if v3 > v2 else (v2, xs2)
            heapq.heappush(heap, (-u_node, next(counter), lo2, hi2, out[1]))
    return dict(low=best, up=best + tol, nodes=nodes, seconds=time.perf_counter() - t0, xs=best_xs, done=True)


def seed_for(*parts):
    """Fester Seed aus den Zellparametern (ohne Pythons hash)."""
    h = 1469598103934665603
    for ch in "|".join(str(p) for p in parts):
        h = ((h ^ ord(ch)) * 1099511628211) & ((1 << 64) - 1)
    return h
