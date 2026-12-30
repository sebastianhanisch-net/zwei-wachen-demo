"""Permalink (Prüfen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben).

Die Regler der Seitenleiste stehen in SETTING_SPECS (nur sie bestimmen das aktive Preset), die Regler des zweiten Reiters in TAB_SPECS;
beide werden im Permalink gespiegelt."""

from dataclasses import dataclass

import streamlit as st

import zwn_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    wahl: tuple

    @property
    def lo(self):
        return self.wahl[0]

    @property
    def hi(self):
        return self.wahl[-1]


SETTING_SPECS = {
    "regel_wahl": SettingSpec("regel", str, C.DEFAULT_REGEL, C.REGELN),
    "tueren_wahl": SettingSpec("tueren", int, C.DEFAULT_TUEREN, C.TUEREN),
}
TAB_SPECS = {
    "zufall_tueren_wahl": SettingSpec("zt", int, C.DEFAULT_ZUFALL_TUEREN, C.ZUFALL_TUEREN),
    "anteil_wahl": SettingSpec("w", float, C.DEFAULT_ANTEIL, C.ZUFALLSANTEILE),
}
PRESET_KEYS = {"regel": "regel_wahl", "tueren": "tueren_wahl"}


def init_session_state_defaults():
    for state_key, spec in {**SETTING_SPECS, **TAB_SPECS}.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; Unbekanntes wird ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in {**SETTING_SPECS, **TAB_SPECS}.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if value in spec.wahl:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    specs = {**SETTING_SPECS, **TAB_SPECS}
    try:
        for state_key, value in values.items():
            st.query_params[specs[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler der Seitenleiste: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
