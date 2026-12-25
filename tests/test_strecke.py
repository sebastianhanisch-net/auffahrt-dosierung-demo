"""Strecke: Handwerte aus Teil B des Handbeispiels, Erhaltung, Nullregler, Abfallmodelle (Zweig-Test), Einfädelregel, ALINEA stationär.

Die Zahlen mit „Hand“ sind von Hand gerechnet (Punktwarteschlange, tests/test_handformel.py); die Strecke weicht davon ab, wo die Handformel nichts weiß
(Anlaufphase der Zellen, Eingriff in der Strecke), und die Tests nennen die erlaubte Abweichung."""

import math

import numpy as np
import pytest

import rmd_handformel as H
import rmd_nachfrage as N
import rmd_regler as R
import rmd_strecke as S

INF = math.inf


def test_geometrie_und_kapazitaet():
    assert S.Q_CAP == 7500.0 and S.RHO_C == 75.0 and S.ZELLEN == 24 and S.EINFAEDEL == 12 and S.MESS == 13
    assert S.DX == pytest.approx(100.0 * 10.0 / 3600.0) and 100.0 * S.DT / S.DX == pytest.approx(1.0)   # CFL-Zahl 1


def test_rechteck_ohne_dosierung_gleich_handformel(rechteck):
    """Abfall 10 %: Hand 1820/3 = 606,67 Fz·h; die Strecke 608,17 (innerhalb 1 %)."""
    r = S.simuliere(rechteck["haupt"], rechteck["rampe"], ("keine",), 0.10, "schwelle", INF, rechteck["p"])
    assert abs(r["bilanz"]) < 1e-8
    assert r["verzoegerung"] == pytest.approx(1820 / 3, rel=0.01)
    assert r["verzoegerung"] == pytest.approx(608.17, abs=0.01)           # Messung dieser Strecke (nicht die Handformel)


def test_rechteck_ohne_abfall_hand_156(rechteck):
    """Ohne Abfall: Hand ½ · 300 · 7800 / 7500 = 156 Fz·h, die Strecke bis 8 % darüber (Anlaufphase der Zellen)."""
    r = S.simuliere(rechteck["haupt"], rechteck["rampe"], ("keine",), 0.0, "schwelle", INF, rechteck["p"])
    assert float(H.flaeche(7800.0, 7500.0)) == pytest.approx(156.0)
    assert 156.0 <= r["verzoegerung"] <= 156.0 * 1.08


def test_sprungnachfrage_alinea_dosiert_nie(rechteck):
    """Bei sprunghafter Nachfrage misst die Zelle hinter der Einfädelung nach dem Zusammenbruch (1 − δ) ρ_c, also weniger als den Sollwert: die Rate bleibt bei 1800, das Ergebnis ist das ohne Dosierung."""
    ohne = S.simuliere(rechteck["haupt"], rechteck["rampe"], ("keine",), 0.10, "schwelle", INF, rechteck["p"])
    mit = S.simuliere(rechteck["haupt"], rechteck["rampe"], ("alinea", 200.0, 0.94), 0.10, "schwelle", INF, rechteck["p"])
    assert mit["rate_min"] == S.RATE_MAX
    assert mit["verzoegerung"] == pytest.approx(ohne["verzoegerung"], abs=1e-6)


def test_nullregler_und_rate_1800_sind_keine_dosierung(anstieg):
    basis = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("keine",), 0.10, "schwelle", INF, anstieg["p"])
    for regler in (R.NULLREGLER, ("alinea", 10.0, 1.0), ("fest", 1800.0)):
        r = S.simuliere(anstieg["haupt"], anstieg["rampe"], regler, 0.10, "schwelle", INF, anstieg["p"])
        assert r["verzoegerung"] == pytest.approx(basis["verzoegerung"], abs=1e-6), regler


@pytest.fixture(scope="module")
def anstieg_laeufe():
    """Anstiegsnachfrage mit Abfall 10 % und 0 %: ohne Dosierung und ALINEA K_R 50 mit mehreren Sollwerten (Handbeispiel B3)."""
    a = N.trapez_nachfrage(0.55, 1.04, 1 / 3, 1.0, 0.5, 1800.0 / 7800.0)
    out = {}
    for d in (0.0, 0.10):
        out[(d, "keine")] = S.simuliere(a["haupt"], a["rampe"], ("keine",), d, "schwelle", INF, a["p"])
        for k in (0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.0):
            out[(d, k)] = S.simuliere(a["haupt"], a["rampe"], ("alinea", 50.0, k), d, "schwelle", INF, a["p"])
    return out


def test_anstieg_basiswerte(anstieg_laeufe):
    assert anstieg_laeufe[(0.10, "keine")]["verzoegerung"] == pytest.approx(1201.80, abs=0.5)
    assert anstieg_laeufe[(0.0, "keine")]["verzoegerung"] == pytest.approx(272.13, abs=0.5)


