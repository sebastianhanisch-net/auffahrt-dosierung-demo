"""rmd_make_tables: erzeugt data/rmd_messung.json, die eingefrorenen Messreihen von auffahrt-dosierung-demo (und prüft sie mit --check).

Alle Zahlen sind NEU gemessen mit dem Streckenmodell und den Erzeugern dieser Demo und neuen Zufalls-Seeds (Basis 21061210 + 100000 * 3 = 21361210, getrennt von
den Vormessungen des Plans). Abstimmung (40 Profile) und Bewertung (100 Profile, zwei Hälften zu 50) nutzen getrennte Zufalls-Seeds; es gibt drei Seed-Sätze:
A (Hauptreihe), B und C (Kreuzprobe, nur die Kernwelten). Siehe rmd_constants.SAETZE.

KRITERIEN, VOR DEM LAUF FESTGELEGT UND NICHT GEÄNDERT (gleich den Kriterien des Plans, dort in der Nachmessung festgehalten):
 K1  Sollwert-Fenster der festen Einstellung (K_R 200, Schwelle, unbegrenzter Speicher): Verlust (z <= -2) bei kappa < 1 - delta - 0,02; Gewinn (z >= 2) bei
     kappa in [1 - delta + 0,03; 0,96]; bei kappa >= 0,98 höchstens +2 % Gewinn. Je Erzeuger, Abfall und Satz wird die Zahl der Verstöße gezählt.
 K2  Bei delta = 5 % ist das Fenster (z >= 2) höchstens zwei Rasterwerte breit.
 W1  In den Welten mit delta >= 10 % und endlichem Speicher (40 und 20 Fz) hat die abgestimmte Einstellung A* einen Gewinn mit z >= 2: k von m ausweisen.
 W2  Anteil der Abstimmungen am Rand des Rasters (K_R 25 oder 800, kappa 0,84, konstante Rate 400) unter 10 %; sonst Raster erweitern oder „am Rand“ nennen.
 W3  Zeitbegrenzter Abfall: Gewinn von A* bei 10 % kleiner als bei Schwelle (Satz A).
 Z1  Auf Gewicht 2 neu abgestimmt hat die Einstellung bei Gewicht 2 einen Gewinn >= 0 (z >= -2): k von 3 Welten.
 F1  Eine konstante Rate (ein Parameter) gewinnt in jeder Welt höchstens +1 %.
Verlauf: python tools/rmd_make_tables.py --teil alles --satz A      (rechnet fehlende Zeilen in tools/.rmd_zwischen.jsonl; wiederaufnehmbar)
         python tools/rmd_make_tables.py --zusammenbauen            (schreibt data/rmd_messung.json aus den Zeilen)
         python tools/rmd_make_tables.py --check                    (rechnet eine Teilmenge neu: ein Fenster-Datensatz, eine Bewertung mit den gespeicherten Einstellungen,
                                                                     das Handbeispiel; Vergleich mit relativer Toleranz 1e-7)
Aufruf immer mit dem vollen Python-Pfad des Test-venv und < /dev/null; ein Rechenprozess, OMP_NUM_THREADS=1."""

import argparse
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)

import numpy as np  # noqa: E402

import rmd_constants as C  # noqa: E402
import rmd_nachfrage as N  # noqa: E402
import rmd_regler as R  # noqa: E402
import rmd_strecke as S  # noqa: E402

INF = math.inf
ZWISCHEN = os.path.join(HIER, ".rmd_zwischen.jsonl")
ZIEL = os.path.join(WURZEL, "data", C.DATEI_MESSUNG)

# Welten der abgestimmten Reihe: (Erzeuger, Modell, Abfall, Speicher). Kern = in allen drei Sätzen, Zusatz = nur Satz A.
KERN_WELTEN = (
    [("G2", "schwelle", d, b) for d in (0.05, 0.10, 0.15) for b in (INF, 40.0, 20.0)]
    + [("G2", "zeitbegrenzt", d, INF) for d in (0.05, 0.10, 0.15)]
    + [("G1", "schwelle", 0.10, INF)]
)
ZUSATZ_WELTEN = (
    [("G2", "schwelle", 0.10, 160.0), ("G2", "schwelle", 0.10, 80.0), ("G2", "zeitbegrenzt", 0.10, 40.0), ("G1", "schwelle", 0.15, INF)]
    + [("G2", "zweikap", d, INF) for d in (0.05, 0.10, 0.15)]
    + [("G2", "hysterese", 0.10, INF)]
)
Z_WELTEN = (("G1", 0.10), ("G2", 0.10), ("G2", 0.05))          # Zähleinheit: Schwelle, unbegrenzter Speicher
K_DELTAS = (0.0, 0.05, 0.10, 0.15)


