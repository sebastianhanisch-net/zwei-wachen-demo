"""Randfälle: zwei Türen (kleinster Fall), Plätze mit Wahrscheinlichkeit 0, Gleichstände, Grenzen inklusive."""

import pytest

import zwn_algorithm as A
import zwn_constants as C
import zwn_evaluation as ev


def test_zwei_tueren_sind_der_kleinste_fall():
    """Bei „eine reicht“ und zwei Türen stehen die Wachen an verschiedenen Türen: Wert 1, keine Division durch null, keine Lücke."""
    f = ev.analyse("eine", 2)
    assert f.mit == pytest.approx(1) and f.ohne == pytest.approx(1) and f.luecke == pytest.approx(0)
    assert f.deckung_ohne == pytest.approx({2: 1.0})


def test_plan_enthaelt_keine_aufstellungen_mit_wahrscheinlichkeit_null():
    plan = A.plan_ohne_los(A.einzelanteile("eine", 2))
    assert plan == {(0, 1): 1.0}


def test_meiste_tueren_ist_hoechstens_die_zahl_der_tueren():
    assert A.meiste_tueren(2, 1) == 2 and A.meiste_tueren(5, 1) == 2 and A.meiste_tueren(5, 2) == 1
    assert A.meiste_tueren(1, 1) == 1


def test_beide_brauchen_genau_zwei_und_eine_reicht_ab_einer():
    assert A.gewinnt((0, 0), 0, 2) and not A.gewinnt((0, 1), 0, 2)
    assert A.gewinnt((0, 1), 1, 1) and not A.gewinnt((0, 0), 1, 1)


def test_klassen_grenzen_der_zufallsspiele_sind_wie_dokumentiert():
    """Lücke gilt erst echt über 0,001; bis einschließlich 0,001 heißt „ohne“."""
    zeile = lambda unten, oben: {"mit_los": 0.5, "ohne_unten": unten, "ohne_oben": oben}
    assert ev.klasse(zeile(0.4985, 0.4985)) == "mit"
    assert ev.klasse(zeile(0.4995, 0.4995)) == "ohne"
    assert ev.klasse(zeile(0.4980, 0.4999)) == "offen"
    assert ev.abstand(zeile(0.5000001, 0.5)) == 0.0


def test_histogramm_zaehlt_alle_und_der_obere_rand_bleibt_drin():
    anzahl = ev.histogramm([0.0, 0.0049, 0.005, 0.1462, 0.15, 0.2])
    assert sum(anzahl) == 6 and anzahl[0] == 2 and anzahl[1] == 1 and anzahl[-1] == 3 and len(anzahl) == 30


@pytest.mark.parametrize("tueren", C.TUEREN)
@pytest.mark.parametrize("regel", C.REGELN)
def test_jeder_reglerwert_liefert_einen_gueltigen_fall(regel, tueren):
    f = ev.analyse(regel, tueren)
    assert 0 <= f.ohne <= f.mit <= 1 + 1e-12
    assert sum(f.deckung_ohne.values()) == pytest.approx(1) and sum(f.deckung_los.values()) == pytest.approx(1)
    assert all(n <= f.meiste for n in f.deckung_ohne)
