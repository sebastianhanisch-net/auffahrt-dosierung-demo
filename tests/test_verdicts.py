"""Verdikte als reine Funktionen, geprüft an handgesetzten Werten: Gewinn, Verlust, offen, Nenner null, Rand des Rasters, Texte der Einstellungen."""

import math

import pytest

import rmd_evaluation as E

S = E.Settings()


def _analyse(prozent, z, ueber=40, n=40):
    st = {"mittel": 1.0, "se": 1.0, "z": z, "prozent": prozent, "gewinne": 0, "verluste": 0, "n": n}
    return E.Analyse(n, ueber, 100.0, 90.0, st, 80.0, 20.0, 10.0, 80.0, 0, {}, {})


@pytest.mark.parametrize("prozent, z, erwartet", [
    (15.0, 4.7, "gewinn"), (15.0, 2.0, "gewinn"), (15.0, 1.99, "offen"), (0.0, 0.0, "offen"), (-0.3, -2.1, "verlust"), (-0.3, -1.9, "offen"),
    (5.0, -3.0, "offen"), (-5.0, 3.0, "offen"), (math.nan, 0.0, "offen"),
])
def test_urteil_an_handwerten(prozent, z, erwartet):
    assert E.urteil(prozent, z) == erwartet


def test_verdikt_live_gewinn_verlust_offen_und_text_nennt_zahl_und_bedingung():
    kind, text = E.verdikt_live(_analyse(15.3, 4.7), S)
    assert kind == "success" and "+15,3 %" in text and "z = 4,7" in text and "Gewinn erkennbar" in text and "n = 40" in text and "z nur Richtwert" in text
    assert "darüber" in text and "1 − Abfall = 0,90" in text                      # Sollwert 0,94 liegt über 0,90
    kind, text = E.verdikt_live(_analyse(-9.0, -4.6), E.Settings(kappa=0.88))
    assert kind == "warning" and "−9,0 %" in text and "Verlust erkennbar" in text and "darunter" in text
    kind, text = E.verdikt_live(_analyse(0.4, 0.2), E.Settings(kappa=0.90))
    assert kind == "info" and "Kein erkennbarer Unterschied" in text and "darauf" in text


def test_verdikt_live_ohne_ueberlast_nennt_nichts_zu_gewinnen():
    kind, text = E.verdikt_live(_analyse(math.nan, 0.0, ueber=0), S)
    assert kind == "info" and "nichts zu gewinnen" in text


def _welt(prozent, z, rand=False, einstellung=("alinea", 200.0, 0.95)):
    return {"res": {"A*": {"prozent": prozent, "z": z, "am_rand": rand, "einstellung": list(einstellung)}}}


def test_verdikt_welt_nur_aus_dem_gewinn():
    kind, text = E.verdikt_welt(_welt(15.3, 4.7), S)
    assert kind == "success" and "ALINEA K_R 200, κ 0,95" in text and "+15,3 %" in text and "bekanntem, anhaltendem Abfall" in text
    kind, text = E.verdikt_welt(_welt(-0.3, -2.1, einstellung=("alinea", 400.0, 0.97)), S)
    assert kind == "warning" and "verliert" in text and "0,3 %" in text
    kind, text = E.verdikt_welt(_welt(0.0, 0.0, einstellung=("alinea", 10.0, 1.0)), S)
    assert kind == "info" and "kein Gewinn erkennbar" in text and "nie dosieren (Nullregler)" in text
    kind, text = E.verdikt_welt(_welt(1.9, 3.3, rand=True), S)
    assert "am Rand des Rasters" in text
    assert "kann mehrere Prozentpunkte betragen" in text and "beträgt mehrere" not in text


def test_verdikt_welt_nennt_beim_zeitbegrenzten_abfall_nicht_anhaltend():
    kind, text = E.verdikt_welt(_welt(0.0, 0.0), E.Settings(modus="zeitbegrenzt"))
    assert "auf 15 Minuten je Stau begrenztem Abfall" in text and "anhaltendem" not in text


def test_einstellung_text():
    assert E.einstellung_text(("alinea", 200.0, 0.95)) == "ALINEA K_R 200, κ 0,95"
    assert E.einstellung_text(["alinea", 10.0, 1.0]) == "nie dosieren (Nullregler)"
    assert E.einstellung_text(("fest", 1500.0)) == "konstante Rate 1500 Fz/h" and E.einstellung_text(("fest", 1800.0)) == "nie dosieren (Rate 1800 Fz/h)"


def test_formatierung():
    assert E.dez(1.25, 1) == "1,2" or E.dez(1.25, 1) == "1,3"          # Rundung des Formatierers, Komma statt Punkt
    assert E.dez(-0.5) == "−0,5" and E.vz(0.0) == "+0,0" and E.vz(-2.34) == "−2,3" and E.vz(7.0, 0) == "+7"
    assert E.dez(-0.04) == "0,0" and E.vz(-0.04) == "+0,0" and E.vz(-0.06) == "−0,1"       # kein „−0,0“
    assert E.speicher_text(0) == "unbegrenzt" and E.speicher_text(40) == "40 Fz"


def test_welt_schluessel_und_hinweis():
    assert E.welt_schluessel("A", "G2", "schwelle", 10, 0) == "A|G2|schwelle|0.10|inf"
    assert E.welt_schluessel("B", "G1", "zeitbegrenzt", 5, 40) == "B|G1|zeitbegrenzt|0.05|40"
    assert "keine eingefrorene abgestimmte Reihe" in E.hinweis_nicht_eingefroren(E.Settings(modus="hysterese", speicher=80))


def test_fenster_live_verdikt_listet_sollwerte():
    zeilen = [(0.88, -9.0, -4.6), (0.90, 0.4, 0.2), (0.94, 18.0, 5.2), (0.98, 0.0, -1.0)]
    kind, text = E.verdikt_fenster_live(zeilen, 10, S)
    assert kind == "info" and "erkennbarer Gewinn bei κ = 0,94" in text and "erkennbarer Verlust bei κ = 0,88" in text and "1 − Abfall = 0,90" in text
    assert "bei keinem" in E.verdikt_fenster_live([(0.9, 0.0, 0.0)], 10, S)[1]
