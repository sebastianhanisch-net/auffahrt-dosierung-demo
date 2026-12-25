"""Aussagen der README: jede Tabelle wird aus data/rmd_messung.json neu gebildet und steht dort Zeile für Zeile; jeder Satz mit Zahlen ist als Aussage über die Reihen geprüft.

Die Zahlen im Text sind nicht von Hand gesetzt: die Erwartung wird hier aus den eingefrorenen Reihen gerechnet und im README-Text gesucht (DEMO-PLAYBOOK §4)."""

import math
import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import rmd_evaluation as E  # noqa: E402
import rmd_handformel as H  # noqa: E402
import rmd_readme_tables as RT  # noqa: E402

README = (WURZEL / "README.md").read_text(encoding="utf-8")
DATEN = E.laden()
V, D = E.vz, E.dez


def w(satz, erz, modus, delta, speicher="inf"):
    return DATEN["w"][f"{satz}|{erz}|{modus}|{delta:.2f}|{speicher}"]


# ---------------------------------------------------------------- Tabellen
def test_alle_readme_tabellen_stehen_so_in_den_daten():
    assert RT.abweichungen() == []
    namen = [n for n, _ in RT.bloecke(README)]
    assert namen == ["kernfragen", "kriterien", "sprung", "fenster5", "fenster10", "welten", "einheit", "annahmen", "grenzen"]


def test_daten_sind_vollstaendig():
    """24 Fensterzeilen (2 Erzeuger × 4 Abfälle × 3 Sätze), 21 + 13 + 13 Welten, 3 Zählzeilen je Satz."""
    assert len(DATEN["k"]) == 24
    assert {s: len(E.welten_satz(s)) for s in "ABC"} == {"A": 21, "B": 13, "C": 13}
    assert len(DATEN["z"]) == 9
    assert E.saetze_mit_daten() == ("A", "B", "C")
    for v in DATEN["w"].values():
        for name in ("A*", "F*", "A0"):
            r = v["res"][name]
            assert all(math.isfinite(r[k]) for k in ("prozent", "z", "prozent_h1", "prozent_h2"))
    m = DATEN["meta"]
    assert (m["n_abstimmung"], m["n_bewertung"], m["raster_alinea"], m["raster_fest"]) == (40, 100, 49, 15)


def test_tabelle_der_welten_hat_je_zeile_die_werte_der_daten():
    t = E.tabelle_alle_welten()
    n = len(t["Erzeuger"])
    assert n == 21 and all(len(c) == n for c in t.values())
    zeile = next(i for i in range(n) if (t["Erzeuger"][i], t["Abfallmodell"][i], t["Abfall"][i], t["Speicher"][i]) == ("G2", "Schwelle", "10 %", "unbegrenzt"))
    r = w("A", "G2", "schwelle", 0.10)["res"]["A*"]
    assert t["A* abgestimmt"][zeile] == f"{V(r['prozent'])} % ({V(r['z'])})"
    assert "| G2 | Schwelle | 10 % | unbegrenzt |" in README


# ---------------------------------------------------------------- Kernfragen (Zählungen über ganze Reihen)
def test_kernfrage_1_abgestimmt_bei_bekanntem_abfall():
    for satz in "ABC":
        r = w(satz, "G2", "schwelle", 0.05)["res"]["A*"]
        assert E.urteil(r["prozent"], r["z"]) != "gewinn", satz            # Abfall 5 %: in keinem Satz erkennbar
    for d in (0.10, 0.15):
        for satz in "ABC":
            r = w(satz, "G2", "schwelle", d)["res"]["A*"]
            assert E.urteil(r["prozent"], r["z"]) == "gewinn", (satz, d)
    assert [round(w("A", "G2", "schwelle", d)["res"]["A*"]["prozent"], 1) for d in (0.05, 0.10, 0.15)] == [0.6, 17.8, 25.6]
    assert [round(w("A", "G1", "schwelle", d)["res"]["A*"]["prozent"], 1) for d in (0.10, 0.15)] == [23.6, 37.1]


def test_kernfrage_1_konstante_rate_ausnahmen_stehen_in_der_readme():
    ausnahmen = [(v["erz"], v["delta"], round(v["res"]["F*"]["prozent"], 1), round(v["res"]["F*"]["z"], 1)) for v in E.welten_satz("A") if v["res"]["F*"]["prozent"] > 1.0]
    assert sorted(ausnahmen) == [("G1", 0.10, 2.2, 1.5), ("G1", 0.15, 4.1, 2.4)]
    assert E.kriterium_f1("A")[:2] == (19, 21)
    assert [round(E.kriterium_f1(s)[2], 1) for s in "BC"] == [0.8, 0.0]
    for text in ("+2,2 % (z +1,5)", "+4,1 % (z +2,4)", "in 19 von 21 Welten höchstens +1 %"):
        assert text in README, text
    maxg2 = max(v["res"]["F*"]["prozent"] for s in "ABC" for v in E.welten_satz(s) if v["erz"] == "G2")
    assert maxg2 <= 0.8 and "höchstens +0,8 %" in README


