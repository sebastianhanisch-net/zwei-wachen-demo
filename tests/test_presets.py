"""Presets: vollständig, gültig, das erste entspricht den Standardwerten; der Hilfetext nennt die wirklich gerechneten Zahlen."""

import zwn_constants as C
import zwn_evaluation as ev
import zwn_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name


def test_preset_werte_sind_gueltig():
    for preset in C.PRESETS.values():
        for key, wert in preset.items():
            assert wert in P.SETTING_SPECS[P.PRESET_KEYS[key]].wahl


def test_das_erste_preset_ist_die_standardeinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert erstes == {"regel": C.DEFAULT_REGEL, "tueren": C.DEFAULT_TUEREN}


def test_setting_specs_decken_jeden_preset_schluessel_ab_und_die_reiter_regler_stehen_getrennt():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert not set(P.SETTING_SPECS) & set(P.TAB_SPECS)


def test_hilfetexte_nennen_die_gerechneten_zahlen():
    for name, preset in C.PRESETS.items():
        f = ev.analyse(preset["regel"], preset["tueren"])
        assert ev.prozent(f.mit) in C.PRESET_HELP[name], name
        assert ev.prozent(f.ohne) in C.PRESET_HELP[name], name
