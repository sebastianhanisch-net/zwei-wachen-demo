"""Kern gegen die Handrechnung (Mini-Instanzen: zwei Türen „beide müssen hin“, drei Türen „eine reicht“) und gegen die Tabelle aller acht Fälle."""

import itertools
import math
from fractions import Fraction as F

import pytest

import zwn_algorithm as A
import zwn_constants as C

T = (math.sqrt(5) - 1) / 2
T5 = (math.sqrt(17) - 1) / 8
ERWARTET = {  # (mit Los, jede für sich)
    ("beide", 2): (1 / 2, 1 / 4),
    ("beide", 3): (1 / 3, 1 / 9),
    ("beide", 4): (1 / 4, 1 / 16),
    ("beide", 5): (1 / 5, 1 / 25),
    ("eine", 2): (1.0, 1.0),
    ("eine", 3): (2 / 3, T),
    ("eine", 4): (1 / 2, 1 / 2),
    ("eine", 5): (2 / 5, T5),
}


def test_hand_beide_zwei_tueren():
    """Mit Los je 1/2 auf beide an Tür 1 bzw. beide an Tür 2: an jeder Tür 1/2. Jede für sich je 1/2: jede der vier Aufstellungen 1/4, je Tür 1/4."""
    los = {(0, 0): F(1, 2), (1, 1): F(1, 2)}
    assert [sum(p for a, p in los.items() if A.gewinnt(a, b, 2)) for b in (0, 1)] == [F(1, 2), F(1, 2)]
    ohne = {a: F(1, 2) * F(1, 2) for a in itertools.product(range(2), repeat=2)}
    assert [sum(p for a, p in ohne.items() if A.gewinnt(a, b, 2)) for b in (0, 1)] == [F(1, 4), F(1, 4)]
    assert A.plan_mit_los("beide", 2) == {(0, 0): 0.5, (1, 1): 0.5}
    assert A.wert(A.plan_ohne_los(A.einzelanteile("beide", 2)), 2, 2) == pytest.approx(0.25)
    assert A.deckung(A.plan_ohne_los(A.einzelanteile("beide", 2)), 2, 2) == pytest.approx({1: 0.5, 0: 0.5})


def test_hand_eine_drei_tueren():
    """Wache 1 nimmt Tür 1 mit t, sonst Tür 3; Wache 2 Tür 2 mit t, sonst Tür 3. Türen 1 und 2: t. Tür 3 bleibt leer mit t·t = 1 − t."""
    assert T == pytest.approx(1 - T * T, abs=1e-15)
    anteile = A.einzelanteile("eine", 3)
    assert anteile[0] == pytest.approx([T, 0, 1 - T]) and anteile[1] == pytest.approx([0, T, 1 - T])
    je = A.je_tuer(A.plan_ohne_los(anteile), 3, 1)
    assert je == pytest.approx([T, T, T])
    los = A.plan_mit_los("eine", 3)
    assert len(los) == 6 and A.je_tuer(los, 3, 1) == pytest.approx([2 / 3] * 3)


@pytest.mark.parametrize("regel,tueren", list(ERWARTET))
def test_alle_acht_faelle(regel, tueren):
    mit, ohne = ERWARTET[(regel, tueren)]
    k = C.BRAUCHT[regel]
    assert A.wert(A.plan_mit_los(regel, tueren), tueren, k) == pytest.approx(mit)
    assert A.wert(A.plan_ohne_los(A.einzelanteile(regel, tueren)), tueren, k) == pytest.approx(ohne)


@pytest.mark.parametrize("regel,tueren", list(ERWARTET))
def test_plaene_sind_wahrscheinlichkeiten_und_jede_tuer_gleich_oft_gedeckt(regel, tueren):
    k = C.BRAUCHT[regel]
    for plan in (A.plan_mit_los(regel, tueren), A.plan_ohne_los(A.einzelanteile(regel, tueren))):
        assert sum(plan.values()) == pytest.approx(1)
        assert all(p >= 0 for p in plan.values())
        je = A.je_tuer(plan, tueren, k)
        assert max(je) - min(je) < 1e-9                                  # jede Tür gleich oft
        assert A.wert(plan, tueren, k) == pytest.approx(A.mittlere_deckung(plan, tueren, k) / tueren)
    for anteile in A.einzelanteile(regel, tueren):
        assert sum(anteile) == pytest.approx(1) and all(-1e-12 <= x <= 1 + 1e-12 for x in anteile)


@pytest.mark.parametrize("q,erwartet", [((0.5, 0.5), 0.5), ((0.7, 0.3), 0.7), ((1.0, 0.0), 1.0)])
def test_gegner_zuerst_hand(q, erwartet):
    assert A.gegner_zuerst(list(q), 2, 2) == pytest.approx(erwartet)


@pytest.mark.parametrize("regel,tueren", list(ERWARTET))
def test_gegner_zuerst_gleichverteilt_ist_der_wert_mit_los(regel, tueren):
    assert A.gegner_zuerst([1 / tueren] * tueren, tueren, C.BRAUCHT[regel]) == pytest.approx(ERWARTET[(regel, tueren)][0])


def test_gegner_zuerst_ist_fuer_keine_angabe_kleiner_als_mit_los():
    """Raster über alle q auf dem Dreieck (drei Türen): nie unter dem Wert mit Los."""
    for regel in C.REGELN:
        mit = ERWARTET[(regel, 3)][0]
        for i in range(21):
            for j in range(21 - i):
                q = [i / 20, j / 20, (20 - i - j) / 20]
                assert A.gegner_zuerst(q, 3, C.BRAUCHT[regel]) >= mit - 1e-9
