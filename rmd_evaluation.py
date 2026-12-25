"""Kennzahlen, Verdikt-Logik (reine Funktionen) und Zugriff auf die eingefrorenen Messreihen (`data/rmd_messung.json`).

Zähleinheit überall: Fahrzeugstunden Verzögerung (Fz·h) = Zeit auf der Strecke plus Zugangsschlange plus Auffahrtsschlange minus Freifahrtzeit, jeder Fahrer gleich gewichtet;
bei Gewicht 2 zählt die Wartezeit auf der Auffahrt doppelt. „%“ = Summe der Gewinne ÷ Summe der Verzögerung ohne Dosierung über die Profile. Gewinn gepaart je Profil
(gleiche Nachfrage mit und ohne Dosierung), z = mittlerer Gewinn ÷ Standardfehler. Ab |z| ≥ 2 gilt ein Gewinn oder Verlust als erkennbar (Kriterium vorab, nie geändert)."""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import rmd_constants as C
import rmd_nachfrage as N
import rmd_regler as R
import rmd_strecke as S

DATEN = Path(__file__).resolve().parent / "data" / C.DATEI_MESSUNG


# ---------------------------------------------------------------- Formatierung
def dez(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma; das Minuszeichen ist das typografische (−); eine auf null gerundete Zahl bekommt kein Vorzeichen (kein „−0,0“)."""
    s = f"{x:.{stellen}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace(".", ",").replace("-", "−")


def vz(x: float, stellen: int = 1) -> str:
    """Zahl mit Vorzeichen (+/−) und Dezimalkomma (auf null gerundet: „+0,0“)."""
    s = dez(x, stellen)
    return s if s.startswith("−") else "+" + s


def speicher_text(speicher: int) -> str:
    return "unbegrenzt" if speicher == 0 else f"{speicher} Fz"


# ---------------------------------------------------------------- Messreihen
@lru_cache(maxsize=1)
def laden() -> dict:
    """Eingefrorene Messreihen (tools/rmd_make_tables.py)."""
    with open(DATEN, encoding="utf-8") as f:
        return json.load(f)


def welt_schluessel(satz: str, erzeuger: str, modus: str, delta_prozent: int, speicher: int) -> str:
    return f"{satz}|{erzeuger}|{modus}|{delta_prozent / 100:.2f}|{'inf' if speicher == 0 else speicher}"


def welt_gefroren(s, satz: str = "A"):
    """Zeile der abgestimmten Reihe zur Welt der Seitenleiste (Schwelle usw., Speicher, Erzeuger), sonst None; Gewicht 1 gilt, Gewicht 2 steht in der Zähleinheit-Tabelle."""
    return laden()["w"].get(welt_schluessel(satz, s.erzeuger, s.modus, s.delta, s.speicher))


def fenster_gefroren(erzeuger: str, delta_prozent: int, satz: str = "A"):
    return laden()["k"].get(f"{satz}|{erzeuger}|{delta_prozent / 100:.2f}")


# ---------------------------------------------------------------- Urteil
def urteil(prozent: float, z: float) -> str:
    """„gewinn“ (z ≥ 2 und Gewinn), „verlust“ (z ≤ −2 und Verlust) oder „offen“ (Unterschied nicht erkennbar); bei unbestimmtem Prozentwert „offen“."""
    if prozent != prozent:
        return "offen"
    if z >= C.SCHWELLE_Z and prozent > 0:
        return "gewinn"
    if z <= -C.SCHWELLE_Z and prozent < 0:
        return "verlust"
    return "offen"


# ---------------------------------------------------------------- Live-Rechnung (Experiment 1)
@dataclass(frozen=True)
class Settings:
    erzeuger: str = C.DEFAULT_ERZEUGER
    delta: int = C.DEFAULT_DELTA            # Prozent
    modus: str = C.DEFAULT_MODUS
    speicher: int = C.DEFAULT_SPEICHER      # Fz, 0 = unbegrenzt
    gewicht: int = C.DEFAULT_GEWICHT
    kappa: float = C.DEFAULT_KAPPA
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class Analyse:
    n: int
    ueberlastet: int            # Profile mit Verzögerung ohne Dosierung > 0,5 Fz·h
    ohne: float                 # mittlere Zielgröße ohne Dosierung (Fz·h je Profil)
    mit: float
    st: dict                    # R.statistik: mittel, se, z, prozent, gewinne, verluste, n
    ohne_strecke: float
    ohne_auffahrt: float
    mit_strecke: float
    mit_auffahrt: float
    beispiel: int               # Index des gezeigten Profils (das erste überlastete)
    verlauf_ohne: dict
    verlauf_mit: dict


def regler_a0(kappa: float):
    return ("alinea", C.K_R_FEST, float(kappa))


def speicher_wert(speicher: int) -> float:
    return math.inf if speicher == 0 else float(speicher)


def analyse_live(s: Settings, n: int = C.N_LIVE_E1) -> Analyse:
    """40 Profile aus dem Zufalls-Seed der Seitenleiste: ohne Dosierung gegen die feste Einstellung (K_R 200, Sollwert κ), gepaart je Profil."""
    profile = N.zeichne_satz(s.erzeuger, s.seed, n)
    d, b = s.delta / 100.0, speicher_wert(s.speicher)
    basis = [R.lauf(p, ("keine",), d, s.modus, b) for p in profile]
    mit = [R.lauf(p, regler_a0(s.kappa), d, s.modus, b) for p in profile]
    g, bw = R.gewinne(basis, mit, float(s.gewicht))
    st = R.statistik(g, bw)
    ueber = [i for i, r in enumerate(basis) if r["verzoegerung"] > 0.5]
    idx = ueber[0] if ueber else 0
    ohne_v = S.simuliere(profile[idx]["haupt"], profile[idx]["rampe"], ("keine",), d, s.modus, b, profile[idx]["p"], verlauf=True)
    mit_v = S.simuliere(profile[idx]["haupt"], profile[idx]["rampe"], regler_a0(s.kappa), d, s.modus, b, profile[idx]["p"], verlauf=True)
    m = lambda rs, f: sum(r[f] for r in rs) / len(rs)  # noqa: E731
    return Analyse(n, len(ueber), float(bw.mean()), float((bw - g).mean()), st, m(basis, "strecke"), m(basis, "auffahrt"), m(mit, "strecke"), m(mit, "auffahrt"), idx, ohne_v, mit_v)


def fenster_live(s: Settings, kappas=R.KAPPA_LIVE, n: int = C.N_LIVE_E2):
    """Experiment 2 live: Gewinn der festen Einstellung über den Sollwert auf `n` Profilen (Welt der Seitenleiste, Gewicht 1). Rückgabe [(κ, Prozent, z)]."""
    profile = N.zeichne_satz(s.erzeuger, s.seed, n)
    d, b = s.delta / 100.0, speicher_wert(s.speicher)
    basis = [R.lauf(p, ("keine",), d, s.modus, b) for p in profile]
    zeilen = []
    for k in kappas:
        mit = [R.lauf(p, regler_a0(k), d, s.modus, b) for p in profile]
        g, bw = R.gewinne(basis, mit, 1.0)
        st = R.statistik(g, bw)
        zeilen.append((k, st["prozent"], st["z"]))
    return zeilen


# ---------------------------------------------------------------- Verdikte (reine Funktionen: (Art, Text))
def verdikt_live(a: Analyse, s: Settings):
    """Experiment 1, Live-Teil: Gewinn der festen Einstellung gegen keine Dosierung (40 Profile; z nur Richtwert)."""
    zusatz = (f" Welt: Abfall {s.delta} % ({C.MODUS_NAMEN[s.modus]}), Auffahrtsspeicher {speicher_text(s.speicher)}, Erzeuger {s.erzeuger}, Gewicht {s.gewicht}, "
              f"n = {a.n} Profile, z nur Richtwert (belegt ist die eingefrorene Reihe mit 100 Profilen).")
    if a.ueberlastet == 0 and a.st["prozent"] != a.st["prozent"]:
        return "info", "In diesen Profilen entsteht ohne Dosierung keine Verzögerung: Es gibt nichts zu gewinnen." + zusatz
    st = a.st
    kern = f"Die feste Einstellung (K_R {dez(C.K_R_FEST, 0)}, Sollwert {dez(s.kappa, 2)}) verändert die Verzögerung um **{vz(st['prozent'])} %** (z = {dez(st['z'])}; positiv ist ein Gewinn)."
    u = urteil(st["prozent"], st["z"])
    lage = f" Zum Vergleich: 1 − Abfall = {dez(1 - s.delta / 100, 2)}; der Sollwert liegt {'darüber' if s.kappa > 1 - s.delta / 100 + 1e-9 else ('darunter' if s.kappa < 1 - s.delta / 100 - 1e-9 else 'darauf')}."
    if u == "gewinn":
        return "success", f"{kern} Gewinn erkennbar.{lage}{zusatz}"
    if u == "verlust":
        return "warning", f"{kern} Verlust erkennbar.{lage}{zusatz}"
    return "info", f"{kern} Kein erkennbarer Unterschied (|z| < 2).{lage}{zusatz}"


# ---------------------------------------------------------------- Experiment 2: das Sollwert-Fenster
def fenster_zeilen(erzeuger: str, delta_prozent: int, satz: str = "A") -> list[tuple[float, dict]]:
    """Eingefrorene Zeilen der festen Einstellung (K_R 200, Schwelle, unbegrenzter Speicher): [(κ, Statistik)] in aufsteigender Reihenfolge."""
    z = fenster_gefroren(erzeuger, delta_prozent, satz)
    return sorted(((float(k), v) for k, v in z["kappa"].items()), key=lambda t: t[0])


def kappa_liste(zeilen, art: str) -> list[float]:
    """Sollwerte, bei denen die Einstellung einen erkennbaren Gewinn (art 'gewinn') oder Verlust ('verlust') hat."""
    return [k for k, v in zeilen if urteil(v["prozent"], v["z"]) == art]


def liste_text(werte) -> str:
    return ", ".join(dez(k, 2) for k in werte) if werte else "bei keinem"


def fenster_serien(delta_prozent: int):
    """Daten der Abbildung: Serien der festen Einstellung (G2, G1, Satz A) und die Handformel über κ."""
    serien = []
    for erz, farbe in (("G2", C.COLOR_FEST), ("G1", C.COLOR_ABGESTIMMT)):
        z = fenster_zeilen(erz, delta_prozent)
        serien.append((f"Strecke, Erzeuger {erz} (100 Profile)", [k for k, _ in z], [v["prozent"] for k, v in z], farbe))
    ks = [round(0.86 + 0.01 * i, 2) for i in range(15)]
    from rmd_handformel import gewinn_prozent
    return serien, (ks, [gewinn_prozent(7800.0, delta_prozent / 100.0, k) for k in ks])


def tabelle_fenster(delta_prozent: int) -> dict:
    g2, g1 = fenster_zeilen("G2", delta_prozent), fenster_zeilen("G1", delta_prozent)
    from rmd_handformel import gewinn_prozent
    return {
        "Sollwert κ": [dez(k, 2) for k, _ in g2],
        "G2: Gewinn % (z)": [f"{vz(v['prozent'])} ({vz(v['z'])})" for _, v in g2],
        "G1: Gewinn % (z)": [f"{vz(v['prozent'])} ({vz(v['z'])})" for _, v in g1],
        "Handformel %": [vz(gewinn_prozent(7800.0, delta_prozent / 100.0, k)) for k, _ in g2],
    }


def verdikt_fenster(delta_prozent: int):
    """Verdikt des Fensters: nennt für jeden Erzeuger, bei welchen Sollwerten der Gewinn erkennbar (z ≥ 2) und der Verlust erkennbar (z ≤ −2) ist, aus den eingefrorenen Reihen."""
    d = delta_prozent / 100.0
    teile = []
    for erz in ("G2", "G1"):
        z = fenster_zeilen(erz, delta_prozent)
        teile.append(f"{erz}: erkennbarer Gewinn bei κ = {liste_text(kappa_liste(z, 'gewinn'))}, erkennbarer Verlust bei κ = {liste_text(kappa_liste(z, 'verlust'))}")
    kopf = (f"Abfall {delta_prozent} %, 1 − Abfall = {dez(1 - d, 2)} (Handformel: Gewinn genau für κ > {dez(1 - d, 2)}; Schwelle, unbegrenzter Speicher, 100 Profile je Erzeuger, K_R {dez(C.K_R_FEST, 0)}). ")
    return "info", kopf + "; ".join(teile) + ". Erkennbar heißt |z| ≥ 2; bei Sollwerten nahe 1 verschwindet der Gewinn (G2) oder schrumpft (G1); im Anstiegsbeispiel (unten, Abfall 10 %, K_R 50) erreicht die Dichte den Sollwert 0,98 vor dem Zusammenbruch nicht und liegt danach darunter."


def verdikt_fenster_live(zeilen, delta_prozent: int, s: Settings):
    """Verdikt der Live-Messung (12 Profile je Sollwert, z nur Richtwert)."""
    z = [(k, {"prozent": p, "z": zz}) for k, p, zz in zeilen]
    gew, ver = kappa_liste(z, "gewinn"), kappa_liste(z, "verlust")
    return "info", (f"Live, {C.N_LIVE_E2} Profile ({s.erzeuger}, Abfall {delta_prozent} %, {C.MODUS_NAMEN[s.modus]}, Speicher {speicher_text(s.speicher)}): erkennbarer Gewinn bei κ = {liste_text(gew)}, "
                    f"erkennbarer Verlust bei κ = {liste_text(ver)} (|z| ≥ 2, z nur Richtwert bei n = {C.N_LIVE_E2}; 1 − Abfall = {dez(1 - delta_prozent / 100.0, 2)}).")


# ---------------------------------------------------------------- Sprung gegen Anstieg (Handbeispiel)
def sprung_anstieg() -> dict:
    return laden()["hand"]


def tabelle_sprung_anstieg(h: dict) -> dict:
    s, a = h["sprung"], h["anstieg"]
    zeilen = [("Sprung", "ohne Dosierung", s["0.10|keine"], s["0.10|keine"]), ("Sprung", "ALINEA K_R 200, κ 0,94", s["0.10|alinea_0.94"], s["0.10|keine"]),
              ("Anstieg", "ohne Dosierung", a["0.10|keine"], a["0.10|keine"])]
    zeilen += [("Anstieg", f"ALINEA K_R 50, κ {dez(k, 2)}", a[f"0.10|alinea_{k}"], a["0.10|keine"]) for k in (0.88, 0.90, 0.92, 0.94, 0.96, 0.98)]
    return {"Nachfrage": [z[0] for z in zeilen], "Einstellung": [z[1] for z in zeilen], "Verzögerung (Fz·h)": [dez(z[2], 1) for z in zeilen],
            "gegen ohne Dosierung (%)": ["–" if z[2] == z[3] else vz(100.0 * (z[3] - z[2]) / z[3]) for z in zeilen]}


def verdikt_sprung_anstieg(h: dict):
    s, a = h["sprung"], h["anstieg"]
    g = lambda k: 100.0 * (a["0.10|keine"] - a[f"0.10|alinea_{k}"]) / a["0.10|keine"]  # noqa: E731
    gleich = abs(s["0.10|alinea_0.94"] - s["0.10|keine"]) < 1e-6
    return "info", (
        f"Bei der Sprungnachfrage {'liefert' if gleich else 'liefert nicht'} ALINEA dieselbe Verzögerung wie ohne Dosierung ({dez(s['0.10|keine'], 1)} Fz·h): nach dem Zusammenbruch misst die Zelle hinter der Einfädelung (1 − 0,10) · 75 = 67,5 Fz/km, weniger als den Sollwert 0,94 · 75 = 70,5 Fz/km, deshalb bremst ALINEA nicht. "
        f"Beim langsamen Anstieg (Abfall 10 %, 1 − Abfall = 0,90) ändert ALINEA die Verzögerung bei κ 0,88 um {vz(g(0.88))} %, bei 0,92 um {vz(g(0.92))} %, bei 0,94 um {vz(g(0.94))} % und bei 0,98 um {vz(g(0.98))} % "
        "(positiv: Gewinn)."
    )


# ---------------------------------------------------------------- Experiment 1: eingefrorene Welten (abgestimmt gegen fest)
def einstellung_text(c) -> str:
    c = list(c)
    if c[0] == "fest":
        return "nie dosieren (Rate 1800 Fz/h)" if c[1] >= S.RATE_MAX else f"konstante Rate {dez(c[1], 0)} Fz/h"
    if c[1] == R.NULLREGLER[1] and c[2] == R.NULLREGLER[2]:
        return "nie dosieren (Nullregler)"
    return f"ALINEA K_R {dez(c[1], 0)}, κ {dez(c[2], 2)}"


def stat_text(st: dict) -> tuple[str, str]:
    """(Gewinn in % mit Vorzeichen, z mit Vorzeichen) einer Statistik."""
    return vz(st["prozent"]), vz(st["z"])


def hinweis_nicht_eingefroren(s: Settings) -> str:
    return (f"Für diese Welt (Erzeuger {s.erzeuger}, Abfall {s.delta} %, {C.MODUS_NAMEN[s.modus]}, Speicher {speicher_text(s.speicher)}, Gewicht {s.gewicht}) gibt es keine eingefrorene abgestimmte Reihe: "
            "die Live-Rechnung der festen Einstellung oben gilt trotzdem. Eingefroren sind die Welten in der Tabelle unter den Kernfragen.")


def tabelle_welt(s: Settings):
    """Eingefrorene Zeilen zur Welt der Seitenleiste oder None. Gewicht 1: A*, konstante Rate F*, A0 aus der Reihe. Gewicht 2: nur die drei Zähleinheit-Welten (Schwelle, unbegrenzt)."""
    if s.gewicht == 2:
        z = laden()["z"].get(f"A|{s.erzeuger}|{s.delta / 100:.2f}") if (s.modus == "schwelle" and s.speicher == 0) else None
        if z is None:
            return None
        zeilen = [("abgestimmt auf Gewicht 1", z["c1"], z["abgestimmt_g1_bewertet_g2"]), ("neu abgestimmt auf Gewicht 2", z["c2"], z["abgestimmt_g2_bewertet_g2"])]
        row = {"res": {"A*": z["abgestimmt_g2_bewertet_g2"] | {"einstellung": z["c2"], "am_rand": False}}, "z": z}
        balken = [(n, st["prozent"], f"z {vz(st['z'])}", C.COLOR_ABGESTIMMT if i else C.COLOR_FEST) for i, (n, c, st) in enumerate(zeilen)]
        return {"row": row, "balken": balken, "zeilen": {"Einstellung (Gewicht 2 bewertet)": [n for n, _, _ in zeilen], "gewählt": [einstellung_text(c) for _, c, _ in zeilen],
                                                         "Gewinn %": [vz(st["prozent"]) for _, _, st in zeilen], "z": [vz(st["z"]) for _, _, st in zeilen]}}
    row = welt_gefroren(s)
    if row is None:
        return None
    namen = (("A*", "abgestimmt (ALINEA)", C.COLOR_ABGESTIMMT), ("F*", "abgestimmt (konstante Rate)", C.COLOR_OHNE), ("A0", "feste Einstellung K_R 200, κ 0,94", C.COLOR_FEST))
    zeilen = {"Einstellung": [n[1] for n in namen], "gewählt": [einstellung_text(row["res"][n[0]]["einstellung"]) for n in namen],
              "Gewinn %": [vz(row["res"][n[0]]["prozent"]) for n in namen], "z": [vz(row["res"][n[0]]["z"]) for n in namen],
              "am Rand des Rasters": ["ja" if row["res"][n[0]]["am_rand"] else "nein" for n in namen]}
    balken = [(n[1], row["res"][n[0]]["prozent"], f"z {vz(row['res'][n[0]]['z'])}", n[2]) for n in namen]
    return {"row": row, "balken": balken, "zeilen": zeilen}


def verdikt_welt(row: dict, s: Settings):
    """Verdikt der eingefrorenen Welt: nur aus dem Gewinn der abgestimmten Einstellung A* (nicht aus ihrem Namen)."""
    a = row["res"]["A*"]
    u = urteil(a["prozent"], a["z"])
    rand = " Die Wahl liegt am Rand des Rasters." if a.get("am_rand") else ""
    abfall = "bekanntem, auf 15 Minuten je Stau begrenztem Abfall" if s.modus == "zeitbegrenzt" else "bekanntem, anhaltendem Abfall"
    bedingung = f" Gilt bei {abfall} und nur in dieser Welt; die Streuung zwischen zwei Bewertungshälften kann mehrere Prozentpunkte betragen."
    wahl = einstellung_text(a["einstellung"])
    if u == "gewinn":
        return "success", f"Abgestimmt ({wahl}) spart die Dosierung {vz(a['prozent'])} % der Verzögerung (z = {dez(a['z'])}, 100 Bewertungsprofile).{rand}{bedingung}"
    if u == "verlust":
        return "warning", f"Auch abgestimmt ({wahl}) verliert die Dosierung {dez(abs(a['prozent']))} % der Verzögerung (z = {dez(a['z'])}, 100 Bewertungsprofile).{rand}{bedingung}"
    return "info", f"Abgestimmt ({wahl}) ist kein Gewinn erkennbar: {vz(a['prozent'])} % (z = {dez(a['z'])}, |z| < 2, 100 Bewertungsprofile).{rand}{bedingung}"


def tabelle_alle_welten() -> dict:
    """Alle Welten des Satzes A: Erzeuger, Modell, Abfall, Speicher, Verzögerung ohne Dosierung und Gewinne von A*, F*, A0 (z)."""
    welten = sorted(((k, v) for k, v in laden()["w"].items() if k.startswith("A|")), key=lambda t: (t[1]["erz"], t[1]["modus"], t[1]["delta"], -1 if t[1]["speicher"] == "inf" else int(t[1]["speicher"])))
    sp = lambda x: "unbegrenzt" if x == "inf" else f"{x} Fz"  # noqa: E731
    return {
        "Erzeuger": [v["erz"] for _, v in welten], "Abfallmodell": [C.MODUS_NAMEN[v["modus"]] for _, v in welten], "Abfall": [f"{round(v['delta'] * 100)} %" for _, v in welten],
        "Speicher": [sp(v["speicher"]) for _, v in welten], "ohne Dosierung (Fz·h je Profil)": [dez(v["ohne"]) for _, v in welten],
        "A* abgestimmt": [f"{vz(v['res']['A*']['prozent'])} % ({vz(v['res']['A*']['z'])})" for _, v in welten],
        "konstante Rate": [f"{vz(v['res']['F*']['prozent'])} % ({vz(v['res']['F*']['z'])})" for _, v in welten],
        "feste Einstellung A0": [f"{vz(v['res']['A0']['prozent'])} % ({vz(v['res']['A0']['z'])})" for _, v in welten],
    }


def fussnote_welten() -> str:
    m = laden()["meta"]
    return (f"Satz A: Abstimmung auf {m['n_abstimmung']} Profilen, Bewertung auf {m['n_bewertung']} anderen Profilen (zwei Hälften zu 50), getrennte Zufalls-Seeds; Raster {m['raster_alinea']} ALINEA-Kandidaten und {m['raster_fest']} konstante Raten. "
            "A* = abgestimmtes ALINEA, konstante Rate = beste feste Rate, A0 = feste Einstellung K_R 200, κ 0,94 ohne Neuabstimmung. Gewinn in % der Verzögerung ohne Dosierung (Summe Gewinn ÷ Summe ohne Dosierung); z in Klammern.")


# ---------------------------------------------------------------- Kriterien (vorab festgelegt, tools/rmd_make_tables.py) und Kernfragen
SAETZE = ("A", "B", "C")


def w_zeile(satz: str, erzeuger: str, modus: str, delta: float, speicher):
    """Zeile der abgestimmten Reihe (Speicher: Zahl oder "inf"); None, wenn die Welt in diesem Satz nicht gemessen wurde."""
    return laden()["w"].get(f"{satz}|{erzeuger}|{modus}|{delta:.2f}|{speicher}")


def w_text(zeile, name: str = "A*") -> str:
    """„+17,8 % (z +4,4)“ einer Welt und Einstellung."""
    r = zeile["res"][name]
    return f"{vz(r['prozent'])} % (z {vz(r['z'])})"


def k1_zeilen(satz: str, erzeuger: str) -> list[tuple[int, float, float, bool]]:
    """Geprüfte Zeilen von K1: (Abfall in %, Sollwert κ, Gewinn in %, Muster eingehalten). Verlust (z ≤ −2) bei κ < 1 − δ − 0,02; Gewinn (z ≥ 2) bei κ in [1 − δ + 0,03; 0,96];
    bei κ ≥ 0,98 höchstens +2 % Gewinn."""
    out = []
    for d in (0, 5, 10, 15):
        for k, v in fenster_zeilen(erzeuger, d, satz):
            abstand = round(k - (1 - d / 100.0), 2)
            u = urteil(v["prozent"], v["z"])
            if abstand < -0.02:
                out.append((d, k, v["prozent"], u == "verlust"))
            elif abstand >= 0.03 and k <= 0.96:
                out.append((d, k, v["prozent"], u == "gewinn"))
            elif k >= 0.98:
                out.append((d, k, v["prozent"], v["prozent"] <= 2.0))
    return out


def kriterium_k1(satz: str, erzeuger: str) -> tuple[int, int]:
    """K1: Vorzeichen der festen Einstellung folgt κ − (1 − δ). Rückgabe (Zahl der Verstöße, Zahl der geprüften Zeilen) über Abfall 0 / 5 / 10 / 15 %."""
    z = k1_zeilen(satz, erzeuger)
    return sum(not ok for *_, ok in z), len(z)


def kriterium_k2(satz: str, erzeuger: str) -> int:
    """K2: Zahl der Sollwerte mit erkennbarem Gewinn (z ≥ 2) bei Abfall 5 % (verlangt: höchstens zwei)."""
    return len(kappa_liste(fenster_zeilen(erzeuger, 5, satz), "gewinn"))


def welten_satz(satz: str) -> list[dict]:
    return [v for k, v in laden()["w"].items() if k.startswith(f"{satz}|")]


def kriterium_w1(satz: str) -> tuple[int, int]:
    """W1: in den Welten mit Abfall ≥ 10 % und Speicher 40 oder 20 Fz hat A* einen erkennbaren Gewinn: (k, m)."""
    w = [v for v in welten_satz(satz) if v["delta"] >= 0.10 - 1e-9 and v["speicher"] in ("40", "20")]
    return sum(urteil(v["res"]["A*"]["prozent"], v["res"]["A*"]["z"]) == "gewinn" for v in w), len(w)


def kriterium_w2(satz: str) -> tuple[int, int]:
    """W2: Abstimmungen (A* und konstante Rate) am Rand des Rasters: (am Rand, alle)."""
    w = welten_satz(satz)
    return sum(v["res"][n]["am_rand"] for v in w for n in ("A*", "F*")), 2 * len(w)


def kriterium_w3(satz: str):
    """W3: Gewinn von A* bei zeitbegrenztem Abfall 10 % gegen Schwelle 10 % (G2, unbegrenzter Speicher): (zeitbegrenzt, Schwelle) in %."""
    zb, sw = w_zeile(satz, "G2", "zeitbegrenzt", 0.10, "inf"), w_zeile(satz, "G2", "schwelle", 0.10, "inf")
    return zb["res"]["A*"]["prozent"], sw["res"]["A*"]["prozent"]


def kriterium_z1(satz: str) -> tuple[int, int]:
    """Z1: auf Gewicht 2 neu abgestimmt hat die Einstellung bei Gewicht 2 einen Gewinn ≥ 0 (z ≥ −2): (k, m)."""
    z = [v for k, v in laden()["z"].items() if k.startswith(f"{satz}|")]
    return sum(v["abgestimmt_g2_bewertet_g2"]["z"] >= -C.SCHWELLE_Z for v in z), len(z)


def kriterium_f1(satz: str) -> tuple[int, int, float]:
    """F1: Gewinn der konstanten Rate höchstens +1 %: (Welten, die das einhalten, alle Welten, größter Gewinn in %)."""
    w = welten_satz(satz)
    return sum(v["res"]["F*"]["prozent"] <= 1.0 for v in w), len(w), max(v["res"]["F*"]["prozent"] for v in w)


def saetze_mit_daten() -> tuple[str, ...]:
    return tuple(s for s in SAETZE if any(k.startswith(f"{s}|") for k in laden()["w"]))


def _a(satz, gen, modus, delta, speicher, name="A*"):
    z = w_zeile(satz, gen, modus, delta, speicher)
    return None if z is None else z["res"][name]


def _anzahl_gewinn(gen, modus, delta, speicher, name="A*") -> tuple[int, int]:
    """In wie vielen der Sätze mit Daten hat die Einstellung in dieser Welt einen erkennbaren Gewinn? (k, m)"""
    r = [_a(s, gen, modus, delta, speicher, name) for s in saetze_mit_daten()]
    r = [x for x in r if x is not None]
    return sum(urteil(x["prozent"], x["z"]) == "gewinn" for x in r), len(r)


def kernfragen() -> list[tuple[str, str]]:
    """Die vier Kernfragen als [(Art, Text)], aus den eingefrorenen Reihen gebildet (Zahlen: Satz A; Kreuzproben B und C als Zählung)."""
    A = "A"
    s_inf = "inf"
    f1 = kriterium_f1(A)
    z = laden()["z"]
    # 1. abgestimmt, bekannter Abfall
    g2 = {d: _a(A, "G2", "schwelle", d, s_inf) for d in (0.05, 0.10, 0.15)}
    g1 = {d: _a(A, "G1", "schwelle", d, s_inf) for d in (0.10, 0.15)}
    t = lambda r: f"{vz(r['prozent'])} % (z {vz(r['z'])})"  # noqa: E731
    k10, m10 = _anzahl_gewinn("G2", "schwelle", 0.10, s_inf)
    k15, m15 = _anzahl_gewinn("G2", "schwelle", 0.15, s_inf)
    k5, m5 = _anzahl_gewinn("G2", "schwelle", 0.05, s_inf)
    ausnahmen = [v for v in welten_satz(A) if v["res"]["F*"]["prozent"] > 1.0]
    ausnahmen_text = "; ".join(f"{v['erz']}, {C.MODUS_NAMEN[v['modus']]}, Abfall {round(v['delta'] * 100)} %, Speicher {speicher_text(0 if v['speicher'] == 'inf' else int(v['speicher']))}: {w_text(v, 'F*')}" for v in ausnahmen)
    sat_text = ", ".join(f"Satz {s} {vz(_a(s, 'G2', 'schwelle', 0.10, s_inf)['prozent'])} %" for s in saetze_mit_daten())
    grosst = ", ".join(f"Satz {s} {vz(kriterium_f1(s)[2])} %" for s in saetze_mit_daten() if s != A)
    kf1 = (f"**1. Wie viel gewinnt eine abgestimmte Einstellung, wenn der Abfall bekannt ist und anhält?** Schwelle, unbegrenzter Speicher, 100 Bewertungsprofile: Erzeuger G2 bei Abfall 5 % {t(g2[0.05])}, "
           f"10 % {t(g2[0.10])}, 15 % {t(g2[0.15])}; Erzeuger G1 bei 10 % {t(g1[0.10])}, 15 % {t(g1[0.15])}. In den Kreuzproben (andere Zufalls-Seeds, getrennte Abstimmung) hat die Abstimmung bei G2 und Abfall 5 % in {k5} von {m5} Sätzen, "
           f"bei 10 % in {k10} von {m10} und bei 15 % in {k15} von {m15} Sätzen einen erkennbaren Gewinn (z ≥ 2). Eine konstante Rate (ein Parameter, ohne Rückkopplung) gewinnt in Satz A in {f1[0]} von {f1[1]} Welten höchstens +1 %"
           + (f"; die Ausnahmen in Satz A: {ausnahmen_text}" if ausnahmen else "") + f". Der größte Gewinn der konstanten Rate in den anderen Sätzen: {grosst}. "
           f"Gilt nur bei bekanntem, anhaltendem Abfall; die Prozentzahlen hängen am Erzeuger und am Satz (G2, Schwelle, Abfall 10 %, unbegrenzter Speicher: {sat_text}).")
    # 2. feste Einstellung
    sz = saetze_mit_daten()
    k1 = {gen: [kriterium_k1(s, gen) for s in sz] for gen in ("G2", "G1")}
    z10 = {k: v for k, v in fenster_zeilen("G2", 10)}
    z0 = {k: v for k, v in fenster_zeilen("G2", 0)}
    ok = {gen: (sum(b - a for a, b in k1[gen]), sum(b for _, b in k1[gen])) for gen in k1}
    g1_bad = [(s, d, k, p) for s in sz for d, k, p, gut in k1_zeilen(s, "G1") if not gut]
    g1_ort = "alle beim Sollwert 0,98 mit Gewinn über +2 %" if g1_bad and all(k >= 0.98 for _, _, k, _ in g1_bad) else "nicht alle beim Sollwert 0,98"
    g1_max = max(p for *_, p in g1_bad) if g1_bad else 0.0
    kf2 = (f"**2. Wovon hängt das Vorzeichen der festen Einstellung ab?** Vom Sollwert im Verhältnis zu 1 − Abfall. Erzeuger G2, Abfall 10 % (1 − Abfall = 0,90): Sollwert 0,88 {vz(z10[0.88]['prozent'])} %, 0,90 {vz(z10[0.90]['prozent'])} %, "
           f"0,92 {vz(z10[0.92]['prozent'])} %, 0,95 {vz(z10[0.95]['prozent'])} %, 0,98 {vz(z10[0.98]['prozent'])} %. Ohne Abfall verliert jeder gemessene Sollwert von 0,86 bis 0,98, bei 0,94 {vz(z0[0.94]['prozent'])} %. "
           f"Das Muster (Verlust unter 1 − Abfall − 0,02, Gewinn von 1 − Abfall + 0,03 bis 0,96, bei Sollwerten ab 0,98 höchstens +2 %) hält bei G2 in {ok['G2'][0]} von {ok['G2'][1]} geprüften Zeilen "
           f"(vier Abfälle, {len(sz)} Sätze), bei G1 in {ok['G1'][0]} von {ok['G1'][1]}; die {ok['G1'][1] - ok['G1'][0]} Ausnahmen bei G1 sind {g1_ort} (größter Gewinn {vz(g1_max)} %). "
           "Nur für die **feste** Einstellung, Schwelle, unbegrenzter Speicher.")
    # 3. Speicher und zeitbegrenzter Abfall
    sp = {b: _a(A, "G2", "schwelle", 0.10, b) for b in ("inf", "160", "80", "40", "20")}
    zb = {d: _a(A, "G2", "zeitbegrenzt", d, s_inf) for d in (0.05, 0.10, 0.15)}
    zb0 = {d: _a(A, "G2", "zeitbegrenzt", d, s_inf, "A0") for d in (0.05, 0.10, 0.15)}
    n40, m40 = _anzahl_gewinn("G2", "schwelle", 0.10, "40")
    n20, m20 = _anzahl_gewinn("G2", "schwelle", 0.10, "20")
    zb_alle = [(s, d) for s in sz for d in (0.05, 0.10, 0.15) if _a(s, "G2", "zeitbegrenzt", d, s_inf) is not None]
    zb_gew = sum(urteil(_a(s, "G2", "zeitbegrenzt", d, s_inf)["prozent"], _a(s, "G2", "zeitbegrenzt", d, s_inf)["z"]) == "gewinn" for s, d in zb_alle)
    zb_max_satz, zb_max_d = max(zb_alle, key=lambda sd: _a(sd[0], "G2", "zeitbegrenzt", sd[1], s_inf)["prozent"])
    zb_max = _a(zb_max_satz, "G2", "zeitbegrenzt", zb_max_d, s_inf)
    kf3 = (f"**3. Was ändern ein kleiner Auffahrtsspeicher und ein zeitbegrenzter Abfall?** Abgestimmt, G2, Schwelle, Abfall 10 %: Speicher unbegrenzt {t(sp['inf'])}, 160 Fz {t(sp['160'])}, 80 Fz {t(sp['80'])}, 40 Fz {t(sp['40'])}, 20 Fz {t(sp['20'])}. "
           f"Einen erkennbaren Gewinn (z ≥ 2) hat die Abstimmung in dieser Welt (G2, Schwelle, Abfall 10 %) bei Speicher 40 Fz in {n40} von {m40} Sätzen, bei 20 Fz in {n20} von {m20} Sätzen. "
           f"Hält der Abfall je Stau höchstens 15 Minuten (Annahme), gewinnt die abgestimmte Einstellung in Satz A bei Abfall 5 / 10 / 15 % {vz(zb[0.05]['prozent'])} / {vz(zb[0.10]['prozent'])} / {vz(zb[0.15]['prozent'])} % (z {vz(zb[0.05]['z'])} / {vz(zb[0.10]['z'])} / {vz(zb[0.15]['z'])}) "
           f"(erkennbarer Gewinn in {zb_gew} von {len(zb_alle)} Fällen über alle Sätze; größter Gewinn {vz(zb_max['prozent'])} % mit z {vz(zb_max['z'])}, Satz {zb_max_satz}, Abfall {round(zb_max_d * 100)} %), die feste Einstellung κ 0,94 {vz(zb0[0.05]['prozent'])} / {vz(zb0[0.10]['prozent'])} / {vz(zb0[0.15]['prozent'])} %.")
    # 4. Zähleinheit
    zz = {g: z[f"A|{g[0]}|{g[1]:.2f}"] for g in (("G1", 0.10), ("G2", 0.10), ("G2", 0.05))}
    teile = []
    for (g, d), v in zz.items():
        teile.append(f"{g}, Abfall {round(d * 100)} %: auf Gewicht 1 abgestimmt {vz(v['abgestimmt_g1_bewertet_g2']['prozent'])} % (z {vz(v['abgestimmt_g1_bewertet_g2']['z'])}), "
                     f"auf Gewicht 2 neu abgestimmt {vz(v['abgestimmt_g2_bewertet_g2']['prozent'])} % (z {vz(v['abgestimmt_g2_bewertet_g2']['z'])})")
    g1_saetze = " / ".join(vz(z[f"{s}|G1|0.10"]["abgestimmt_g1_bewertet_g2"]["prozent"]) for s in sz)
    g1_z = " / ".join(vz(z[f"{s}|G1|0.10"]["abgestimmt_g1_bewertet_g2"]["z"]) for s in sz)
    z1 = kriterium_z1(A)
    kf4 = ("**4. Wie hängt der Gewinn an der Zähleinheit?** Dosieren verlagert Wartezeit von der Strecke auf die Auffahrt. Zählt die Wartezeit auf der Auffahrt doppelt (Gewicht 2), ergibt sich in Satz A, bewertet mit Gewicht 2 (Schwelle, unbegrenzter Speicher): "
           + "; ".join(teile) + f". Für G1 bei Abfall 10 % und auf Gewicht 1 abgestimmt lautet der Gewinn bei Gewicht 2 in den Sätzen {' / '.join(sz)}: {g1_saetze} % (z {g1_z}). "
           f"Auf Gewicht 2 neu abgestimmt ist der Gewinn bei Gewicht 2 in Satz A in {z1[0]} von {z1[1]} Welten nicht schlechter als null (z ≥ −2).")
    return [("info", kf1), ("info", kf2), ("info", kf3), ("info", kf4)]


def tabelle_zaehleinheit(satz: str = "A") -> dict:
    """Zähleinheit (Gewicht der Auffahrtswartezeit 1 gegen 2): auf Gewicht 1 abgestimmt und auf Gewicht 2 neu abgestimmt, bewertet mit beiden Gewichten (Schwelle, unbegrenzter Speicher)."""
    zeilen = sorted(((k, v) for k, v in laden()["z"].items() if k.startswith(f"{satz}|")), key=lambda t: (t[1]["erz"], t[1]["delta"]))
    kw = lambda v, a, w: f"{vz(v[f'{a}_bewertet_g{w}']['prozent'])} % ({vz(v[f'{a}_bewertet_g{w}']['z'])})"  # noqa: E731
    return {
        "Erzeuger": [v["erz"] for _, v in zeilen], "Abfall": [f"{round(v['delta'] * 100)} %" for _, v in zeilen],
        "auf Gewicht 1 abgestimmt, bewertet mit Gewicht 1": [kw(v, "abgestimmt_g1", 1) for _, v in zeilen],
        "auf Gewicht 1 abgestimmt, bewertet mit Gewicht 2": [kw(v, "abgestimmt_g1", 2) for _, v in zeilen],
        "auf Gewicht 2 abgestimmt, bewertet mit Gewicht 2": [kw(v, "abgestimmt_g2", 2) for _, v in zeilen],
    }


def tabelle_kriterien() -> dict:
    """Die vorab festgelegten Kriterien je Satz (Zahlen als „k von m“), nur Sätze mit Daten."""
    sz = saetze_mit_daten()
    zeilen = []
    for erz in ("G2", "G1"):
        zeilen.append((f"K1 {erz}: Vorzeichen der festen Einstellung folgt κ − (1 − Abfall), Verstöße", [f"{a} von {b}" for a, b in (kriterium_k1(s, erz) for s in sz)]))
    for erz in ("G2", "G1"):
        zeilen.append((f"K2 {erz}: Sollwerte mit erkennbarem Gewinn bei Abfall 5 % (verlangt höchstens 2)", [str(kriterium_k2(s, erz)) for s in sz]))
    zeilen.append(("W1: erkennbarer Gewinn von A* bei Abfall ≥ 10 % und Speicher 40 oder 20 Fz", [f"{a} von {b}" for a, b in (kriterium_w1(s) for s in sz)]))
    zeilen.append(("W2: Abstimmungen am Rand des Rasters", [f"{a} von {b}" for a, b in (kriterium_w2(s) for s in sz)]))
    zeilen.append(("W3: Gewinn von A*, zeitbegrenzter Abfall 10 % gegen Schwelle 10 % (G2, unbegrenzt), in %", [f"{vz(a)} gegen {vz(b)}" for a, b in (kriterium_w3(s) for s in sz)]))
    zeilen.append(("Z1: auf Gewicht 2 abgestimmt, bei Gewicht 2 nicht schlechter als null (z ≥ −2)", [f"{a} von {b}" for a, b in (kriterium_z1(s) for s in sz)]))
    zeilen.append(("F1: konstante Rate gewinnt höchstens +1 %, Welten; größter Gewinn in %", [f"{a} von {b}; {vz(c)}" for a, b, c in (kriterium_f1(s) for s in sz)]))
    t = {"Kriterium": [z[0] for z in zeilen]}
    for i, s in enumerate(sz):
        t[f"Satz {s}"] = [z[1][i] for z in zeilen]
    return t
