"""Strecke mit Einfädelung: dreispuriges CTM (Kern `rmd_ctm`), eine Zufahrt, Kapazitätsabfall in vier Modellen, Dosierung der Auffahrt.

Eigenes Streckenmodul über dem CTM-Kern (Entscheidung Z4): der Kern kennt keine Zufahrt, keinen Abfall und keine Verzögerung; hier stehen die Einfädelung
(Vorrang p der Hauptstrecke), die Abfallmodelle, die Auffahrt mit Speicher und die Kennzahlen. Einheiten: km, h, Fz (Dichte Fz/km, Fluss Fz/h).

Strecke: 3 Spuren, Dreiecksdiagramm je Spur (v_f 100 km/h, w 20 km/h, rho_j 150 Fz/km): Kapazität Q = 7500 Fz/h, kritische Dichte 75 Fz/km.
24 Zellen à 0,2778 km (Δt = 10 s, CFL-Zahl C = 1), Einfädelung in Zelle 12 (Index), Messzelle 13, Periode des Reglers 60 s. Alles Annahmen, keine Messwerte.

Zähleinheit der Verzögerung: Fahrzeugstunden (Fz·h) = Zeit auf der Strecke plus Zugangsschlange plus Auffahrtsschlange minus Freifahrtzeit, jedes Fahrzeug gleich
gewichtet. `verzoegerung(r, gewicht)` gewichtet die Auffahrts-Wartezeit mit `gewicht`."""

import math

import numpy as np

import rmd_ctm as K

FD = K.dreieck()                      # je Spur: v_f 100, w 20, rho_j 150
SPUREN = 3
Q1 = float(FD.q_max)                  # 2500 Fz/h je Spur
RC1 = float(FD.rho_c)                 # 25 Fz/km je Spur
Q_CAP = SPUREN * Q1                   # 7500 Fz/h
RHO_C = SPUREN * RC1                  # 75 Fz/km
ZELLEN, EINFAEDEL, MESS = 24, 12, 13
DT_S = 10.0
DT = DT_S / 3600.0
DX = FD.vf * DT                       # C = 1
RATE_MAX, RATE_MIN = 1800.0, 200.0    # Auffahrt: Kapazität und kleinste Dosierrate (Fz/h)
PERIODE = 6                           # Schritte je Reglerperiode (60 s)
ZB_SCHRITTE = 90                      # zeitbegrenzter Abfall: höchstens 15 min je Stau (Annahme, keine Messung)
MODI = ("schwelle", "hysterese", "zweikap", "zeitbegrenzt")
EPS_SCHWELLE, EPS_DICHTE = 1e-9, 1e-6

ABFALL_NAMEN = {"schwelle": "Schwelle", "hysterese": "Hysterese", "zweikap": "Zwei Kapazitäten", "zeitbegrenzt": "zeitbegrenzt (15 min)"}


def senden_empfangen(rho):
    """Senden und Empfangen der Zellen aus dem CTM-Kern (je Spur gerechnet, mit der Spurzahl multipliziert)."""
    s, r = K.senden_empfangen(FD, np.asarray(rho, dtype=float) / SPUREN)
    return SPUREN * s, SPUREN * r