def log(text):
    print(text, flush=True)


def speicher_name(b):
    return "inf" if b == INF else str(int(b))


def schluessel_welt(satz, gen, modus, delta, b):
    return f"W|{satz}|{gen}|{modus}|{delta:.2f}|{speicher_name(b)}"


def lies_zeilen(pfad=ZWISCHEN):
    if not os.path.exists(pfad):
        return {}
    with open(pfad, encoding="utf-8") as f:
        return {z["key"]: z for z in (json.loads(x) for x in f if x.strip())}


def schreibe_zeile(zeile):
    with open(ZWISCHEN, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(zeile, ensure_ascii=False) + "\n")


def profile_satz(satz, gen, cache):
    """(Abstimmungsprofile, Bewertungsprofile) eines Satzes und Erzeugers; Bewertung = zwei Hälften zu je 50 Profilen mit eigenem Zufalls-Seed."""
    if (satz, gen) not in cache:
        sa, s1, s2 = C.SAETZE[satz][gen]
        cache[(satz, gen)] = (N.zeichne_satz(gen, sa, C.N_ABSTIMMUNG), N.zeichne_satz(gen, s1, C.N_HALB) + N.zeichne_satz(gen, s2, C.N_HALB))
    return cache[(satz, gen)]


def stat_paar(basis, laeufe, gewicht=1.0):
    g, b = R.gewinne(basis, laeufe, gewicht)
    st = R.statistik(g, b)
    st["prozent_h1"] = R.statistik(g[: C.N_HALB], b[: C.N_HALB])["prozent"]
    st["prozent_h2"] = R.statistik(g[C.N_HALB :], b[C.N_HALB :])["prozent"]
    return st


def mittel(laeufe, feld):
    return float(np.mean([r[feld] for r in laeufe]))


def teil_k(satz, cache):
    """Sollwert-Fenster: feste ALINEA-Einstellung K_R 200, Schwelle, unbegrenzter Speicher, Abfall 0 / 5 / 10 / 15 %."""
    fertig = lies_zeilen()
    for gen in ("G2", "G1"):
        _, bew = profile_satz(satz, gen, cache)
        for d in K_DELTAS:
            key = f"K|{satz}|{gen}|{d:.2f}"
            if key in fertig:
                continue
            t0 = time.time()
            basis = [R.lauf(p, ("keine",), d, "schwelle", INF) for p in bew]
            zeile = {"key": key, "teil": "K", "satz": satz, "erz": gen, "delta": d, "ohne": mittel(basis, "verzoegerung"), "kappa": {}}
            for k in R.KAPPA_FENSTER:
                laeufe = [R.lauf(p, ("alinea", C.K_R_FEST, k), d, "schwelle", INF) for p in bew]
                zeile["kappa"][str(k)] = stat_paar(basis, laeufe)
            zeile["sekunden"] = round(time.time() - t0, 1)
            schreibe_zeile(zeile)
            log(f"{key}: {zeile['sekunden']} s " + " ".join(f"{k}:{v['prozent']:+.1f}(z{v['z']:+.1f})" for k, v in zeile["kappa"].items()))


def rechne_welt(satz, gen, modus, delta, b, cache):
    ab, bew = profile_satz(satz, gen, cache)
    c_a, _ = R.abstimmen(ab, R.RASTER_ALINEA, delta, modus, b)
    c_f, _ = R.abstimmen(ab, R.RASTER_FEST, delta, modus, b)
    basis = [R.lauf(p, ("keine",), delta, modus, b) for p in bew]
    bd = np.array([r["verzoegerung"] for r in basis])
    zeile = {"key": schluessel_welt(satz, gen, modus, delta, b), "teil": "W", "satz": satz, "erz": gen, "modus": modus, "delta": delta, "speicher": speicher_name(b),
             "ohne": float(bd.mean()), "ueberlastet": int((bd > 0.5).sum()), "ohne_strecke": mittel(basis, "strecke"), "ohne_auffahrt": mittel(basis, "auffahrt"), "res": {}}
    for name, c in (("A*", c_a), ("F*", c_f), ("A0", R.A0)):
        laeufe = [R.lauf(p, c, delta, modus, b) for p in bew]
        st = stat_paar(basis, laeufe)
        st["einstellung"] = list(c)
        st["am_rand"] = bool(R.am_rand(c)) if name != "A0" else False
        st["strecke"] = mittel(laeufe, "strecke")
        st["auffahrt"] = mittel(laeufe, "auffahrt")
        st["rate_min"] = mittel(laeufe, "rate_min")
        st["abfall_anteil"] = mittel(laeufe, "abfall_anteil")
        st["bilanz_max"] = float(max(abs(r["bilanz"]) for r in laeufe))
        zeile["res"][name] = st
    zeile["ohne_abfall_anteil"] = mittel(basis, "abfall_anteil")
    return zeile


