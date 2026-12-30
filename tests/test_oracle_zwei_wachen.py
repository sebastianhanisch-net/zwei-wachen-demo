"""Anderer Rechenweg für die Werte der Wachen: LP über alle gemeinsamen Züge (scipy), ein zweites LP für „Gegner zuerst“ und ein Vollraster der Einzelanteile."""

import itertools

import numpy as np
import pytest

import zwn_algorithm as A
import zwn_constants as C

scipy_optimize = pytest.importorskip("scipy.optimize")

FAELLE = [(r, m) for r in C.REGELN for m in C.TUEREN]


def _spiel(tueren, braucht):
    u = np.zeros((tueren, tueren, tueren))
    for a1, a2, b in itertools.product(range(tueren), repeat=3):
        u[a1, a2, b] = 1.0 if (a1 == b) + (a2 == b) >= braucht else 0.0
    return u


def _lp_mit_los(u):
    """max v mit v <= Σ_a x_a u(a, b) für alle b."""
    m = u.reshape(-1, u.shape[-1])
    n, k = m.shape
    c = np.zeros(n + 1)
    c[-1] = -1
    a_ub = np.hstack([-m.T, np.ones((k, 1))])
    a_eq = np.ones((1, n + 1))
    a_eq[0, -1] = 0
    r = scipy_optimize.linprog(c, A_ub=a_ub, b_ub=np.zeros(k), A_eq=a_eq, b_eq=[1], bounds=[(0, None)] * n + [(None, None)], method="highs")
    assert r.status == 0
    return -r.fun


def _lp_gegner_zuerst(u):
    """min w mit w >= Σ_b q_b u(a, b) für jede feste Aufstellung a."""
    m = u.reshape(-1, u.shape[-1])
    n, k = m.shape
    c = np.zeros(k + 1)
    c[-1] = 1
    a_ub = np.hstack([m, -np.ones((n, 1))])
    a_eq = np.ones((1, k + 1))
    a_eq[0, -1] = 0
    r = scipy_optimize.linprog(c, A_ub=a_ub, b_ub=np.zeros(n), A_eq=a_eq, b_eq=[1], bounds=[(0, None)] * k + [(None, None)], method="highs")
    assert r.status == 0
    return r.fun


@pytest.mark.parametrize("regel,tueren", FAELLE)
def test_fester_plan_mit_los_ist_optimal(regel, tueren):
    u = _spiel(tueren, C.BRAUCHT[regel])
    lp = _lp_mit_los(u)
    assert A.wert(A.plan_mit_los(regel, tueren), tueren, C.BRAUCHT[regel]) == pytest.approx(lp, abs=1e-8)
    assert _lp_gegner_zuerst(u) == pytest.approx(lp, abs=1e-8)
    assert A.gegner_zuerst([1 / tueren] * tueren, tueren, C.BRAUCHT[regel]) == pytest.approx(lp, abs=1e-8)


def test_gegner_zuerst_gleich_mit_los_bei_zufaelligen_spielen():
    """Die Gleichheit gilt für jedes Spiel „Team als eine Person gegen Gegner“, nicht nur für die Wachen."""
    rng = np.random.default_rng(1)
    for _ in range(40):
        u = rng.random((3, 3, 4))
        assert _lp_mit_los(u) == pytest.approx(_lp_gegner_zuerst(u), abs=1e-8)


def _raster(tueren, schritte):
    """Alle Verteilungen auf dem Raster mit Schritt 1/schritte."""
    pts = [p for p in itertools.product(range(schritte + 1), repeat=tueren - 1) if sum(p) <= schritte]
    return np.array([list(p) + [schritte - sum(p)] for p in pts]) / schritte


@pytest.mark.parametrize("regel,tueren", [(r, m) for r in C.REGELN for m in (2, 3)])
def test_vollraster_ueber_die_einzelanteile_findet_nie_mehr_als_der_plan(regel, tueren):
    k = C.BRAUCHT[regel]
    plan = A.wert(A.plan_ohne_los(A.einzelanteile(regel, tueren)), tueren, k)
    x = _raster(tueren, 100 if tueren == 2 else 40)
    u = _spiel(tueren, k)
    werte = np.einsum("pi,qj,ijb->pqb", x, x, u).min(axis=2)
    assert werte.max() <= plan + 1e-9
    assert werte.max() >= plan - 0.01