def abfall_aktiv(modus, delta, rho_vor, senden_vor, rate, zustand):
    """Abfallmodell (eine Funktion je Modell, DEMO-PLAYBOOK §1b): gilt der Kapazitätsabfall in diesem Schritt an der Einfädelzelle?

    `rho_vor` Dichte der Zelle vor der Einfädelung, `senden_vor` ihr Senden, `rate` die tatsächlich sendende Auffahrtsrate, `zustand` ein dict
    (Gedächtnis: `an` für Hysterese, `stau` = Zahl der Schritte im Stau für den zeitbegrenzten Abfall)."""
    if delta <= 0.0:
        return False
    if modus == "schwelle":                                   # Abfall, solange die Nachfrage der Zelle die Kapazität übersteigt
        return senden_vor + rate > Q_CAP * (1 + EPS_SCHWELLE)
    if modus == "hysterese":                                  # an bei Überschreiten, aus erst unter der abgesenkten Kapazität
        summe = senden_vor + rate
        zustand["an"] = (summe > (1 - delta) * Q_CAP * (1 + EPS_SCHWELLE)) if zustand.get("an") else (summe > Q_CAP * (1 + EPS_SCHWELLE))
        return zustand["an"]
    gestaut = rho_vor > RHO_C * (1 + EPS_DICHTE)              # zwei Kapazitäten: Abfall, solange die Zelle davor gestaut ist
    if modus == "zweikap":
        return gestaut
    if modus == "zeitbegrenzt":                               # wie Zwei Kapazitäten, aber höchstens ZB_SCHRITTE je Stau
        zustand["stau"] = zustand.get("stau", 0) + 1 if gestaut else 0
        return gestaut and zustand["stau"] <= ZB_SCHRITTE
    raise ValueError(f"unbekanntes Abfallmodell {modus!r}")


def einfaedeln(s_haupt, r_ziel, s_rampe, p_haupt):
    """Sende-/Empfangsregel der Einfädelung (Vorrang p der Hauptstrecke): Rückgabe (Fluss Hauptstrecke, Fluss Auffahrt).

    Passt beides, fließt beides. Sonst teilt die Zielzelle ihre Aufnahme R: die Hauptstrecke bekommt den mittleren der Werte (S, p·R, R − S_Auffahrt),
    die Auffahrt den Rest."""
    if s_haupt + s_rampe <= r_ziel:
        return s_haupt, s_rampe
    ym = sorted((s_haupt, p_haupt * r_ziel, r_ziel - s_rampe))[1]
    return ym, r_ziel - ym