def test_kernfrage_2_vorzeichen_der_festen_einstellung():
    """K1 je Erzeuger und Satz: G2 ohne Verstoß, G1 mit Verstößen allein beim Sollwert 0,98 (Gewinn über +2 %)."""
    assert [E.kriterium_k1(s, "G2") for s in "ABC"] == [(0, 29)] * 3
    assert [E.kriterium_k1(s, "G1") for s in "ABC"] == [(3, 29), (3, 29), (2, 29)]
    for s in "ABC":
        schlecht = [(d, k, p) for d, k, p, ok in E.k1_zeilen(s, "G1") if not ok]
        assert schlecht and all(k >= 0.98 and p > 2.0 for _, k, p in schlecht), s
    a = {d: p for d, k, p, ok in E.k1_zeilen("A", "G1") if k == 0.98}
    assert (round(a[5], 1), round(a[10], 1), round(a[15], 1)) == (4.0, 8.3, 10.6)
    assert "bei G2 0 von 87 Zeilen, bei G1 8 von 87" in README and "+4,0, +8,3 und +10,6 %" in README
    assert [E.kriterium_k2(s, "G2") for s in "ABC"] == [1, 1, 1] and max(E.kriterium_k2(s, "G1") for s in "ABC") == 2


def test_kernfrage_3_speicher_und_zeitbegrenzter_abfall():
    sp = {b: w("A", "G2", "schwelle", 0.10, b)["res"]["A*"]["prozent"] for b in ("inf", "160", "80", "40", "20")}
    assert [round(sp[b], 1) for b in ("inf", "160", "80", "40", "20")] == [17.8, 7.5, 4.3, 2.3, 0.9]
    assert all(sp[a] > sp[b] for a, b in zip(("inf", "160", "80", "40"), ("160", "80", "40", "20"), strict=True))      # der Gewinn fällt mit dem Speicher
    erk = lambda s, b: E.urteil(*(w(s, "G2", "schwelle", 0.10, b)["res"]["A*"][k] for k in ("prozent", "z"))) == "gewinn"  # noqa: E731
    assert [erk(s, "40") for s in "ABC"] == [True, True, True] and [erk(s, "20") for s in "ABC"] == [True, False, False]
    for s in "ABC":
        for d in (0.05, 0.10, 0.15):
            zb = w(s, "G2", "zeitbegrenzt", d)["res"]
            assert E.urteil(zb["A*"]["prozent"], zb["A*"]["z"]) != "gewinn" and zb["A0"]["prozent"] < 0, (s, d)
            assert zb["A0"]["z"] <= -2, (s, d)
    assert "bei 20 Fz nur in Satz A" in README
    groesster = max((w(s, "G2", "zeitbegrenzt", d)["res"]["A*"]["prozent"], s, d) for s in "ABC" for d in (0.05, 0.10, 0.15))
    assert (round(groesster[0], 1), groesster[1], groesster[2]) == (3.8, "C", 0.15)          # „höchstens +3,8 %“ in Grenzentabelle und Kernfrage 3


def test_kernfrage_4_zaehleinheit():
    z = DATEN["z"]
    g1 = [z[f"{s}|G1|0.10"]["abgestimmt_g1_bewertet_g2"] for s in "ABC"]
    assert [round(x["prozent"], 1) for x in g1] == [-11.8, -5.7, -4.3] and [round(x["z"], 1) for x in g1] == [-3.7, -1.7, -1.8]
    assert [E.urteil(x["prozent"], x["z"]) for x in g1] == ["verlust", "offen", "offen"]
    assert [E.kriterium_z1(s) for s in "ABC"] == [(3, 3)] * 3
    assert "(−11,8, −5,7, −4,3 %)" in README and "z −3,7; −1,7 und −1,8" in README
    g2 = z["A|G2|0.10"]
    assert g2["c1"] == g2["c2"] and g2["abgestimmt_g1_bewertet_g2"]["prozent"] == g2["abgestimmt_g2_bewertet_g2"]["prozent"]       # G2, Abfall 10 %: beide Gewichte wählen dieselbe Einstellung


