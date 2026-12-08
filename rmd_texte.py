"""Feste Texte der App (Tabelle „Wo die Annahmen enden“, Annahmen und Grenzen, Mathematische Formulierung). Die README enthält dieselben Fassungen;
tests/test_texte.py prüft, dass die App-Texte wörtlich in der README stehen (zwei Fassungen desselben Textes werden verglichen, nicht von Hand synchron gehalten)."""

GRENZEN_TABELLE = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Der Abfall gilt, solange der Stau besteht (Schwelle, Zwei Kapazitäten)** | Gilt er höchstens 15 Minuten je Stau (zeitbegrenzt, eine Annahme), hat die abgestimmte Einstellung in keiner Reihe einen erkennbaren Gewinn (höchstens +3,8 %), und die feste Einstellung verliert (Kernfrage 3). | kapazitaetsabfall-demo (Abfallmodelle ohne Regler) |
| **Der Abfall ist bekannt, wenn abgestimmt wird** | Die Abstimmung sieht den Abfall des Szenarios. Ein falsch angenommener Abfall verschiebt den günstigen Sollwert (Experiment 2); wie gut sich der Abfall im Betrieb schätzen lässt, zeigt die Demo nicht. | – |
| **Unbegrenzter oder großer Auffahrtsspeicher** | Bei kleinem Speicher wird früh voll freigegeben, und der Gewinn schrumpft (Kernfrage 3). Ein Rückstau auf die Stadtstraße, Umlenkung und Wegewahl sind nicht modelliert. | – |
| **Jeder Fahrer zählt gleich** | Zählt die Wartezeit auf der Auffahrt doppelt, kann das Vorzeichen der nicht neu abgestimmten Einstellung kippen (Erzeuger G1, Kernfrage 4). Andere Gewichte sind nicht gemessen. | – |
| **Eine Strecke, eine Einfädelung, Messzelle 13, Periode 60 s** | Mehrere Auffahrten, Koordination und Messverzug sind nicht gemessen; die Rückkopplung ist ohne Totzeit gerechnet. | windup-pi-demo, regelung-verzug-demo (lineare Regelstrecken) |
| **Eine konstante Rate (ein Parameter)** | Ein Zeitplan mit mehreren Raten ist nicht gemessen; die konstante Rate ist hier der einfache Gegner, nicht „die feste Dosierung“. | – |
| **Erfundene Nachfrageprofile (G1 und G2)** | Die Prozentzahlen hängen am Erzeuger: G1 und G2 unterscheiden sich in den Gewinnen deutlich, Feldprofile sind nicht geprüft. | – |
"""

ANNAHMEN_MARKDOWN = """
**Annahmen.** Alle Zahlen (Strecke, Fundamentaldiagramm, Nachfrage, Abfall, Einfädelregel, Reglerparameter, Raster) sind erfundene Annahmen eines Lehrmodells. Die Dosierung ist **ALINEA mit der Dichte der Messzelle**
statt der Belegung; ihre Verstärkung $K_R$ (Fz/h je Fz/km) ist nicht mit den Zahlen der Literatur (Fz/h je Prozent Belegung) vergleichbar. Der Kapazitätsabfall ist kein fester Wert; die Spanne 0 bis 15 % ist eine Annahme.
Das Modell *zeitbegrenzt* (höchstens 15 Minuten je Stau) ist eine **Annahme dieser Demo**: In der Literatur (Stufe Kurzfassung) hielt der durch Dosierung wiederhergestellte Abfluss höchstens 13 Minuten; das ist nicht dasselbe wie die Dauer des Abfalls.

**Grenzen.** Die Gewinne gelten für die erfundenen Profile (Erzeuger G1 und G2), die Strecke und die in den Tabellen genannten Welten; mit anderen Erzeugern ändern sich die Prozentzahlen (G1 und G2 unterscheiden sich schon in den gemessenen Welten, siehe die Tabelle der Welten).
Die abgestimmte Einstellung kennt den Abfall und den Speicher der Welt und wird auf 40 eigenen Profilen gewählt, das Raster hat 49 Kandidaten (K_R 25 bis 800, Sollwert 0,84 bis 1 und „nie dosieren“) für ALINEA und 15 konstante Raten für den Gegner. Gewinne und Verluste sind Mittel
über 100 Bewertungsprofile; die Streuung zwischen den zwei Hälften zu je 50 Profilen kann mehrere Prozentpunkte betragen. In einigen Welten ist der Gewinn der abgestimmten Einstellung nicht erkennbar oder negativ (Tabelle der Welten).
Feldzahlen zu ALINEA und die Originalaufsätze sind nicht gelesen; gegen Messdaten ist nichts geprüft.