def simuliere(lam_haupt, lam_rampe, regler=("keine",), delta=0.0, modus="schwelle", speicher=math.inf, p_haupt=0.7, verlauf=False, extra_max=20000, kurven=False):
    """Ein Lauf. `lam_haupt`, `lam_rampe`: Nachfrage je Schritt (Fz/h). `regler`: ("keine",) | ("fest", Rate) | ("alinea", K_R, kappa).

    ALINEA (Integralregler): alle 60 s Rate ← Rate + K_R · (kappa · rho_c − gemessene Dichte der Zelle 13), begrenzt auf 200 bis 1800 Fz/h
    (K_R in Fz/h je Fz/km). Ist die Auffahrtsschlange länger als `speicher` Fz, wird voll freigegeben (Queue Override).
    Rückgabe: dict mit `verzoegerung`, `strecke` (Strecke + Zugang), `auffahrt` (Auffahrtsschlange), alles in Fz·h, dazu `bilanz`, `rate_min`,
    `abfall_anteil` (Anteil der Schritte mit Abfall), `rho_min`, bei `verlauf=True` die Zeitreihen alle 6 Schritte und bei `kurven=True` die Summenkurven
    (je Schritt Zugang `kum_zu` und Abgang `kum_ab` in Fz, für den unabhängigen Prüfer der Verzögerung)."""
    rho = np.zeros(ZELLEN)
    q_zu = q_auf = 0.0                      # Schlange am Zugang der Hauptstrecke und auf der Auffahrt (Fz)
    art = regler[0]
    rate = float(regler[1]) if art == "fest" else RATE_MAX
    if art == "alinea":
        k_r, soll = float(regler[1]), float(regler[2]) * RHO_C
    acc, zaehler = 0.0, 0
    zustand = {}
    flag_schritte = schritte = 0
    ein = aus = 0.0
    n_haupt = n_rampe = 0.0
    sum_strecke = sum_zugang = sum_auf = 0.0
    rate_min = RATE_MAX
    cap_abfall = (1.0 - delta) * Q_CAP
    n_in = len(lam_haupt)
    fluss = np.empty(ZELLEN + 1)
    zeit = {"t": [], "rate": [], "auf": [], "zu": [], "dichte": [], "abfall": []} if verlauf else None
    summen = ([], []) if kurven else None
    lam_dx = DT / DX
    k = 0
    while True:
        if k < n_in:
            lm, lr = lam_haupt[k], lam_rampe[k]
        else:
            lm = lr = 0.0
            if (rho.sum() * DX + q_zu + q_auf) < 1e-6 or k >= n_in + extra_max:
                break
        s, r = senden_empfangen(rho)
        if art == "keine" or q_auf > speicher:
            rate_eff = RATE_MAX
        else:
            rate_eff = rate
        s_rampe = min(RATE_MAX, q_auf / DT + lr, rate_eff)
        flag = abfall_aktiv(modus, delta, rho[EINFAEDEL - 1], s[EINFAEDEL - 1], s_rampe, zustand)
        if flag:
            flag_schritte += 1
            s[EINFAEDEL] = min(s[EINFAEDEL], cap_abfall)
            r[EINFAEDEL] = min(r[EINFAEDEL], cap_abfall)
        fluss[1:ZELLEN] = np.minimum(s[:-1], r[1:])
        fluss[0] = min(q_zu / DT + lm, r[0])
        fluss[ZELLEN] = s[ZELLEN - 1]
        ym, yr = einfaedeln(s[EINFAEDEL - 1], r[EINFAEDEL], s_rampe, p_haupt)
        fluss[EINFAEDEL] = ym
        rho = rho + lam_dx * (fluss[:-1] - fluss[1:])
        rho[EINFAEDEL] += lam_dx * yr
        q_zu += DT * (lm - fluss[0])
        q_auf += DT * (lr - yr)
        if -1e-9 < q_zu < 0.0:
            q_zu = 0.0
        if -1e-9 < q_auf < 0.0:
            q_auf = 0.0
        ein += DT * (lm + lr)
        aus += DT * fluss[ZELLEN]
        n_haupt += DT * lm
        n_rampe += DT * lr
        sum_strecke += DT * rho.sum() * DX
        sum_zugang += DT * q_zu
        sum_auf += DT * q_auf
        if art == "alinea":
            acc += rho[MESS]
            zaehler += 1
            if zaehler == PERIODE:
                rate = min(max(rate + k_r * (soll - acc / zaehler), RATE_MIN), RATE_MAX)
                rate_min = min(rate_min, rate)
                acc, zaehler = 0.0, 0
        if kurven:
            summen[0].append(ein)
            summen[1].append(aus)
        if verlauf and k % PERIODE == 0:
            zeit["t"].append(k * DT_S / 60.0)
            zeit["rate"].append(rate_eff)
            zeit["auf"].append(q_auf)
            zeit["zu"].append(q_zu)
            zeit["dichte"].append(rho[MESS])
            zeit["abfall"].append(bool(flag))
        schritte += 1
        k += 1
    bestand = rho.sum() * DX + q_zu + q_auf
    frei = n_haupt * ZELLEN * DT + n_rampe * (ZELLEN - EINFAEDEL) * DT       # Freifahrtzeit (Hauptstrecke 24 Zellen, Auffahrt ab Zelle 12)
    gesamt = sum_strecke + sum_zugang + sum_auf
    out = {"verzoegerung": gesamt - frei, "auffahrt": sum_auf, "strecke": gesamt - frei - sum_auf, "bilanz": ein - aus - bestand, "rate_min": rate_min,
           "abfall_anteil": flag_schritte / max(schritte, 1), "rho_min": float(rho.min()), "fahrzeuge": n_haupt + n_rampe, "schritte": schritte}
    if verlauf:
        out["verlauf"] = zeit
    if kurven:
        out["kum_zu"], out["kum_ab"] = np.array(summen[0]), np.array(summen[1])
    return out


def verzoegerung(r, gewicht=1.0):
    """Zielgröße: Strecke + Zugang + `gewicht` mal Auffahrts-Wartezeit (Fz·h). Gewicht 1 ist die Verzögerung jedes Fahrers gleich gewichtet."""
    return r["strecke"] + gewicht * r["auffahrt"]
