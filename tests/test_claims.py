"""Jede Zahl aus README, App-Texten und Hilfetexten wird hier nachgerechnet."""

import math
import re
import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import zwn_algorithm as A
import zwn_constants as C
import zwn_evaluation as ev

WURZEL = Path(__file__).resolve().parent.parent
README = (WURZEL / "README.md").read_text(encoding="utf-8")
APP = (WURZEL / "app.py").read_text(encoding="utf-8")
ZEILEN = ev.lade_zufall()


def _zeile(*zellen):
    return "| " + " | ".join(zellen) + " |"


@pytest.mark.parametrize("m", C.TUEREN)
def test_tabelle_der_wachen(m):
    b, e = ev.analyse("beide", m), ev.analyse("eine", m)
    assert _zeile(str(m), ev.prozent(b.mit), ev.prozent(b.ohne), ev.prozent(e.mit), ev.prozent(e.ohne)) in README


@pytest.mark.parametrize("m", C.TUEREN)
def test_tabelle_der_aufstellungen_mit_weniger_tueren(m):
    teile = [ev.prozent(sum(p for n, p in f.deckung_ohne.items() if n < f.meiste)) for f in (ev.analyse(r, m) for r in ("beide", "eine"))]
    assert _zeile(str(m), *teile) in README


def test_kernbotschaft_sechs_von_acht_und_die_beiden_ausnahmen():
    mit_luecke = [(r, m) for r in C.REGELN for m in C.TUEREN if ev.analyse(r, m).luecke > C.GLEICHAUF]
    assert len(mit_luecke) == 6 and ("eine", 2) not in mit_luecke and ("eine", 4) not in mit_luecke
    assert "in 6 der 8 Fälle" in README and "mit 2 und mit 4 Türen fehlt nichts" in README
    for r, m in mit_luecke:                     # genau dort kommen mit eigenen Würfeln auch Aufstellungen mit weniger gedeckten Türen vor
        f = ev.analyse(r, m)
        assert any(n < f.meiste for n in f.deckung_ohne)
        assert set(f.deckung_los) == {f.meiste}
    b, e = ev.analyse("beide", 2), ev.analyse("eine", 3)
    assert (ev.prozent(b.ohne), ev.prozent(b.mit), ev.prozent(e.ohne), ev.prozent(e.mit)) == ("25,0 %", "50,0 %", "61,8 %", "66,7 %")
    assert "(zwei Türen, beide müssen hin: 25,0 % statt 50,0 %; drei Türen, eine reicht: 61,8 % statt 66,7 %)" in README


def test_die_haelfte_der_faelle_bei_beide_und_zwei_tueren_faengt_nie():
    f = ev.analyse("beide", 2)
    assert f.deckung_ohne[0] == pytest.approx(0.5) and "in 50 % der Fälle an verschiedenen Türen" in README


def test_goldener_schnitt_und_fuenf_tueren():
    assert A.GOLD == pytest.approx((math.sqrt(5) - 1) / 2) and ev.prozent(A.GOLD) == "61,8 %"
    assert A.FUENF == pytest.approx((math.sqrt(17) - 1) / 8) and ev.prozent(A.FUENF) == "39,0 %"
    assert ev.prozent(C.SCHRANKE_EINE_5, 2) == "39,05 %" and "39,05 %" in README
    assert C.SCHRANKE_EINE_5 - A.FUENF < 1.1e-4


def test_die_obere_schranke_fuer_fuenf_tueren_und_drei_tueren_mit_dem_schrankenverfahren():
    pytest.importorskip("scipy.optimize")
    import schranke as S

    for m, plan, grenze in ((3, A.GOLD, 0.618134), (5, A.FUENF, C.SCHRANKE_EINE_5)):
        u = S.np.zeros((m, m, m))
        for a1 in range(m):
            for a2 in range(m):
                for b in range(m):
                    u[a1, a2, b] = 1.0 if (a1 == b or a2 == b) else 0.0
        r = S.global_value(u, tol=1e-4, max_nodes=30000, max_seconds=60, symmetric=True, place_symmetric=True)
        assert r["low"] <= plan + 1e-4                       # nichts Besseres gefunden
        assert plan <= r["up"] + 1e-9 and r["up"] <= grenze + 2e-6     # und die obere Schranke ist nicht schlechter als genannt


