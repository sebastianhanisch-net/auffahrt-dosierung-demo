"""Handformel der Punktwarteschlange (Brüche möglich): Verzögerung und Gewinn einer Dosierung bei Rechtecknachfrage.

Eine Stunde lang kommt die Nachfrage λ (Fz/h) an einen Engpass mit Abfluss c (Fz/h), danach 0. Solange eine Schlange besteht, fließt c ab. Die Fläche zwischen Zufluss-
und Abflusskurve ist die Verzögerung: ½ T² (λ − c) λ / c (Fz·h). Ohne Dosierung ist c = (1 − δ) Q im Stau (Q = 7500 Fz/h, δ Kapazitätsabfall),
mit ALINEA bei Sollwert κ ist c = κ Q, solange gedrosselt wird. Der Gewinn ½ T² λ² (1/c_ohne − 1/c_mit) hat das Vorzeichen von κ − (1 − δ).

Das ist die Rechnung am Warteschlangendiagramm, nicht die Strecke: sie erklärt das Vorzeichen, nicht die Größe (bei der Sprungnachfrage des Handbeispiels, Abfall 10 % und Sollwert 0,94, greift ALINEA in der Strecke nicht ein)."""

from fractions import Fraction


KAPAZITAET = Fraction(7500)                 # = S.Q_CAP, als Bruch, damit Handrechnungen exakt bleiben (tests/test_handformel.py prüft die Gleichheit)


def flaeche(lam, c, dauer=1):
    """Verzögerung (Fz·h) der Punktwarteschlange: Nachfrage `lam` für `dauer` Stunden, Abfluss `c`, Rechteck. Ohne Überlast (lam <= c) null."""
    if lam <= c:
        return 0 * lam
    if isinstance(lam, Fraction) and isinstance(c, Fraction):
        return Fraction(1, 2) * dauer * dauer * (lam - c) * lam / c
    return 0.5 * dauer * dauer * (lam - c) * lam / c


def flaeche_schritte(lam, c, dauer=1.0, dt=1.0 / 3600.0):
    """Zweites Verfahren: Schrittrechnung der Warteschlange (1 s, Trapezregel); für die Probe gegen `flaeche`."""
    q = 0.0
    a = 0.0
    k = 0
    n = int(round(dauer / dt))
    while True:
        zufluss = lam if k < n else 0.0
        if k >= n and q < 1e-12:
            break
        abfluss = c if (q > 1e-12 or zufluss > c) else zufluss
        q_neu = max(q + (zufluss - abfluss) * dt, 0.0)
        a += 0.5 * (q + q_neu) * dt
        q = q_neu
        k += 1
    return a


def gewinn(lam, delta, kappa, kapazitaet=KAPAZITAET):
    """Gewinn (Fz·h) von ALINEA mit Sollwert `kappa` gegen keine Dosierung bei Abfall `delta` (Anteil, 0 bis 1): Fläche ohne minus Fläche mit Dosierung."""
    return flaeche(lam, (1 - delta) * kapazitaet) - flaeche(lam, kappa * kapazitaet)


def gewinn_prozent(lam, delta, kappa, kapazitaet=KAPAZITAET):
    """Gewinn in Prozent der Verzögerung ohne Dosierung; ohne Verzögerung ohne Dosierung gibt es nichts zu gewinnen (0)."""
    ohne = flaeche(lam, (1 - delta) * kapazitaet)
    return 0.0 if ohne == 0 else float(100 * gewinn(lam, delta, kappa, kapazitaet) / ohne)
