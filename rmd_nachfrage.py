"""Nachfrage-Erzeuger (erfundene Daten): zwei Familien von Tagesprofilen für Hauptstrecke und Auffahrt, gezogen aus SplitMix64 (`rmd_rng`).

G2: glatte Doppelspitze (Maximum zweier Glocken) auf der Hauptstrecke, eine Glocke auf der Auffahrt; Gesamtspitze 0,85 bis 1,25 mal Kapazität,
also auch Profile ohne Überlast; Auffahrtsanteil 8 bis 20 %. G1: trapezförmige Nachfrage, Hauptstrecke Spitze 0,75 bis 1,0 Kapazität, Auffahrt 0,10 bis 0,24.
Je Profil: Nachfrage je 10-Sekunden-Schritt (Fz/h) und der Vorrang p der Hauptstrecke an der Einfädelung (0,5 bis 0,9).

Alle Zahlen sind Annahmen. Ein Profil ist deterministisch aus (Erzeuger, Zufalls-Seed, Position)."""

import numpy as np

import rmd_strecke as S
from rmd_rng import SplitMix64

ERZEUGER = ("G2", "G1")
ERZEUGER_NAMEN = {"G2": "G2 (Doppelspitze)", "G1": "G1 (Trapez)"}


def _gitter(t_ende):
    """Zeitpunkte (h) der Schrittmitten bis t_ende."""
    n = int(round(t_ende / S.DT))
    return (np.arange(n) + 0.5) * S.DT


def zufall_uniform(rng, lo, hi):
    """Gleichverteilt in [lo, hi) aus der SplitMix64-Folge (53 Bit)."""
    return lo + (hi - lo) * rng.random()


def zeichne_g2(rng):
    u = lambda lo, hi: zufall_uniform(rng, lo, hi)  # noqa: E731
    spitze = u(0.85, 1.25)
    anteil = u(0.08, 0.20)
    p_haupt_spitze = spitze * (1 - anteil) * S.Q_CAP
    p_rampe_spitze = min(spitze * anteil * S.Q_CAP, 0.95 * S.RATE_MAX)
    grund_haupt = p_haupt_spitze * u(0.40, 0.70)
    grund_rampe = p_rampe_spitze * u(0.30, 0.60)
    mu1, s1 = u(0.8, 1.4), u(0.20, 0.45)
    a2 = u(0.3, 1.0)
    s2 = u(0.20, 0.45)
    mu2 = mu1 + u(0.5, 1.2)
    mu_r, s_r = mu1 + u(-0.25, 0.25), u(0.20, 0.45)
    p_haupt = u(0.5, 0.9)
    t = _gitter(max(mu2 + 3 * s2, mu_r + 3 * s_r) + 0.2)
    form_h = np.maximum(np.exp(-(t - mu1) ** 2 / (2 * s1**2)), a2 * np.exp(-(t - mu2) ** 2 / (2 * s2**2)))
    form_r = np.exp(-((t - mu_r) ** 2) / (2 * s_r**2))
    return {"haupt": grund_haupt + (p_haupt_spitze - grund_haupt) * form_h, "rampe": grund_rampe + (p_rampe_spitze - grund_rampe) * form_r, "p": p_haupt}


def _trapez(t, l0, lp, t1, anstieg, plateau, abstieg):
    return np.where(t < t1, l0, np.where(t < t1 + anstieg, l0 + (lp - l0) * (t - t1) / anstieg,
                    np.where(t < t1 + anstieg + plateau, lp,
                             np.where(t < t1 + anstieg + plateau + abstieg, lp + (l0 - lp) * (t - t1 - anstieg - plateau) / abstieg, l0))))


def zeichne_g1(rng):
    u = lambda lo, hi: zufall_uniform(rng, lo, hi)  # noqa: E731

    def profil(l0_lo, l0_hi, lp_lo, lp_hi, versatz):
        l0 = u(l0_lo, l0_hi) * S.Q_CAP
        lp = max(u(lp_lo, lp_hi) * S.Q_CAP, l0 + 0.03 * S.Q_CAP)
        return (l0, lp, max(0.05, u(0.15, 0.50) + versatz), u(0.15, 0.70), u(0.25, 1.20), u(0.15, 0.70))

    pm = profil(0.50, 0.80, 0.75, 1.00, 0.0)
    pr = list(profil(0.04, 0.12, 0.10, 0.24, u(-0.25, 0.25)))
    pr[1] = min(pr[1], S.RATE_MAX)
    pr[0] = min(pr[0], 0.9 * pr[1])
    p_haupt = u(0.5, 0.9)
    ende = lambda p: p[2] + p[3] + p[4] + p[5]  # noqa: E731
    t = _gitter(max(ende(pm), ende(pr)) + 0.4)
    return {"haupt": _trapez(t, *pm), "rampe": _trapez(t, *pr), "p": p_haupt}


ZEICHNER = {"G1": zeichne_g1, "G2": zeichne_g2}


def zeichne_satz(erzeuger, seed, anzahl):
    """`anzahl` Profile aus einer SplitMix64-Folge mit dem Zufalls-Seed `seed`."""
    rng = SplitMix64(seed)
    return [ZEICHNER[erzeuger](rng) for _ in range(anzahl)]


def trapez_nachfrage(unten, oben, anstieg_h, plateau_h, abstieg_h, rampe_anteil):
    """Handbeispiel-Nachfrage: von `unten` auf `oben` (je mal Kapazität) in `anstieg_h`, Plateau, Abstieg; der Auffahrtsanteil ist fest."""
    t = _gitter(anstieg_h + plateau_h + abstieg_h + 0.3)
    f = np.where(t < anstieg_h, t / anstieg_h, np.where(t < anstieg_h + plateau_h, 1.0, np.where(t < anstieg_h + plateau_h + abstieg_h, 1 - (t - anstieg_h - plateau_h) / abstieg_h, 0.0)))
    gesamt = (unten + (oben - unten) * f) * S.Q_CAP
    rampe = gesamt * rampe_anteil
    return {"haupt": gesamt - rampe, "rampe": rampe, "p": 0.8}
