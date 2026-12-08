"""Orakel-Test auffahrt-dosierung-demo / Verzögerung der Strecke.

Zwei unabhängige Rechenwege prüfen die Kennzahl, auf der alle Befunde stehen (Verzögerung in Fahrzeugstunden):

1. Summenkurven. Die Strecke zählt je Schritt, wie viele Fahrzeuge hineinfahren und hinausfahren (kumulierter Zugang und Abgang an den Rändern).
   Die Verzögerung ist dann Σ Δt · (Zugang − Abgang) − Freifahrtzeit. Der Prüfer benutzt nur diese beiden Kurven und die Nachfrage, nicht die
   Verzögerungsrechnung der Demo (die summiert die Fahrzeuge je Zelle).
2. Handformel mit exakter Bruchrechnung (fractions). Für das Rechteck (Handbeispiel Teil B) steht die Verzögerung der Punktwarteschlange
   V = ½ (λ − c) λ / c als Bruch da; die Strecke muss innerhalb der erlaubten Abweichung darauf liegen (Anlaufphase der Zellen), und die Schrittrechnung der
   Handformel muss den Bruch exakt wiedergeben.

Orakel vorher an Handbeispielen geprüft: tests/test_handformel.py (1820/3 = 606,67; 414,89; 191,77; −102,42) und tests/test_strecke.py (Teil B).
"""

import math
from fractions import Fraction as Fr

import numpy as np
import pytest

import rmd_handformel as H
import rmd_nachfrage as N
import rmd_strecke as S

INF = math.inf


def _orakel_verzoegerung(r, haupt, rampe) -> float:
    """Verzögerung aus den Summenkurven: Σ Δt (Zugang − Abgang) − Freifahrtzeit (Hauptstrecke 24 Zellen, Auffahrt 12 Zellen, ein Schritt je Zelle)."""
    bestand = r["kum_zu"] - r["kum_ab"]
    frei = S.DT * (haupt.sum() * S.DT * S.ZELLEN + rampe.sum() * S.DT * (S.ZELLEN - S.EINFAEDEL))
    return S.DT * float(bestand.sum()) - frei


@pytest.mark.parametrize("erzeuger,seed", [("G1", 11), ("G2", 12), ("G2", 13)])
def test_verzoegerung_gleich_summenkurven_auf_erzeugten_profilen(erzeuger, seed):
    """Drei erzeugte Profile, vier Abfallmodelle, drei Regler: die Verzögerung der Demo gleich der aus den Summenkurven."""
    profil = N.zeichne_satz(erzeuger, seed, 1)[0]
    for modus in S.MODI:
        for regler in (("keine",), ("alinea", 200.0, 0.94), ("fest", 1300.0)):
            r = S.simuliere(profil["haupt"], profil["rampe"], regler, 0.10, modus, INF, profil["p"], kurven=True)
            erwartet = _orakel_verzoegerung(r, profil["haupt"], profil["rampe"])
            assert erwartet == pytest.approx(r["verzoegerung"], rel=1e-9, abs=1e-6), (erzeuger, seed, modus, regler)
            assert abs(r["bilanz"]) < 1e-6


def test_verzoegerung_mit_speicher_gleich_summenkurven(anstieg):
    """Auch mit kleinem Auffahrtsspeicher (Rückstau auf die Nebenstraße): die Summenkurve der Strecke stimmt, die Wartezeit der Auffahrt steht getrennt."""
    for speicher in (20.0, 80.0, INF):
        r = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("alinea", 200.0, 0.94), 0.10, "schwelle", speicher, anstieg["p"], kurven=True)
        assert _orakel_verzoegerung(r, anstieg["haupt"], anstieg["rampe"]) == pytest.approx(r["verzoegerung"], rel=1e-9, abs=1e-6), speicher


def test_rechteck_bruch_gleich_schrittrechnung_und_strecke(rechteck):
    """Bruch (exakt) = Schrittrechnung (exakt) ≈ Strecke; die Strecke liegt höchstens 1 % darüber."""
    lam, c = Fr(7800), H.KAPAZITAET * Fr(9, 10)                      # Abfall 10 %: danach nur 90 % der Kapazität
    gerechnet = H.flaeche(lam, c)
    assert isinstance(gerechnet, Fr) and gerechnet == Fr(1820, 3)
    assert H.flaeche_schritte(7800.0, 6750.0) == pytest.approx(float(gerechnet), rel=2e-3)
    r = S.simuliere(rechteck["haupt"], rechteck["rampe"], ("keine",), 0.10, "schwelle", INF, rechteck["p"])
    assert r["verzoegerung"] >= float(Fr(1820, 3)) * 0.99
    assert r["verzoegerung"] <= float(Fr(1820, 3)) * 1.01


def test_randfaelle_leere_und_unterlastete_nachfrage():
    """Randfälle: ohne Nachfrage keine Verzögerung; deutlich unter der Kapazität (0,5) ebenfalls keine, mit und ohne Abfall, mit und ohne Regler."""
    n = int(round(1.0 / S.DT))
    for lam in (0.0, 3750.0):
        haupt, rampe = np.full(n, lam * 0.8), np.full(n, lam * 0.2)
        for regler in (("keine",), ("alinea", 200.0, 0.94)):
            r = S.simuliere(haupt, rampe, regler, 0.15, "schwelle", INF, 0.8, kurven=True)
            assert r["verzoegerung"] == pytest.approx(0.0, abs=1e-6)
            assert _orakel_verzoegerung(r, haupt, rampe) == pytest.approx(0.0, abs=1e-6)