def test_zufallstabelle_im_readme_stimmt_mit_den_daten():
    for w in C.ZUFALLSANTEILE:
        zellen = []
        for m in C.ZUFALL_TUEREN:
            z = ev.zelle(ZEILEN, m, w)
            if w == 0:
                assert z.anzahl == {"ohne": 200, "mit": 0, "offen": 0}
                zellen.append("0")
                continue
            text = f"{z.anzahl['mit']} ({ev.komma(100 * z.median_belegt, 1)} / {ev.komma(100 * z.groesste, 1)})"
            if z.anzahl["offen"]:
                text += f", {z.anzahl['offen']} offen"
            zellen.append(text)
        assert _zeile(ev.prozent(w, 0), *zellen) in README, (w, zellen)


def test_zahlen_unter_der_zufallstabelle():
    assert len(ZEILEN) == 3000 and "3000 Spiele" in README and "600 Spiele" in README
    je = {m: [ev.zelle(ZEILEN, m, w) for w in C.ZUFALLSANTEILE[1:]] for m in C.ZUFALL_TUEREN}
    assert (min(z.anzahl["mit"] for z in je[2]), max(z.anzahl["mit"] for z in je[2])) == (20, 35)
    assert (min(z.anzahl["mit"] for z in je[4]), max(z.anzahl["mit"] for z in je[4])) == (134, 176)
    assert "20 bis 35 von 200" in README and "134 bis 176" in README
    for m in C.ZUFALL_TUEREN:                       # Anzahl wächst mit dem Zufallsanteil
        anzahlen = [z.anzahl["mit"] for z in je[m]]
        assert anzahlen == sorted(anzahlen)
    mediane = [100 * z.median_belegt for zs in je.values() for z in zs]
    assert (ev.komma(min(mediane), 1), ev.komma(max(mediane), 1)) == ("0,9", "2,9") and "zwischen 0,9 und 2,9 Prozentpunkten" in README
    assert ev.zelle(ZEILEN, 3, 1.0).anzahl["mit"] == 132 and "132 von 200" in README
    assert ev.zelle(ZEILEN, 2, 1.0).anzahl["offen"] == 0 and all(z.anzahl["offen"] == 0 for z in je[2])


def test_m_fache_schranke_gilt_in_der_tabelle():
    """„Wert mit Los höchstens das m-Fache des Werts ohne Los“: in allen Zufallsspielen der Tabelle; erreicht bei „beide müssen hin“."""
    for z in ZEILEN:
        assert z["mit_los"] <= z["tueren"] * z["ohne_unten"] + 2e-6, z
    for m in C.TUEREN:
        f = ev.analyse("beide", m)
        assert f.mit / f.ohne == pytest.approx(m)


def test_gegner_zuerst_in_allen_acht_faellen_gleich_mit_los_und_tuer_verraten_gewinnt_immer():
    for r in C.REGELN:
        for m in C.TUEREN:
            f = ev.analyse(r, m)
            assert f.gegner_zuerst == pytest.approx(f.mit)
            for b in range(m):                                # Tür verraten: beide gehen hin
                assert A.gewinnt((b, b), b, C.BRAUCHT[r])


def test_zahlen_der_app_stehen_im_code_und_stimmen():
    assert "je 200 Spiele" in APP and C.ZUFALLSSPIELE_JE_ZELLE == 200
    assert C.LUECKE_AB == 1e-3 and "0,1 Prozentpunkte" in APP
    assert "bei 100 % ist jede Kombination völlig zufällig" in APP and C.ZUFALLSANTEILE[-1] == 1.0 and C.ZUFALLSANTEILE[0] == 0.0
    assert "0,618" in APP and "0,618" in README


def test_die_texte_der_app_nennen_die_gerechneten_werte():
    at = AppTest.from_file(str(WURZEL / "app.py"), default_timeout=300)
    at.run()
    at.sidebar.radio(key="regel_wahl").set_value("eine")
    at.sidebar.select_slider(key="tueren_wahl").set_value(5).run()
    assert not at.exception
    texte = " ".join(c.value for c in at.caption)
    assert "39,05 %" in texte and "mit Los 2,000 / 5 = 40,0 %" in texte and "jede für sich 1,952 / 5 = 39,0 %" in texte


def test_keine_offenen_stellen_und_keine_inneren_woerter_in_den_sichtbaren_texten():
    for text in (README, APP, *C.PRESET_HELP.values()):
        assert "TODO" not in text and not re.search(r"\bStück\b|\bPhase 0\b|\bE1-\d\b", text)


def test_readme_testzahl_stimmt_mit_der_sammlung():
    lauf = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"], cwd=WURZEL,
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    anzahl = int(re.search(r"(\d+) tests collected", lauf.stdout).group(1))
    assert f"Zusammen {anzahl} Tests" in README
