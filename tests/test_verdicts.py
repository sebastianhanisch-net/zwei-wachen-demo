"""Verdikte als reine Funktionen: Art, Aussage und jede Zahl im Text an handgesetzten Werten."""

import pytest

import zwn_constants as C
import zwn_evaluation as ev


@pytest.mark.parametrize("regel,tueren,teile", [
    ("beide", 2, ["50,0 %", "25,0 %"]),
    ("beide", 3, ["33,3 %", "11,1 %", "66,7 %"]),
    ("eine", 3, ["66,7 %", "61,8 %", "14,6 %"]),
    ("eine", 5, ["40,0 %", "39,0 %", "4,8 %"]),
])
def test_faelle_mit_luecke(regel, tueren, teile):
    art, text = ev.verdict_unterschied(regel, tueren)
    assert art == "warning" and text.startswith("**Jede für sich verliert:**")
    for t in teile:
        assert t in text, (t, text)


@pytest.mark.parametrize("tueren,teil", [(2, "100,0 %"), (4, "50,0 %")])
def test_faelle_ohne_luecke_melden_keinen_vorteil(tueren, teil):
    art, text = ev.verdict_unterschied("eine", tueren)
    assert art == "info" and text.startswith("**Kein Unterschied:**") and teil in text
    for wort in ("verliert", "Vorteil", "besser", "mehr"):
        assert wort not in text


def test_genau_zwei_der_acht_faelle_haben_keine_luecke():
    ohne = [(r, m) for r in C.REGELN for m in C.TUEREN if ev.verdict_unterschied(r, m)[0] == "info"]
    assert ohne == [("eine", 2), ("eine", 4)]


def _zelle(w, ohne, mit, offen, median=0.0):
    return ev.Zelle(3, w, {"ohne": ohne, "mit": mit, "offen": offen}, median, 0.0, {})


def test_verdikt_summenspiele():
    art, text = ev.verdict_zufall(_zelle(0.0, 200, 0, 0))
    assert art == "info" and "200 von 200" in text and "beweisbar" in text


def test_verdikt_mit_luecke_nennt_alle_drei_zahlen():
    art, text = ev.verdict_zufall(_zelle(0.5, 80, 113, 7, 0.0133))
    assert art == "warning" and "113 von 200" in text and "in 80 keine" in text and "7 sind offen" in text and "1,3 Prozentpunkte" in text


def test_verdikt_einzahl_und_ohne_belegte_luecke():
    _, text = ev.verdict_zufall(_zelle(0.5, 199, 0, 1))
    assert "1 ist offen" in text and "Hälfte" not in text


@pytest.mark.parametrize("m", C.ZUFALL_TUEREN)
@pytest.mark.parametrize("w", C.ZUFALLSANTEILE)
def test_jede_zelle_der_tabelle_hat_ein_verdikt_passend_zur_klasse(m, w):
    z = ev.zelle(ev.lade_zufall(), m, w)
    assert z.spiele == 200
    art, _ = ev.verdict_zufall(z)
    assert art == ("info" if w == 0 else "warning")
    if w == 0:
        assert z.anzahl["mit"] == 0 and z.anzahl["ohne"] == 200
    else:
        assert z.anzahl["mit"] > 0