# ---------------------------------------------------------------- Kriterien
def test_kriterien_w2_w3():
    assert [E.kriterium_w2(s) for s in "ABC"] == [(0, 42), (1, 26), (0, 26)]
    assert all(0.0 <= E.kriterium_w3(s)[0] < E.kriterium_w3(s)[1] for s in "ABC")
    assert [tuple(round(x, 1) for x in E.kriterium_w3(s)) for s in "ABC"] == [(0.0, 17.8), (0.0, 8.8), (0.0, 18.3)]
    assert [E.kriterium_w1(s) for s in "ABC"] == [(4, 5), (2, 4), (2, 4)]


# ---------------------------------------------------------------- Streuung
def test_streuung_der_haelften_und_zwischen_den_saetzen():
    diffs = [abs(v["res"]["A*"]["prozent_h1"] - v["res"]["A*"]["prozent_h2"]) for v in DATEN["w"].values()]
    assert len(diffs) == 47 and round(max(diffs), 1) == 9.3 and max(diffs) >= 3.0           # „mehrere Prozentpunkte“ im App-Text
    assert "um bis zu 9,3 Prozentpunkte" in README and "in den 47 Welten" in README
    sortiert = sorted(diffs)
    assert round((sortiert[23]), 1) == 0.4 and sum(x >= 1.0 for x in diffs) == 16          # „Median 0,4 Prozentpunkte; in 16 der 47 Welten um mindestens 1 Prozentpunkt“
    assert "Median 0,4 Prozentpunkte; in 16 der 47 Welten um mindestens 1 Prozentpunkt" in README
    g = [round(w(s, "G2", "schwelle", 0.10)["res"]["A*"]["prozent"], 1) for s in "ABC"]
    assert g == [17.8, 8.8, 18.3] and "+17,8, +8,8 und +18,3 %" in README
    assert [round(w(s, "G2", "schwelle", 0.10)["res"]["A*"]["z"], 1) for s in "ABC"][1] == 4.5


def test_abfall_5_prozent_abgestimmt_gewinnt_nicht_erkennbar():
    r = [w(s, "G2", "schwelle", 0.05)["res"]["A*"] for s in "ABC"]
    assert [round(x["prozent"], 1) for x in r] == [0.6, 0.6, 0.2] and [round(x["z"], 1) for x in r] == [1.5, 1.7, 1.4]
    assert "(+0,6, +0,6, +0,2 % mit z +1,5, +1,7, +1,4)" in README


# ---------------------------------------------------------------- Sprung gegen Anstieg und Handformel
def test_sprung_und_anstieg_stehen_so_im_text():
    h = DATEN["hand"]
    assert round(h["sprung"]["0.10|keine"], 1) == 608.2 and h["sprung"]["0.10|alinea_0.94"] == h["sprung"]["0.10|keine"]
    ohne = h["anstieg"]["0.10|keine"]
    g = lambda k: 100.0 * (ohne - h["anstieg"][f"0.10|alinea_{k}"]) / ohne  # noqa: E731
    assert [round(g(k), 1) for k in (0.88, 0.9, 0.94)] == [-49.7, -22.7, 24.2] and abs(g(0.98)) < 1e-9
    for text in ("608,2 Fz·h", "(−49,7 und −22,7 %)", "+24,2 %", "bei 0,98 dosiert sie nicht mehr"):
        assert text in README, text


def test_sprungfall_dichte_bleibt_unter_dem_sollwert():
    """README, App und Verdikt: nach dem Zusammenbruch misst Zelle 13 im Sprungfall 67,5 Fz/km, weniger als den Sollwert 70,5; ALINEA bremst deshalb nie."""
    import numpy as np
    import rmd_strecke as S
    n = int(round(1.0 / S.DT))
    r = S.simuliere(np.full(n, 6000.0), np.full(n, 1800.0), ("alinea", 200.0, 0.94), 0.10, "schwelle", p_haupt=0.8, verlauf=True)
    z = r["verlauf"]
    nach = [d for d, t in zip(z["dichte"], z["t"]) if 3.0 <= t <= 60.0]
    assert nach and min(nach) == pytest.approx(67.5) and max(z["dichte"]) == pytest.approx(67.5)
    assert 0.94 * S.RHO_C == pytest.approx(70.5) and r["rate_min"] == S.RATE_MAX
    for text in (README, E.verdikt_sprung_anstieg(DATEN["hand"])[1], (WURZEL / "app.py").read_text(encoding="utf-8")):
        assert "67,5 Fz/km" in text and "70,5 Fz/km" in text
        assert "bevor die gemessene Dichte" not in text