**Bekannte Probleme.** Das Live-Ergebnis in Experiment 1 beruht auf 40 Profilen: z ist dort ein Richtwert, belegt ist die eingefrorene Reihe mit 100 Profilen. Welten, die nicht eingefroren sind (alle, die die Tabelle der Welten nicht nennt, und Gewicht 2 außer in
den drei Zähleinheit-Welten), zeigen nur die Live-Rechnung der festen Einstellung.
"""

MATHE_MARKDOWN = r"""
**Gegeben und gesucht.** Gegeben sind eine dreispurige Strecke mit Einfädelung, ein Tagesprofil der Nachfrage je Hauptstrecke und Auffahrt, ein Kapazitätsabfall $\delta$ und eine Dosierung der Auffahrt; gesucht ist die Verzögerung in Fahrzeugstunden
und der Gewinn der Dosierung gegen keine Dosierung.

| Symbol | Bedeutung |
|---|---|
| $v_f$, $w$, $\rho_j$ | Geschwindigkeit im freien Verkehr (100 km/h), Rückwärtswelle (20 km/h), Staudichte (150 Fz/km) je Spur |
| $Q$, $\rho_c$ | Kapazität der drei Spuren (7500 Fz/h), kritische Dichte (75 Fz/km) |
| $\delta$ | Kapazitätsabfall: im Stau fließen $(1 - \delta)\,Q$ ab |
| $\kappa$ | Sollwert als Anteil von $\rho_c$ |
| $K_R$ | Verstärkung des Integralreglers (Fz/h je Fz/km) |
| $r$ | Freigaberate der Auffahrt (Fz/h), $r_{\min} = 200$, $r_{\max} = 1800$ |
| $B$ | Auffahrtsspeicher (Fahrzeuge); darüber volle Freigabe |
| $p$ | Vorrang der Hauptstrecke an der Einfädelung |
| $\lambda$ | Nachfrage der Handformel (Fz/h) |
| $w_A$ | Gewicht der Wartezeit auf der Auffahrt (1 oder 2) |

**CTM mit Einfädelung.** Mit Senden $S$ und Empfangen $R$ je Zelle (Kern der Linie) ist der Fluss über einen Zellrand $\min(S_i, R_{i+1})$. An der Einfädelzelle teilen sich Hauptstrecke ($S_h$) und Auffahrt ($S_a$) die Aufnahme $R$:
$y_h = \operatorname{Median}(S_h,\; p\,R,\; R - S_a)$, $y_a = R - y_h$, falls $S_h + S_a > R$; sonst fließt beides.

**ALINEA** (alle 60 s, mit der Dichte $\rho_{13}$ der Messzelle):

$$r \leftarrow \min\bigl(r_{\max},\; \max\bigl(r_{\min},\; r + K_R\,(\kappa\,\rho_c - \rho_{13})\bigr)\bigr)$$

**Verzögerung und Gewinn.** Mit $\Delta t$ = 10 s, $N_t$ Fahrzeugen im System (Strecke, Zugang, Auffahrt) und der Freifahrtzeit $T_0$:

$$V = \Delta t \sum_t N_t - T_0, \qquad V_{w_A} = V_{\text{Strecke, Zugang}} + w_A\,V_{\text{Auffahrt}}$$

$$G_j = V^{\text{ohne}}_j - V^{\text{mit}}_j, \qquad z = \frac{\bar G}{s_G / \sqrt{n}}, \qquad \text{Gewinn in \%} = 100\,\frac{\sum_j G_j}{\sum_j V^{\text{ohne}}_j}$$

**Handformel (Punktwarteschlange).** Nachfrage $\lambda$ eine Stunde lang gegen den Abfluss $c$, danach 0:

$$V(\lambda, c) = \tfrac12\,\frac{(\lambda - c)\,\lambda}{c} \quad (\lambda > c)$$

Ohne Dosierung ist $c = (1 - \delta)\,Q$, mit ALINEA etwa $c = \kappa\,Q$; der Gewinn $V(\lambda,(1-\delta)Q) - V(\lambda,\kappa Q)$ hat das Vorzeichen von $\kappa - (1 - \delta)$. Das ist Rechnung am Warteschlangendiagramm: sie erklärt das Vorzeichen, nicht die Größe.

**Literatur.** ALINEA: Papageorgiou, Hadj-Salem und Blosseville (1991) und Feldberichte (u. a. 1997, Transportation Research Record 1603); gelesen sind nur Kurzfassungen und neuere Arbeiten, die die Reglerform bestätigen (arXiv 2604.23240, 2601.06311, jeweils Teile über eine Seitenzusammenfassung),
Feldzahlen sind nicht gelesen. Kapazitätsabfall und Wiederherstellung durch Dosierung: Cassidy und Rudjanakanoknad (2005, Transportation Research Part B 39(10), 896–913; Kurzfassung gelesen). Feldversuch Boulevard Périphérique Paris: Haj-Salem und Papageorgiou (1995, Transportation Research Part A 29(4), 303–319; Kurzfassung).
Als Hinweis, nicht als Beleg: in einer fremden Simulation (arXiv 2111.06610, Teile gelesen) war ALINEA mit der kritischen Belegung als Sollwert etwa so schlecht wie keine Steuerung. CTM: Daganzo (1994 und 1995, Transportation Research Part B), nicht gelesen. Alle Literaturangaben vor Veröffentlichung am Original prüfen.
"""
