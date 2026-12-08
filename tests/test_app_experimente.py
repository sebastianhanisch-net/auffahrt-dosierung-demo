"""AppTest je Ansicht: Standard, jedes Preset (Verdikt-Art), Welten ohne eingefrorene Reihe, Gewicht 2, Experiment 2 live, Reglerränder.

Kein Browser: Plotly-Darstellung, Layout und Bedienung mit der Maus prüft die Sichtprüfung der Hauptsitzung."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rmd_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
ERWARTET_ART = {"gewinn": "success", "verlust": "warning", "offen": "info"}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _verdikt_live(at):
    """Die Verdikt-Meldung von Experiment 1 (Live): enthält „Die feste Einstellung“; Rückgabe (Art, Text)."""
    for art, liste in (("success", at.success), ("warning", at.warning), ("info", at.info)):
        for m in liste:
            if "Die feste Einstellung (K_R" in m.value or "keine Verzögerung" in m.value:
                return art, m.value
    raise AssertionError("keine Live-Meldung gefunden")


def _alle_texte(at):
    return "\n".join(m.value for m in list(at.markdown) + list(at.success) + list(at.info) + list(at.warning) + list(at.caption))


def test_standardansicht_hat_ergebnis_kernfragen_und_experiment_2():
    at = _app()
    text = _alle_texte(at)
    for muss in ("🎯 Ergebnis", "Vier Kernfragen", "Experiment 2: Das Sollwert-Fenster", "Wo die Annahmen enden", "Experiment 1: Eine Einstellung, vier Welten"):
        assert muss in text or any(muss in h.value for h in list(at.subheader) + list(at.markdown)), muss
    assert len(at.metric) == 4 and at.title[0].value.startswith("🚦")
    assert any(e.label == "📐 Mathematische Formulierung" for e in at.expander)
    art, _ = _verdikt_live(at)
    assert art == "success"                                                  # Standard: G2, Abfall 10 %, Sollwert 0,94 über 0,90


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_eine_live_meldung(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    art, text = _verdikt_live(at)
    assert art in ("success", "warning", "info") and f"Abfall {C.PRESETS[name]['delta']} %" in text


def test_welt_ohne_eingefrorene_reihe_zeigt_hinweis_und_live_rechnung():
    at = _app()
    at.sidebar.selectbox(key="modus_select").set_value("hysterese").run()
    at.sidebar.select_slider(key="speicher_select").set_value(80).run()
    assert not at.exception
    assert any("keine eingefrorene abgestimmte Reihe" in m.value for m in at.info)
    _verdikt_live(at)


def test_gewicht_zwei_zeigt_die_zaehleinheit_tabelle_in_den_drei_welten():
    at = _app()
    at.sidebar.radio(key="gewicht_radio").set_value(2).run()
    assert not at.exception
    tabellen = [d.value.to_dict("list") for d in at.dataframe]
    assert any("Einstellung (Gewicht 2 bewertet)" in t for t in tabellen)


def test_experiment_2_live_nachmessen():
    at = _app()
    knopf = next(b for b in at.button if b.key == "e2_live_knopf")
    knopf.click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert any(m.value.startswith("Live, 12 Profile") for m in at.info)


def test_experiment_2_zeigt_jeden_abfall():
    for d in C.DELTA_WAHL:
        at = _app()
        at.select_slider(key="e2_delta").set_value(d).run()
        assert not at.exception, d
        assert any(f"Abfall {d} %, 1 − Abfall" in m.value for m in at.info), d


def test_regler_raender_der_seitenleiste():
    for key, wert in (("delta_select", 0), ("delta_select", 15), ("speicher_select", 20), ("speicher_select", 160), ("kappa_slider", 0.84), ("kappa_slider", 1.0)):
        at = _app()
        regler = at.sidebar.select_slider(key=key) if key != "kappa_slider" else at.sidebar.slider(key=key)
        regler.set_value(wert).run()
        assert not at.exception, (key, wert, [str(e) for e in at.exception])
    for modus in C.MODI:
        at = _app()
        at.sidebar.selectbox(key="modus_select").set_value(modus).run()
        assert not at.exception, modus
    at = _app()
    at.sidebar.radio(key="erzeuger_radio").set_value("G1").run()
    assert not at.exception


def test_abfall_null_meldet_keinen_gewinn_der_festen_einstellung():
    at = _app()
    at.sidebar.select_slider(key="delta_select").set_value(0).run()
    art, text = _verdikt_live(at)
    assert art == "warning" and "Verlust erkennbar" in text


def test_ergebnis_kennzahlen_haben_die_erwartete_form():
    at = _app()
    labels = [m.label for m in at.metric]
    assert labels[0].startswith("Verzögerung ohne Dosierung") and labels[3].startswith("z (Richtwert")
    assert at.metric[2].value.startswith("+")                                 # Gewinn der festen Einstellung im Standardfall