def test_vorzeichen_in_der_strecke_folgt_dem_sollwert(anstieg_laeufe):
    """Abfall 10 % (1 − δ = 0,90): κ 0,88 verliert (Hand: Verlust), κ 0,94 gewinnt, κ 0,98 greift nie ein (gleich ohne Dosierung); der Umschlag liegt zwischen 0,90 und 0,92."""
    ohne = anstieg_laeufe[(0.10, "keine")]["verzoegerung"]
    assert anstieg_laeufe[(0.10, 0.88)]["verzoegerung"] > ohne
    assert anstieg_laeufe[(0.10, 0.90)]["verzoegerung"] > 1.15 * ohne          # in der Strecke schon ein deutlicher Verlust
    assert anstieg_laeufe[(0.10, 0.92)]["verzoegerung"] < ohne
    gewinn94 = (ohne - anstieg_laeufe[(0.10, 0.94)]["verzoegerung"]) / ohne
    assert 0.20 < gewinn94 < 0.26                                              # etwa 24 %, Band 20 bis 26 %
    assert anstieg_laeufe[(0.10, 0.98)]["rate_min"] == S.RATE_MAX
    assert anstieg_laeufe[(0.10, 0.98)]["verzoegerung"] == pytest.approx(ohne, abs=1e-6)


def test_ohne_abfall_verliert_jede_drosselnde_einstellung(anstieg_laeufe):
    ohne = anstieg_laeufe[(0.0, "keine")]["verzoegerung"]
    assert anstieg_laeufe[(0.0, 0.88)]["verzoegerung"] > ohne and anstieg_laeufe[(0.0, 0.94)]["verzoegerung"] > 3 * ohne
    assert anstieg_laeufe[(0.0, 1.0)]["verzoegerung"] == pytest.approx(ohne, abs=1e-9)      # Sollwert 1: Nullregler


def test_mit_alinea_liegt_die_wartezeit_auf_der_auffahrt(anstieg_laeufe):
    r = anstieg_laeufe[(0.10, 0.94)]
    assert r["auffahrt"] > 0.99 * r["verzoegerung"]
    assert r["abfall_anteil"] == 0.0 and anstieg_laeufe[(0.10, "keine")]["abfall_anteil"] > 0.3


def test_erhaltung_in_allen_laeufen(anstieg_laeufe):
    assert max(abs(r["bilanz"]) for r in anstieg_laeufe.values()) < 1e-8
    assert min(r["rho_min"] for r in anstieg_laeufe.values()) >= -1e-9


def test_speicher_waechst_der_gewinn_und_bei_20_geht_mehr_als_die_haelfte_verloren(anstieg):
    ohne = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("keine",), 0.10, "schwelle", INF, anstieg["p"])["verzoegerung"]
    g = {}
    for b in (20.0, 80.0, 300.0, INF):
        r = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("alinea", 50.0, 0.94), 0.10, "schwelle", b, anstieg["p"])
        assert abs(r["bilanz"]) < 1e-8
        g[b] = ohne - r["verzoegerung"]
    assert g[INF] >= g[300.0] - 1e-6 and g[300.0] >= g[80.0] - 1e-6
    assert g[20.0] < 0.5 * g[INF]


def test_zwei_kapazitaeten_gewinnt_alinea_weiter(anstieg):
    ohne = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("keine",), 0.10, "zweikap", INF, 0.7)
    mit = S.simuliere(anstieg["haupt"], anstieg["rampe"], ("alinea", 50.0, 0.94), 0.10, "zweikap", INF, 0.7)
    assert ohne["abfall_anteil"] > 0.3 and mit["verzoegerung"] < ohne["verzoegerung"]


def test_alinea_stationaer_dichte_gleich_kappa_mal_kritische_dichte():
    """Konstante Last 0,80 + 0,24 Kapazität, Sollwert 0,95, ohne Abfall: die gemessene Dichte der Zelle 13 ist im Mittel 0,95 · 75 = 71,25 Fz/km (Band 1 %)."""
    n = int(round(3.0 / S.DT))
    r = S.simuliere(np.full(n, 0.80 * S.Q_CAP), np.full(n, 0.24 * S.Q_CAP), ("alinea", 100.0, 0.95), 0.0, "schwelle", INF, 0.7, verlauf=True)
    v = r["verlauf"]
    t = np.array(v["t"]) / 60.0
    d = np.array(v["dichte"])[(t > 1.5) & (t < 2.4)].mean()
    assert d == pytest.approx(0.95 * 75.0, rel=0.01)
    assert abs(r["bilanz"]) < 1e-8


def test_einfaedelregel_von_hand():
    """Passt beides (S 3000 + 1000 ≤ R 4500): beides fließt. Sonst teilt R = 4000: Hauptstrecke mittlerer Wert aus (S 3600, p·R = 0,7 · 4000 = 2800, R − S_Auffahrt = 4000 − 1800 = 2200) = 2800, Auffahrt 1200."""
    assert S.einfaedeln(3000.0, 4500.0, 1000.0, 0.7) == (3000.0, 1000.0)
    ym, yr = S.einfaedeln(3600.0, 4000.0, 1800.0, 0.7)
    assert (ym, yr) == (pytest.approx(2800.0), pytest.approx(1200.0)) and ym + yr == pytest.approx(4000.0)