def teil_w(satz, cache):
    welten = KERN_WELTEN + (ZUSATZ_WELTEN if satz == "A" else [])
    for gen, modus, d, b in welten:
        key = schluessel_welt(satz, gen, modus, d, b)
        if key in lies_zeilen():
            continue
        t0 = time.time()
        zeile = rechne_welt(satz, gen, modus, d, b, cache)
        zeile["sekunden"] = round(time.time() - t0, 1)
        schreibe_zeile(zeile)
        log(f"{key} {zeile['sekunden']} s ohne {zeile['ohne']:.1f} | " + " | ".join(
            f"{n} {v['prozent']:+.1f} % z{v['z']:+.1f} {v['einstellung'][1:]}" for n, v in zeile["res"].items()))


def teil_z(satz, cache):
    """Zähleinheit: Abstimmung auf Gewicht 1 und Gewicht 2, Bewertung mit beiden Gewichten (Schwelle, unbegrenzter Speicher)."""
    for gen, d in Z_WELTEN:
        key = f"Z|{satz}|{gen}|{d:.2f}"
        zeilen = lies_zeilen()
        if key in zeilen:
            continue
        t0 = time.time()
        ab, bew = profile_satz(satz, gen, cache)
        wkey = schluessel_welt(satz, gen, "schwelle", d, INF)
        if wkey in zeilen:
            c1 = tuple(zeilen[wkey]["res"]["A*"]["einstellung"])
            c1 = (c1[0],) + tuple(float(x) for x in c1[1:])
        else:
            c1, _ = R.abstimmen(ab, R.RASTER_ALINEA, d, "schwelle", INF, 1.0)
        c2, _ = R.abstimmen(ab, R.RASTER_ALINEA, d, "schwelle", INF, 2.0)
        basis = [R.lauf(p, ("keine",), d, "schwelle", INF) for p in bew]
        zeile = {"key": key, "teil": "Z", "satz": satz, "erz": gen, "delta": d, "c1": list(c1), "c2": list(c2),
                 "ohne_strecke": mittel(basis, "strecke"), "ohne_auffahrt": mittel(basis, "auffahrt")}
        for name, c in (("abgestimmt_g1", c1), ("abgestimmt_g2", c2)):
            laeufe = [R.lauf(p, c, d, "schwelle", INF) for p in bew]
            for w in (1, 2):
                zeile[f"{name}_bewertet_g{w}"] = stat_paar(basis, laeufe, float(w))
            zeile[f"{name}_strecke"] = mittel(laeufe, "strecke")
            zeile[f"{name}_auffahrt"] = mittel(laeufe, "auffahrt")
        zeile["sekunden"] = round(time.time() - t0, 1)
        schreibe_zeile(zeile)
        log(f"{key} {zeile['sekunden']} s: g1 {c1[1:]} -> w1 {zeile['abgestimmt_g1_bewertet_g1']['prozent']:+.1f} %, w2 {zeile['abgestimmt_g1_bewertet_g2']['prozent']:+.1f} % "
            f"(z {zeile['abgestimmt_g1_bewertet_g2']['z']:+.1f}) | g2 {c2[1:]} -> w2 {zeile['abgestimmt_g2_bewertet_g2']['prozent']:+.1f} % (z {zeile['abgestimmt_g2_bewertet_g2']['z']:+.1f})")


def handbeispiel():
    """Handbeispiel B (deterministisch, ohne Zufall): Rechtecknachfrage 6000 + 1800 Fz/h (eine Stunde) gegen langsamen Anstieg, ALINEA K_R 200 bzw. 50."""
    n = int(round(1.0 / S.DT))
    sprung = {"haupt": np.full(n, 6000.0), "rampe": np.full(n, 1800.0), "p": 0.8}
    anstieg = N.trapez_nachfrage(0.55, 1.04, 1 / 3, 1.0, 0.5, 1800.0 / 7800.0)
    out = {"sprung": {}, "anstieg": {}}
    for d in (0.0, 0.10):
        out["sprung"][f"{d:.2f}|keine"] = R.lauf(sprung, ("keine",), d, "schwelle", INF)["verzoegerung"]
        out["sprung"][f"{d:.2f}|alinea_0.94"] = R.lauf(sprung, ("alinea", 200.0, 0.94), d, "schwelle", INF)["verzoegerung"]
        out["anstieg"][f"{d:.2f}|keine"] = R.lauf(anstieg, ("keine",), d, "schwelle", INF)["verzoegerung"]
        for k in (0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.0):
            out["anstieg"][f"{d:.2f}|alinea_{k}"] = R.lauf(anstieg, ("alinea", 50.0, k), d, "schwelle", INF)["verzoegerung"]
    return out


