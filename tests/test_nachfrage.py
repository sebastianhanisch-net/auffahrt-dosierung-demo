"""Nachfrage-Erzeuger und Regler-Raster: Determinismus, Bereiche, Zählungen (Erzeuger) und Abstimmung auf Mini-Instanzen (Regler)."""

import math

import numpy as np
import pytest

import rmd_constants as C
import rmd_nachfrage as N
import rmd_regler as R
import rmd_strecke as S
from rmd_rng import SplitMix64

INF = math.inf


def test_splitmix64_erste_werte_sind_fest():
    """Plattformfeste Folge: der Zufalls-Seed 0 liefert die bekannten ersten Werte von SplitMix64 (Vorlage der Linie, Referenzwerte der Originalarbeit von Vigna)."""
    rng = SplitMix64(0)
    assert rng.next_u64() == 0xE220A8397B1DCDAF and rng.next_u64() == 0x6E789E6AA1B965F4


def test_profile_sind_deterministisch_und_der_seed_wirkt():
    a, b, c = N.zeichne_satz("G2", 5, 3), N.zeichne_satz("G2", 5, 3), N.zeichne_satz("G2", 6, 3)
    assert all(np.array_equal(x["haupt"], y["haupt"]) and x["p"] == y["p"] for x, y in zip(a, b, strict=True))
    assert not np.array_equal(a[0]["haupt"], c[0]["haupt"])
    assert N.zeichne_satz("G2", 5, 4)[:3][0]["p"] == a[0]["p"]                 # ein längerer Satz beginnt mit demselben Anfang


@pytest.mark.parametrize("erzeuger", N.ERZEUGER)
def test_bereiche_der_profile(erzeuger):
    """G2: Spitze 0,85 bis 1,25 Kapazität, Auffahrt höchstens 0,95 · 1800; G1: Hauptstrecke bis 1,0 Kapazität, Auffahrt höchstens 1800; p in [0,5; 0,9]."""
    profile = N.zeichne_satz(erzeuger, 77, 60)
    for p in profile:
        assert len(p["haupt"]) == len(p["rampe"]) and 0.5 <= p["p"] <= 0.9
        assert p["haupt"].min() >= 0.0 and p["rampe"].min() >= 0.0 and p["rampe"].max() <= S.RATE_MAX
        assert (p["haupt"] + p["rampe"]).max() <= 1.25 * S.Q_CAP + 1e-6
    if erzeuger == "G1":
        assert max(p["haupt"].max() for p in profile) <= S.Q_CAP + 1e-6


def test_anteil_ueberlasteter_profile_g2_und_g1():
    """Zählung (Zufalls-Seed 91, je 60 Profile): Überlast = Nachfrage Hauptstrecke + Auffahrt über der Kapazität. Beide Erzeuger haben überlastete und unbelastete Profile
    (G2 zählt 35, G1 38 von 60; eine Reihenfolge der beiden Anteile wird nicht behauptet)."""
    zaehle = lambda erz: int(sum((p["haupt"] + p["rampe"]).max() > S.Q_CAP for p in N.zeichne_satz(erz, 91, 60)))  # noqa: E731
    assert (zaehle("G2"), zaehle("G1")) == (35, 38)


def test_trapez_nachfrage_hand():
    """Auffahrtsanteil 1800/7800: bei Spitze 1,04 Kapazität (7800 Fz/h) ist die Auffahrt 1800 und die Hauptstrecke 6000 Fz/h."""
    a = N.trapez_nachfrage(0.55, 1.04, 1 / 3, 1.0, 0.5, 1800.0 / 7800.0)
    spitze = (a["haupt"] + a["rampe"]).max()
    assert spitze == pytest.approx(7800.0, rel=1e-9) and a["rampe"].max() == pytest.approx(1800.0, rel=1e-9) and a["haupt"].max() == pytest.approx(6000.0, rel=1e-9)


def test_raster_groessen_und_nullregler():
    assert len(R.RASTER_ALINEA) == 49 and len(R.RASTER_FEST) == 15 and R.RASTER_ALINEA[0] == R.NULLREGLER and R.RASTER_FEST[-1] == ("fest", 1800.0)


def test_rand_des_rasters():
    assert R.am_rand(("alinea", 25.0, 0.95)) and R.am_rand(("alinea", 800.0, 0.95)) and R.am_rand(("alinea", 100.0, 0.84))
    assert not R.am_rand(("alinea", 200.0, 0.95)) and not R.am_rand(R.NULLREGLER)
    assert R.am_rand(("fest", 400.0)) and not R.am_rand(("fest", 1500.0))


def test_statistik_von_hand():
    """Gewinne 2, 4, 6 bei Zielgröße ohne Dosierung 10, 10, 20: Mittel 4, Standardfehler 2/√3, z = 2√3, Prozent = 12/40 = 30 %; Gewinn (> 1) in allen drei."""
    st = R.statistik([2.0, 4.0, 6.0], [10.0, 10.0, 20.0])
    assert st["mittel"] == 4.0 and st["se"] == pytest.approx(2 / math.sqrt(3)) and st["z"] == pytest.approx(2 * math.sqrt(3))
    assert st["prozent"] == pytest.approx(30.0) and st["gewinne"] == 3 and st["verluste"] == 0 and st["n"] == 3
    leer = R.statistik([0.0, 0.0], [0.0, 0.0])
    assert leer["prozent"] != leer["prozent"] and leer["z"] == 0.0                 # Nenner 0: Prozent unbestimmt (nan), z 0


def test_abstimmung_ohne_abfall_waehlt_keine_drosselnde_einstellung():
    """Ohne Abfall verliert jede drosselnde Einstellung (Sollwert < 1): auf 4 Profilen gewinnt der Nullregler (erster im Raster) oder eine, die nie dosiert."""
    profile = N.zeichne_satz("G2", 123, 4)
    c, wert = R.abstimmen(profile, R.RASTER_ALINEA, 0.0, "schwelle", INF)
    basis = float(np.mean([R.ziel(R.lauf(p, ("keine",), 0.0, "schwelle", INF), 1.0) for p in profile]))
    assert wert == pytest.approx(basis, abs=1e-6)                                  # nichts schlägt „nicht dosieren“


def test_abstimmung_bei_abfall_findet_etwas_besseres_als_nichts_tun():
    profile = [p for p in N.zeichne_satz("G2", 123, 12) if (p["haupt"] + p["rampe"]).max() > 1.1 * S.Q_CAP][:4]
    assert len(profile) >= 2
    c, wert = R.abstimmen(profile, R.RASTER_ALINEA, 0.15, "schwelle", INF)
    basis = float(np.mean([R.ziel(R.lauf(p, ("keine",), 0.15, "schwelle", INF), 1.0) for p in profile]))
    assert wert < basis and c != R.NULLREGLER


def test_gewicht_zwei_zaehlt_die_auffahrt_doppelt():
    r = {"strecke": 10.0, "auffahrt": 3.0}
    assert S.verzoegerung(r, 1.0) == 13.0 and S.verzoegerung(r, 2.0) == 16.0


def test_konstanten_der_seed_saetze_sind_getrennt():
    """Abstimmung und beide Bewertungshälften nutzen verschiedene Zufalls-Seeds, in allen Sätzen und Erzeugern, und keiner liegt bei den Seeds der Pläne."""
    alle = [s for satz in C.SAETZE.values() for tripel in satz.values() for s in tripel]
    assert len(alle) == len(set(alle)) == 18
    assert all(s > C.SEED_BASIS and s not in range(8120301, 8120314) for s in alle)
