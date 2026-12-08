"""Permalink (Begrenzen), Presets und Reglergrenzen der Seitenleiste (Standardmuster aus dem Demo-Portfolio).

Die Seitenleiste legt die Welt von Experiment 1 fest: Erzeuger der Nachfrage, Kapazitätsabfall, Abfallmodell, Auffahrtsspeicher, Gewicht der Wartezeit auf der Auffahrt,
Sollwert der festen Einstellung und den Zufalls-Seed der 40 Live-Profile. Die Regler der Experimente stehen im jeweiligen Abschnitt."""

import random
from dataclasses import dataclass

import streamlit as st

import rmd_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


SETTING_SPECS = {
    "erzeuger_radio": SettingSpec("e", str, C.DEFAULT_ERZEUGER, choices=C.ERZEUGER),
    "delta_select": SettingSpec("d", int, C.DEFAULT_DELTA, choices=C.DELTA_WAHL),
    "modus_select": SettingSpec("m", str, C.DEFAULT_MODUS, choices=C.MODI),
    "speicher_select": SettingSpec("b", int, C.DEFAULT_SPEICHER, choices=C.SPEICHER_WAHL),
    "gewicht_radio": SettingSpec("w", int, C.DEFAULT_GEWICHT, choices=C.GEWICHT_WAHL),
    "kappa_slider": SettingSpec("k", float, C.DEFAULT_KAPPA, C.KAPPA_MIN, C.KAPPA_MAX),
    "seed_input": SettingSpec("s", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"erzeuger": "erzeuger_radio", "delta": "delta_select", "modus": "modus_select", "speicher": "speicher_select",
               "gewicht": "gewicht_radio", "kappa": "kappa_slider", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt (Auswahlregler: nur gültige Werte)."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.choices is not None:
                if value not in spec.choices:
                    continue
            else:
                if spec.lo is not None:
                    value = max(spec.lo, value)
                if spec.hi is not None:
                    value = min(spec.hi, value)
                if spec.caster is float:
                    value = round(value, 2)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler der Seitenleiste, auch den, zu dem das Preset nichts sagt (Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Eine Welt für Experiment 1 laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