def test_anstieg_sollwert_098_wird_vor_dem_zusammenbruch_nicht_erreicht():
    """App zu Experiment 2: im Anstiegsbeispiel (Abfall 10 %, K_R 50) bleibt die Dichte bei Sollwert 0,98 darunter; nach dem Zusammenbruch misst Zelle 13 (1 − δ) ρ_c."""
    import rmd_nachfrage as N
    import rmd_strecke as S
    a = N.trapez_nachfrage(0.55, 1.04, 1 / 3, 1.0, 0.5, 1800.0 / 7800.0)
    r = S.simuliere(a["haupt"], a["rampe"], ("alinea", 50.0, 0.98), 0.10, "schwelle", p_haupt=a["p"], verlauf=True)
    z = r["verlauf"]
    assert any(z["abfall"]) and r["rate_min"] == S.RATE_MAX
    assert max(z["dichte"]) < 0.98 * S.RHO_C
    assert z["dichte"][z["abfall"].index(True) + 1] == pytest.approx(0.9 * S.RHO_C)


def test_handformel_spalte_nennt_ihre_nachfrage():
    """Die Spalte „Handformel %“ rechnet mit der Rechtecknachfrage 7800 Fz/h, nicht mit den Profilen; README und App sagen das."""
    from rmd_handformel import gewinn_prozent
    spalte = E.tabelle_fenster(10)["Handformel %"]
    assert spalte == [E.vz(gewinn_prozent(7800.0, 0.10, k)) for k, _ in E.fenster_zeilen("G2", 10)]
    for text in (README, (WURZEL / "app.py").read_text(encoding="utf-8")):
        assert "Rechtecknachfrage von 7800 Fz/h" in text


def test_handformel_zahlen_im_text():
    from fractions import Fraction as Fr
    assert H.flaeche(Fr(7800), Fr(6750)) == Fr(1820, 3) and round(float(Fr(1820, 3)), 2) == 606.67
    g = H.gewinn(Fr(7800), Fr(1, 10), Fr(94, 100))
    assert round(float(g), 2) == 191.77 and round(H.gewinn_prozent(Fr(7800), Fr(1, 10), Fr(94, 100)), 1) == 31.6
    for text in ("1820/3 = 606,67 Fz·h", "191,77 Fz·h (31,6 %)", "+31,6 %"):
        assert text in README, text


# ---------------------------------------------------------------- feste Zahlen der Modellbeschreibung
def test_modellzahlen_der_readme_sind_die_des_codes():
    import rmd_constants as C
    import rmd_regler as R
    import rmd_strecke as S
    assert (S.Q_CAP, S.RHO_C, S.ZELLEN, S.EINFAEDEL, S.MESS) == (7500.0, 75.0, 24, 12, 13)
    assert tuple(C.DELTA_WAHL) == (0, 5, 10, 15) and S.ZB_SCHRITTE == 90
    assert len(R.RASTER_ALINEA) == 49 and len(R.RASTER_FEST) == 15
    assert tuple(C.SPEICHER_WAHL) == (20, 40, 80, 160, 0)
    for text in ("Zelle 12 (von 0 an gezählt)", "Gemessen wird in Zelle 13", "20, 40, 80, 160 oder unbegrenzt", "höchstens 90 Schritte, also 15 Minuten", "0,5 und 0,9", "200 bis 1800 Fz/h"):
        assert text in README, text
    assert min(C.PRESETS[n]["kappa"] for n in C.PRESETS) == 0.88 and C.K_R_FEST == 200.0


def test_ohne_abfall_verliert_jeder_sollwert_unter_eins_und_g1_liegt_ueber_g2():
    """Aussagen der Kernfrage 2 und der Grenzentabelle über ganze Reihen: Abfall 0 → jeder Sollwert unter 1 verliert (erkennbar) in allen Sätzen und bei beiden Erzeugern;
    bei Abfall 10 % liegt der Gewinn von G1 in jedem Satz um mindestens 5 Prozentpunkte über dem von G2."""
    for s in "ABC":
        for erz in ("G2", "G1"):
            for k, v in E.fenster_zeilen(erz, 0, s):
                if k < 1.0:
                    assert E.urteil(v["prozent"], v["z"]) == "verlust", (s, erz, k)
    for s in "ABC":
        g1, g2 = (w(s, e, "schwelle", 0.10)["res"]["A*"]["prozent"] for e in ("G1", "G2"))
        assert g1 - g2 >= 5.0, s


def test_umschlag_der_festen_einstellung_liegt_zwischen_090_und_092():
    """App-Text zu Experiment 2: „in der Strecke liegt der Umschlag zwischen 0,90 und 0,92“ (Abfall 10 %): erster erkennbarer Gewinn bei 0,92, bei 0,90 keiner, in allen Sätzen und bei beiden Erzeugern."""
    for s in "ABC":
        for erz in ("G2", "G1"):
            z = dict(E.fenster_zeilen(erz, 10, s))
            assert E.urteil(z[0.9]["prozent"], z[0.9]["z"]) != "gewinn", (s, erz)
            assert E.urteil(z[0.92]["prozent"], z[0.92]["z"]) == "gewinn", (s, erz)