def test_abfallmodelle_von_hand():
    """Eine Funktion je Modell: Schwelle gilt, wenn Senden + Auffahrt > 7500; Zwei Kapazitäten, wenn die Vorzelle gestaut ist (ρ > 75); Hysterese bleibt an, bis die Summe unter 0,9 · 7500 fällt."""
    z = {}
    assert S.abfall_aktiv("schwelle", 0.1, 10.0, 7000.0, 600.0, z) and not S.abfall_aktiv("schwelle", 0.1, 10.0, 7000.0, 400.0, z)
    assert not S.abfall_aktiv("schwelle", 0.0, 10.0, 7000.0, 600.0, z)                                # kein Abfall
    assert S.abfall_aktiv("zweikap", 0.1, 80.0, 100.0, 0.0, z) and not S.abfall_aktiv("zweikap", 0.1, 75.0, 7500.0, 1800.0, z)
    zh = {}
    assert S.abfall_aktiv("hysterese", 0.1, 0, 7000.0, 600.0, zh)                                      # 7600 > 7500: an
    assert S.abfall_aktiv("hysterese", 0.1, 0, 6000.0, 1000.0, zh)                                     # 7000 > 6750: bleibt an
    assert not S.abfall_aktiv("hysterese", 0.1, 0, 5000.0, 1000.0, zh)                                 # 6000 ≤ 6750: aus
    assert not S.abfall_aktiv("hysterese", 0.1, 0, 7200.0, 100.0, zh)                                  # 7300 ≤ 7500: bleibt aus
    zz = {}
    wahr = [S.abfall_aktiv("zeitbegrenzt", 0.1, 80.0, 0.0, 0.0, zz) for _ in range(100)]
    assert wahr[:S.ZB_SCHRITTE] == [True] * S.ZB_SCHRITTE and wahr[S.ZB_SCHRITTE:] == [False] * 10      # 90 Schritte à 10 s = 15 min
    assert S.abfall_aktiv("zeitbegrenzt", 0.1, 10.0, 0.0, 0.0, zz) is False and zz["stau"] == 0       # Stau vorbei: Zähler zurück
    assert S.abfall_aktiv("zeitbegrenzt", 0.1, 80.0, 0.0, 0.0, zz)                                    # neuer Stau: wieder 15 Minuten
    with pytest.raises(ValueError):
        S.abfall_aktiv("gibtesnicht", 0.1, 0.0, 0.0, 0.0, {})


def test_zweig_jedes_abfallmodell_weicht_irgendwo_ab():
    """Zweig-Test (DEMO-PLAYBOOK §1): auf den 12 Profilen eines Seeds liefert jedes der vier Modelle bei 10 % Abfall ohne Dosierung auf mindestens einem Profil einen
    anderen Wert als jedes andere (sonst liefe ein Zweig nie)."""
    profile = N.zeichne_satz("G2", 424242, 12)
    werte = {m: [R.lauf(p, ("keine",), 0.10, m, INF)["verzoegerung"] for p in profile] for m in S.MODI}
    for i, a in enumerate(S.MODI):
        for b in S.MODI[i + 1 :]:
            assert max(abs(x - y) for x, y in zip(werte[a], werte[b], strict=True)) > 1e-6, (a, b)


def test_die_dosierende_einstellung_weicht_von_keiner_dosierung_ab():
    """Auch der Regler-Zweig läuft: auf mindestens einem der 12 Profile unterscheiden sich A0 und keine Dosierung (Nullspalten-Prüfung)."""
    profile = N.zeichne_satz("G2", 424242, 12)
    diffs = [abs(R.lauf(p, R.A0, 0.10, "schwelle", INF)["verzoegerung"] - R.lauf(p, ("keine",), 0.10, "schwelle", INF)["verzoegerung"]) for p in profile]
    assert max(diffs) > 1.0 and sum(d > 1e-6 for d in diffs) >= 3


def test_orakel_verzoegerung_aus_summenkurven(anstieg):
    """Prüfer auf den Rohdaten: Verzögerung = Σ Δt (kumulierter Zugang − kumulierter Abgang) − Freifahrtzeit (Hauptstrecke 24 Zellen, Auffahrt 12 Zellen, je ein Schritt je Zelle)."""
    for regler, delta in ((("keine",), 0.10), (("alinea", 50.0, 0.94), 0.10), (("fest", 1200.0), 0.0)):
        r = S.simuliere(anstieg["haupt"], anstieg["rampe"], regler, delta, "schwelle", INF, anstieg["p"], kurven=True)
        bestand = r["kum_zu"] - r["kum_ab"]
        frei = S.DT * (anstieg["haupt"].sum() * S.DT * S.ZELLEN + anstieg["rampe"].sum() * S.DT * (S.ZELLEN - S.EINFAEDEL))
        assert S.DT * bestand.sum() - frei == pytest.approx(r["verzoegerung"], rel=1e-9, abs=1e-6), regler
        assert bestand[-1] == pytest.approx(0.0, abs=1e-5)                       # am Ende ist die Strecke leer: alles ist abgeflossen
