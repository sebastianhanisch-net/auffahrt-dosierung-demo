"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink; und jedes Preset zeigt, was seine Hilfe sagt (Live-Rechnung, 40 Profile)."""

import pytest

import rmd_constants as C
import rmd_evaluation as E
import rmd_presets as P


def _settings(name):
    return E.Settings(**C.PRESETS[name])


def test_every_preset_has_help_and_all_keys_except_the_seed():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS) - {"seed"}, name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_regler_bounds():
    for name, preset in C.PRESETS.items():
        assert preset["erzeuger"] in C.ERZEUGER and preset["delta"] in C.DELTA_WAHL and preset["modus"] in C.MODI, name
        assert preset["speicher"] in C.SPEICHER_WAHL and preset["gewicht"] in C.GEWICHT_WAHL, name
        assert C.KAPPA_MIN <= preset["kappa"] <= C.KAPPA_MAX and abs(round(preset["kappa"] / C.KAPPA_STEP) * C.KAPPA_STEP - preset["kappa"]) < 1e-9, name


def test_default_preset_is_the_first_and_equals_the_default_settings():
    assert C.DEFAULT_PRESET == next(iter(C.PRESETS))
    assert _settings(C.DEFAULT_PRESET) == E.Settings()


def test_setting_specs_cover_every_preset_key_and_have_a_default_inside_the_bounds():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for key, spec in P.SETTING_SPECS.items():
        if spec.choices is not None:
            assert spec.default in spec.choices, key
        else:
            assert spec.lo <= spec.default <= spec.hi, key


def test_url_parameters_are_unique():
    params = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(params) == len(set(params))


# Erwartetes Urteil der Live-Rechnung (Zufalls-Seed der Seitenleiste, 40 Profile) je Preset: Die Hilfe der Presets sagt dasselbe.
ERWARTET = {
    "Sollwert passt zum Abfall": "gewinn",
    "Sollwert zu niedrig": "verlust",
    "Kein Abfall, trotzdem dosiert": "verlust",
    "Kleiner Auffahrtsspeicher": "offen",
    "Abfall nur 15 Minuten": "verlust",
    "Wartezeit auf der Auffahrt doppelt": "verlust",
    "Sollwert gleich 1: kein Eingriff": "offen",
}


def test_erwartungen_decken_alle_presets():
    assert set(ERWARTET) == set(C.PRESETS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_das_in_der_hilfe_genannte_urteil(name):
    s = _settings(name)
    a = E.analyse_live(s)
    u = E.urteil(a.st["prozent"], a.st["z"])
    assert u == ERWARTET[name], (name, a.st)
    kind, text = E.verdikt_live(a, s)
    assert kind == {"gewinn": "success", "verlust": "warning", "offen": "info"}[u]
    assert f"Abfall {s.delta} %" in text


def test_preset_ohne_effekt_meldet_keinen_effekt():
    """Sollwert 1: ALINEA greift nicht ein, der Gewinn ist genau null und das Verdikt nennt keinen Gewinn und keinen Verlust."""
    a = E.analyse_live(_settings("Sollwert gleich 1: kein Eingriff"))
    assert a.st["prozent"] == 0.0 and a.st["gewinne"] == 0 and a.st["verluste"] == 0
    kind, text = E.verdikt_live(a, _settings("Sollwert gleich 1: kein Eingriff"))
    assert kind == "info" and "Kein erkennbarer Unterschied" in text
