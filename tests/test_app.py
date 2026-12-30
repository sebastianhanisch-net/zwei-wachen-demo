"""AppTest: jedes Preset, jeder Reiter, jeder Regler an den Rändern, Permalink, PDF-Knopf."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import zwn_constants as C
import zwn_evaluation as ev

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _qp(at, name):
    """Je nach Streamlit-Version Text oder Liste."""
    wert = at.query_params[name]
    return wert[0] if isinstance(wert, list) else wert


def _app(**params) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrik(at, label):
    return next(m for m in at.metric if m.label == label)


def test_startseite_und_beide_reiter():
    at = _app()
    assert [t.label for t in at.tabs] == ["Die Wachen", "Andere Gewinnchancen"]
    assert _metrik(at, "Mit gemeinsamem Los").value == "50,0 %"
    assert _metrik(at, "Jede würfelt für sich").value == "25,0 %"
    assert _metrik(at, "Unterschied in Prozentpunkten").value == "25,0"
    assert _metrik(at, "Spiele mit Lücke").value == "113"
    assert at.expander[-1].label == "📐 Mathematische Formulierung"


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    f = ev.analyse(C.PRESETS[name]["regel"], C.PRESETS[name]["tueren"])
    assert _metrik(at, "Mit gemeinsamem Los").value == ev.prozent(f.mit)
    assert _metrik(at, "Jede würfelt für sich").value == ev.prozent(f.ohne)


@pytest.mark.parametrize("regel", C.REGELN)
@pytest.mark.parametrize("tueren", C.TUEREN)
def test_jede_einstellung_der_wachen(regel, tueren):
    at = _app()
    at.sidebar.radio(key="regel_wahl").set_value(regel)
    at.sidebar.select_slider(key="tueren_wahl").set_value(tueren).run()
    assert not at.exception, [str(e) for e in at.exception]
    f = ev.analyse(regel, tueren)
    assert _metrik(at, "Gegner sagt zuerst, wie oft er welche Tür nimmt").value == ev.prozent(f.mit)


@pytest.mark.parametrize("tueren", C.ZUFALL_TUEREN)
@pytest.mark.parametrize("anteil", [C.ZUFALLSANTEILE[0], C.ZUFALLSANTEILE[-1]])
def test_regler_des_zweiten_reiters_an_den_raendern(tueren, anteil):
    at = _app()
    at.radio(key="zufall_tueren_wahl").set_value(tueren)
    at.select_slider(key="anteil_wahl").set_value(anteil).run()
    assert not at.exception, [str(e) for e in at.exception]
    z = ev.zelle(ev.lade_zufall(), tueren, anteil)
    assert _metrik(at, "Spiele mit Lücke").value == str(z.anzahl["mit"])
    assert _metrik(at, "Offen").value == str(z.anzahl["offen"])


def test_permalink_uebernimmt_und_ignoriert_unbekanntes():
    at = _app(regel="eine", tueren="3", zt="4", w="1.0")
    assert at.sidebar.radio(key="regel_wahl").value == "eine"
    assert at.sidebar.select_slider(key="tueren_wahl").value == 3
    assert at.radio(key="zufall_tueren_wahl").value == 4
    assert at.select_slider(key="anteil_wahl").value == 1.0
    at = _app(regel="keine", tueren="99", zt="x", w="0.3")
    assert at.sidebar.radio(key="regel_wahl").value == C.DEFAULT_REGEL
    assert at.sidebar.select_slider(key="tueren_wahl").value == C.DEFAULT_TUEREN
    assert at.select_slider(key="anteil_wahl").value == C.DEFAULT_ANTEIL


def test_permalink_spiegelt_die_einstellung():
    at = _app()
    at.sidebar.select_slider(key="tueren_wahl").set_value(4).run()
    assert _qp(at, "tueren") == "4" and _qp(at, "regel") == "beide"


def test_pdf_erzeugen_und_verfaellt_beim_aendern():
    at = _app()
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert at.session_state["pdf"][0][:5] == b"%PDF-"
    at.sidebar.select_slider(key="tueren_wahl").set_value(3).run()
    assert not at.exception
    assert at.session_state["pdf"][1] == ("beide", 2)
