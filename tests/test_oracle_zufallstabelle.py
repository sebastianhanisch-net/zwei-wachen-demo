"""Gegenprobe der vorgerechneten Tabelle data/zufall.csv: Wert mit Los für jede fünfte Zeile neu per LP, Ordnung der Schranken, Stichproben der Werte ohne Los."""

import numpy as np
import pytest

import zwn_constants as C
import zwn_evaluation as ev

pytest.importorskip("scipy.optimize")

import exakt2  # noqa: E402
import messung  # noqa: E402

ZEILEN = ev.lade_zufall()


def test_die_tabelle_hat_je_zelle_200_spiele():
    assert len(ZEILEN) == 3 * 5 * 200
    for m in C.ZUFALL_TUEREN:
        for w in C.ZUFALLSANTEILE:
            assert [z["instanz"] for z in ZEILEN if z["tueren"] == m and z["w"] == w] == list(range(200))


def test_ohne_los_liegt_nie_ueber_mit_los():
    for z in ZEILEN:
        assert z["ohne_unten"] <= z["ohne_oben"] + 1e-6 <= z["mit_los"] + 2e-6, z


def test_wert_mit_los_jeder_fuenften_zeile_neu_per_lp():
    for z in ZEILEN[::5]:
        u = messung.instanz(z["tueren"], z["instanz"], z["w"])
        assert messung.S.cor_value(u)[0] == pytest.approx(z["mit_los"], abs=2e-6), z


def test_zwei_tueren_exakter_wert_neu():
    for z in ZEILEN:
        if z["tueren"] == 2 and z["instanz"] % 4 == 0:
            v = exakt2.exakt(messung.instanz(2, z["instanz"], z["w"]))[0]
            assert v == pytest.approx(z["ohne_unten"], abs=2e-6), z


def test_drei_und_vier_tueren_stichproben_mit_dem_schrankenverfahren():
    """Je Zelle drei Spiele mit kurzem Suchbaum neu gerechnet (Band 0,001: die Suche darf unter Linux anders verlaufen)."""
    for m in (3, 4):
        for w in C.ZUFALLSANTEILE:
            auswahl = [z for z in ZEILEN if z["tueren"] == m and z["w"] == w and z["knoten"] <= 60][:3]
            assert len(auswahl) == 3, (m, w)
            for z in auswahl:
                _, unten, oben, _ = messung.zeile(m, z["instanz"], w)
                assert unten == pytest.approx(z["ohne_unten"], abs=1e-3), z
                assert z["ohne_unten"] <= oben + 1e-3, z


def test_summenspiele_haben_keine_luecke_auch_bei_anderen_chancen():
    rng = np.random.default_rng(5)
    for _ in range(20):
        f1, f2 = rng.random((2, 2)), rng.random((2, 2))
        u = (f1[:, None, :] + f2[None, :, :]) / 2
        assert exakt2.exakt(u)[0] == pytest.approx(messung.S.cor_value(u)[0], abs=1e-8)


def test_tueren_umnummerieren_aendert_keinen_wert():
    for i in range(10):
        u = messung.instanz(2, i, 1.0)
        v = u[::-1, :, :][:, ::-1, :][:, :, ::-1]
        assert exakt2.exakt(v)[0] == pytest.approx(exakt2.exakt(u)[0], abs=1e-9)
        assert messung.S.cor_value(v)[0] == pytest.approx(messung.S.cor_value(u)[0], abs=1e-9)
