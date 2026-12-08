"""Handrechnung: Punktwarteschlange in Brüchen (Teil A des Handbeispiels), Schrittrechnung als zweites Verfahren.

Alle Erwartungswerte sind von Hand gerechnet: Nachfrage 6000 + 1800 = 7800 Fz/h eine Stunde lang gegen die Kapazität 7500 Fz/h."""

from fractions import Fraction as Fr

import pytest

import rmd_handformel as H

MU = Fr(7500)
LAM = Fr(7800)


def test_ohne_dosierung_abfall_10_prozent():
    """c = 0,9 · 7500 = 6750; Fläche ½ · (7800 − 6750) · 7800 / 6750 = ½ · 1050 · 7800 / 6750 = 1820/3 = 606,67 Fz·h."""
    c = (1 - Fr(1, 10)) * MU
    assert c == 6750
    assert H.flaeche(LAM, c) == Fr(1820, 3)
    assert float(H.flaeche(LAM, c)) == pytest.approx(606.667, abs=1e-3)


def test_mit_alinea_sollwert_094():
    """c = 0,94 · 7500 = 7050; Fläche ½ · 750 · 7800 / 7050 = 414,89 Fz·h."""
    c = Fr(94, 100) * MU
    assert c == 7050
    assert H.flaeche(LAM, c) == Fr(375) * 7800 / 7050
    assert float(H.flaeche(LAM, c)) == pytest.approx(414.89, abs=0.01)


def test_gewinn_und_prozent():
    """Gewinn 1820/3 − 414,89 = 191,77 Fz·h = 31,6 % der Verzögerung ohne Dosierung."""
    g = H.gewinn(LAM, Fr(1, 10), Fr(94, 100))
    assert float(g) == pytest.approx(191.77, abs=0.01)
    assert H.gewinn_prozent(LAM, Fr(1, 10), Fr(94, 100)) == pytest.approx(31.6, abs=0.05)
    assert g == Fr(1, 2) * LAM * LAM * (1 / Fr(6750) - 1 / Fr(7050))


def test_sollwert_088_verliert():
    """Sollwert 0,88 < 0,90: c = 6600, Fläche ½ · 1200 · 7800 / 6600 = 709,09 gegen 606,67: Verlust 102,42 Fz·h."""
    g = H.gewinn(LAM, Fr(1, 10), Fr(88, 100))
    assert float(g) == pytest.approx(-102.42, abs=0.01)


def test_vorzeichen_folgt_kappa_minus_eins_minus_delta():
    """Eigenschaft der Flächenformel (Monotonie in c): Vorzeichen des Gewinns = Vorzeichen von κ − (1 − δ); bei Gleichheit null."""
    for d in (Fr(0), Fr(5, 100), Fr(10, 100), Fr(15, 100)):
        for k in (Fr(85, 100), Fr(90, 100), Fr(92, 100), Fr(97, 100), Fr(1)):
            g = H.gewinn(LAM, d, k)
            erwartet = (k > 1 - d) - (k < 1 - d)
            assert (g > 0) - (g < 0) == erwartet, (d, k)


def test_ohne_ueberlast_keine_verzoegerung_aber_selbstschaden():
    """Nachfrage 7200 < 7500: ohne Dosierung keine Verzögerung; mit Sollwert 0,94 (c = 7050) ½ · 150 · 7200 / 7050 = 76,6 Fz·h."""
    assert H.flaeche(Fr(7200), MU) == 0
    assert float(H.flaeche(Fr(7200), Fr(7050))) == pytest.approx(0.5 * 150 * 7200 / 7050, abs=1e-9)
    assert H.gewinn_prozent(Fr(7200), Fr(0), Fr(94, 100)) == 0.0     # Nenner 0: kein Gewinn zu melden


def test_schrittrechnung_gleich_formel():
    """Zweites Verfahren: Schrittrechnung der Warteschlange (1 s) trifft die Formel auf 0,05 Fz·h."""
    assert H.flaeche_schritte(7800.0, 6750.0) == pytest.approx(606.667, abs=0.05)
    assert H.flaeche_schritte(7800.0, 7050.0) == pytest.approx(414.89, abs=0.05)
    assert H.flaeche_schritte(7200.0, 7500.0) < 1e-9


def test_gleichstand_bei_kappa_gleich_eins_minus_delta():
    assert H.flaeche(LAM, (1 - Fr(1, 10)) * MU) - H.flaeche(LAM, Fr(90, 100) * MU) == 0


def test_kapazitaet_ist_die_der_strecke():
    import rmd_strecke as S

    assert float(H.KAPAZITAET) == S.Q_CAP == 3 * 2500.0
