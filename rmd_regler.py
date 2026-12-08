"""Einstellungen der Auffahrt-Dosierung, Raster, Abstimmung und Gewinn (reine Funktionen über `rmd_strecke.simuliere`).

Drei Arten von Einstellung (das Wort „Regler“ bleibt ALINEA vorbehalten, die Schieber heißen „Einstellung“):
* ALINEA ("alinea", K_R, kappa): Integralregler auf die Dichte der Messzelle, Sollwert kappa mal kritische Dichte;
* konstante Rate ("fest", Rate): ein Parameter, keine Rückkopplung (ein Zeitplan mit mehreren Raten ist nicht gemessen);
* keine Dosierung ("keine",): Auffahrt immer voll offen.
Der Nullregler ("alinea", 10, 1,0) dosiert nie (Sollwert gleich kritische Dichte, die Rate bleibt bei 1800): er steht im Raster, damit „nicht dosieren“ wählbar ist.
Standard-Einstellung A0 ohne Neuabstimmung: K_R 200, kappa 0,94."""

import math

import numpy as np

import rmd_strecke as S

KR_RASTER = (25.0, 50.0, 100.0, 200.0, 400.0, 800.0)
KAPPA_RASTER = (0.84, 0.88, 0.92, 0.95, 0.97, 0.98, 0.99, 1.0)
NULLREGLER = ("alinea", 10.0, 1.0)
A0 = ("alinea", 200.0, 0.94)
RASTER_ALINEA = (NULLREGLER,) + tuple(("alinea", kr, kp) for kr in KR_RASTER for kp in KAPPA_RASTER)       # 49 Kandidaten, das erste dosiert nie
RASTER_FEST = tuple(("fest", float(r)) for r in range(400, 1801, 100))                                    # 15 Raten, die letzte ist 1800 = nie dosieren
KAPPA_FENSTER = (0.86, 0.88, 0.90, 0.92, 0.94, 0.95, 0.96, 0.98, 1.0)
KAPPA_LIVE = tuple(round(0.86 + 0.01 * i, 2) for i in range(15))                                          # 0,86 bis 1,00 für die Live-Messung


def lauf(profil, regler, delta, modus, speicher):
    """Ein Lauf eines Profils mit einer Einstellung."""
    return S.simuliere(profil["haupt"], profil["rampe"], regler, delta, modus, speicher, profil["p"])


def ziel(r, gewicht):
    return S.verzoegerung(r, gewicht)


def abstimmen(profile, raster, delta, modus, speicher, gewicht=1.0):
    """Beste Einstellung des Rasters nach dem Mittel der Zielgröße auf den Abstimmungsprofilen (bei Gleichstand die frühere im Raster).
    Rückgabe (Einstellung, mittlere Zielgröße)."""
    beste = None
    for c in raster:
        wert = float(np.mean([ziel(lauf(p, c, delta, modus, speicher), gewicht) for p in profile]))
        if beste is None or wert < beste[0] - 1e-9:
            beste = (wert, c)
    return beste[1], beste[0]


def am_rand(c):
    """Liegt die gewählte Einstellung am Rand des Rasters (K_R 25 oder 800, kappa 0,84, kleinste Rate 400)?  Der Nullregler zählt nicht als Rand."""
    if c[0] == "fest":
        return c[1] == RASTER_FEST[0][1]
    if c == NULLREGLER:
        return False
    return c[1] in (KR_RASTER[0], KR_RASTER[-1]) or c[2] == KAPPA_RASTER[0]


def gewinne(basis, laeufe, gewicht=1.0):
    """Gepaarter Gewinn je Profil (Zielgröße ohne Dosierung minus mit Dosierung, Fz·h) und Zielgröße ohne Dosierung."""
    b = np.array([ziel(r, gewicht) for r in basis])
    c = np.array([ziel(r, gewicht) for r in laeufe])
    return b - c, b


def statistik(g, b):
    """Mittel, Standardfehler, z = Mittel ÷ Standardfehler, „%“ = Summe Gewinn ÷ Summe ohne Dosierung, Gewinne (> 1 Fz·h) und Verluste (< −1 Fz·h) je Profil."""
    g = np.asarray(g, dtype=float)
    b = np.asarray(b, dtype=float)
    se = float(g.std(ddof=1) / math.sqrt(len(g))) if len(g) > 1 else float("nan")
    mittel = float(g.mean())
    z = mittel / se if se > 0 else 0.0
    prozent = float(g.sum() / b.sum() * 100.0) if b.sum() > 0 else float("nan")
    return {"mittel": mittel, "se": se, "z": z, "prozent": prozent, "gewinne": int((g > 1.0).sum()), "verluste": int((g < -1.0).sum()), "n": int(len(g))}