def baue_zusammen():
    zeilen = lies_zeilen()
    daten = {"meta": {"seed_basis": C.SEED_BASIS, "saetze": {s: {g: list(v) for g, v in e.items()} for s, e in C.SAETZE.items()},
                      "n_abstimmung": C.N_ABSTIMMUNG, "n_bewertung": C.N_BEWERTUNG, "k_r_fest": C.K_R_FEST,
                      "raster_alinea": len(R.RASTER_ALINEA), "raster_fest": len(R.RASTER_FEST), "kappa_fenster": list(R.KAPPA_FENSTER)},
             "k": {}, "w": {}, "z": {}, "hand": handbeispiel()}
    for key, z in sorted(zeilen.items()):
        daten[{"K": "k", "W": "w", "Z": "z"}[z["teil"]]][key.split("|", 1)[1]] = {k: v for k, v in z.items() if k not in ("key", "teil", "sekunden")}
    os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
    with open(ZIEL, "w", encoding="utf-8", newline="\n") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    log(f"geschrieben: {ZIEL}: {len(daten['k'])} Fensterzeilen, {len(daten['w'])} Welten, {len(daten['z'])} Zählzeilen")


def nahe(a, b, tol=1e-7):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(nahe(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(nahe(x, y, tol) for x, y in zip(a, b, strict=True))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=tol, abs_tol=1e-9)
    return a == b


def pruefe():
    """Rechnet eine Teilmenge neu und vergleicht sie mit data/rmd_messung.json (relative Toleranz 1e-7, plattformfest als Band)."""
    with open(ZIEL, encoding="utf-8") as f:
        daten = json.load(f)
    fehler = []
    cache = {}
    # (1) ein Fensterdatensatz, vollständig
    _, bew = profile_satz("A", "G2", cache)
    basis = [R.lauf(p, ("keine",), 0.10, "schwelle", INF) for p in bew]
    gespeichert = daten["k"]["A|G2|0.10"]
    if not nahe(mittel(basis, "verzoegerung"), gespeichert["ohne"]):
        fehler.append("K A|G2|0.10: Verzögerung ohne Dosierung")
    for k in ("0.9", "0.95"):
        laeufe = [R.lauf(p, ("alinea", C.K_R_FEST, float(k)), 0.10, "schwelle", INF) for p in bew]
        if not nahe(stat_paar(basis, laeufe), gespeichert["kappa"][k]):
            fehler.append(f"K A|G2|0.10 kappa {k}")
    # (2) eine Welt: Bewertung mit den gespeicherten Einstellungen (ohne neu abzustimmen)
    w = daten["w"]["A|G2|schwelle|0.10|40"]
    basis = [R.lauf(p, ("keine",), 0.10, "schwelle", 40.0) for p in bew]
    if not nahe(mittel(basis, "verzoegerung"), w["ohne"]):
        fehler.append("W A|G2|schwelle|0.10|40: ohne Dosierung")
    for name in ("A*", "F*", "A0"):
        c = w["res"][name]["einstellung"]
        c = (c[0],) + tuple(float(x) for x in c[1:])
        laeufe = [R.lauf(p, c, 0.10, "schwelle", 40.0) for p in bew]
        neu = stat_paar(basis, laeufe)
        for feld in ("mittel", "se", "z", "prozent", "gewinne", "verluste", "prozent_h1", "prozent_h2"):
            if not nahe(neu[feld], w["res"][name][feld]):
                fehler.append(f"W A|G2|schwelle|0.10|40 {name} {feld}")
    # (3) Handbeispiel
    if not nahe(handbeispiel(), daten["hand"]):
        fehler.append("Handbeispiel")
    if fehler:
        log("FEHLER: " + "; ".join(fehler))
        return 1
    log("rmd_make_tables --check: ok (Fensterzeile, eine Welt mit gespeicherten Einstellungen, Handbeispiel)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--teil", choices=("k", "w", "z", "alles"), default=None)
    ap.add_argument("--satz", choices=("A", "B", "C"), default="A")
    ap.add_argument("--zusammenbauen", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return pruefe()
    if args.zusammenbauen:
        baue_zusammen()
        return 0
    cache = {}
    log(f"== rmd_make_tables Start, Satz {args.satz}, Teil {args.teil}, Zufalls-Seeds {C.SAETZE[args.satz]}")
    if args.teil in ("k", "alles"):
        teil_k(args.satz, cache)
    if args.teil in ("w", "alles"):
        teil_w(args.satz, cache)
    if args.teil in ("z", "alles"):
        teil_z(args.satz, cache)
    log("== fertig")
    return 0


if __name__ == "__main__":
    sys.exit(main())
