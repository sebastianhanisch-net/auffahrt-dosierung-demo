# Auffahrt-Dosierung: wann hilft ALINEA? – Streamlit-Demo

Drittes Stück der Linie **Verkehrsfluss** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die App läuft unter [sebastianhanisch-auffahrt-dosierung-demo.streamlit.app](https://sebastianhanisch-auffahrt-dosierung-demo.streamlit.app/); der Code liegt in [sebastianhanisch-net/auffahrt-dosierung-demo](https://github.com/sebastianhanisch-net/auffahrt-dosierung-demo). Vehikel ist **ALINEA**, ein Rückkopplungsregler für die Zufahrtsdosierung (englisch ramp metering) einer Auffahrt; gerechnet wird auf dem **Zelltransmissionsmodell** (englisch Cell Transmission Model, CTM) mit einer Einfädelstelle. Aufgabe: messen, **wann** eine Dosierung die Gesamtverzögerung senkt und wann nicht, wenn der Kapazitätsabfall im Stau (englisch capacity drop) bekannt, falsch geschätzt oder zeitlich begrenzt ist. Alle Zahlen sind Annahmen und erfundene Daten eines Lehrmodells, keine Verkehrsplanung und keine Beratung. Verwandt in derselben Linie sind zelltransmission-demo, kapazitaetsabfall-demo, stringstabilitaet-demo und nagel-schreckenberg-demo; sie sind hier nur benannt, nicht verlinkt.

## Warum dieses Problem

Die Dosierung einer Auffahrt soll den Stau auf der Hauptstrecke verhindern, indem sie die Zufahrt drosselt, solange die Dichte noch unter dem Wert bleibt, bei dem die Strecke zusammenbricht. Ob das gelingt, hängt am Kapazitätsabfall: im Stau fließt weniger ab als davor. Wer die Strecke mit einem Sollwert unterhalb der kritischen Dichte regelt, tauscht Wartezeit auf der Auffahrt gegen weniger Stau auf der Strecke; der Tausch lohnt nur, wenn der Sollwert zum Abfall passt. Diese Demo misst, **für welche Annahmen** das gilt.

## Kernfrage

**Wann senkt eine abgestimmte Dosierung die Gesamtverzögerung, und wovon hängt es ab?** Vier Teilfragen, jede mit ihren Bedingungen im selben Satz: (1) wie viel gewinnt eine abgestimmte Einstellung bei bekanntem, anhaltendem Abfall; (2) wovon hängt das Vorzeichen einer festen Einstellung ab; (3) was ändern ein kleiner Auffahrtsspeicher und ein zeitlich begrenzter Abfall; (4) wie hängt der Gewinn an der Zähleinheit (Wartezeit der Auffahrt einfach oder doppelt gezählt). Dazu zwei Experimente in der App: eine Welt wählen und abgestimmte, feste und konstante Einstellung vergleichen (Experiment 1), und das Sollwert-Fenster der festen Einstellung messen (Experiment 2).

## Modell

* **Einheiten:** km, h, Fz/km (Dichte ρ), Fz/h (Fluss q), km/h; Fahrzeugstunden (Fz·h) für Verzögerungen.
* **Strecke:** CTM (Godunov) mit Dreieck-Diagramm je Spur, v_f = 100 km/h, w = 20 km/h, ρ_j = 150 Fz/km, drei Spuren: Kapazität Q = 7500 Fz/h, kritische Dichte ρ_c = 75 Fz/km. 24 Zellen, Zeitschritt Δt = 10 s (CFL-Zahl 1). Der Kern `rmd_ctm.py` ist eine Kopie des Kerns der ersten Demo der Linie (nur das Präfix ist geändert; `tests/test_kopien.py` prüft es).
* **Einfädelstelle:** Auffahrt in Zelle 12 (von 0 an gezählt). Passt Hauptstrecke plus Auffahrt in das Empfangen der Zelle, fließt beides; sonst bekommt die Hauptstrecke den mittleren der drei Werte (ihr Senden, der Anteil p des Empfangens, das Empfangen abzüglich des Sendens der Auffahrt) und die Auffahrt den Rest. Der Vorrang p der Hauptstrecke liegt je Profil zwischen 0,5 und 0,9. Gemessen wird in Zelle 13.
* **ALINEA:** Integralregler, alle 60 s (6 Schritte): r ← r + K_R · (κ ρ_c − ρ_Mess), begrenzt auf 200 bis 1800 Fz/h. Sollwert κ mal kritische Dichte. **Konstante Rate** ist die Vergleichseinstellung ohne Rückkopplung (ein Parameter). Der **Speicher** der Auffahrt fasst B Fahrzeuge (20, 40, 80, 160 oder unbegrenzt); ist die Schlange länger, wird voll freigegeben (englisch queue override).
* **Kapazitätsabfall:** an der Einfädelzelle fließt bei Abfall nur (1 − δ) Q ab, δ = 5, 10 oder 15 % (und 0 % als Vergleich). Vier Modelle, wann der Abfall gilt: **Schwelle** (solange Senden der Zelle davor plus Auffahrtsrate die Kapazität übersteigen), **Hysterese** (an bei Überschreiten der Kapazität, aus erst unter der abgesenkten Kapazität), **zwei Kapazitäten** (solange die Zelle davor gestaut ist) und **zeitbegrenzt** (wie zwei Kapazitäten, aber höchstens 90 Schritte, also 15 Minuten, je Stau; die 15 Minuten sind eine Annahme).
* **Nachfrage:** zwei erfundene Erzeuger (G1 Trapez, G2 Doppelspitze) auf SplitMix64 (`rmd_rng.py`); Profile sind aus (Erzeuger, Zufalls-Seed, Position) bestimmt.
* **Gewinn:** Verzögerung ohne Dosierung minus Verzögerung mit Dosierung, in Fz·h. Die Wartezeit auf der Auffahrt zählt mit Gewicht 1 (oder 2). **Prozent** ist die Summe der Gewinne geteilt durch die Summe der Verzögerungen ohne Dosierung über die Bewertungsprofile; **z** ist Mittel der gepaarten Gewinne geteilt durch den Standardfehler. „Erkennbar“ heißt |z| ≥ 2.
* **Handformel:** die Punktwarteschlange (Rechtecknachfrage eine Stunde lang) erklärt das Vorzeichen: V = ½ (λ − c) λ / c; mit Abfall fließt ohne Dosierung c = (1 − δ) Q, mit ALINEA c = κ Q. Der Gewinn hat das Vorzeichen von κ − (1 − δ). Sie erklärt das Vorzeichen, nicht die Größe: bei der Sprungnachfrage des Handbeispiels (Abfall 10 %, Sollwert 0,94) dosiert ALINEA in der Strecke nicht (Experiment 2 und Tabelle unten).
* Formeln und Symbole stehen im 📐-Expander der App.

## Methodik

* **Abstimmen und Bewerten getrennt:** die Einstellung wird auf 40 Profilen gewählt (Raster 49 ALINEA-Kandidaten aus K_R und κ, davon der Nullregler, der nie dosiert; 15 konstante Raten von 400 bis 1800 Fz/h) und auf 100 anderen Profilen bewertet (zwei Hälften zu 50, andere Zufalls-Seeds als bei der Abstimmung). Die **feste Einstellung** A0 (K_R 200, κ 0,94) wird nicht abgestimmt.
* **Drei Sätze** (A, B, C) mit je eigenen Zufalls-Seeds (`rmd_constants.py`): Satz A ist die Hauptreihe in der App, B und C sind Kreuzproben. Die Kriterien stehen vor der Messung fest (`tools/rmd_make_tables.py`, Kopf der Datei) und werden je Satz ausgewertet.
* **Welten:** Erzeuger, Abfallmodell, Abfall, Speicher; Satz A misst mehr Welten als die Kreuzproben.
* **Zufalls-Seeds** sind von allen anderen Demos getrennt gewählt; nichts wurde auf die Befunde hin abgestimmt.

## Befunde (gemessen, keine Behauptungen)

Alle Tabellen und die vier Antworten stehen als Blöcke zwischen `<!-- TAB:… -->`-Marken und sind aus `data/rmd_messung.json` erzeugt (`tools/rmd_readme_tables.py`); `tests/test_claims.py` baut sie neu und vergleicht sie Zeile für Zeile mit dieser README. Gewinn in % der Verzögerung ohne Dosierung, z in Klammern, „erkennbar“ heißt |z| ≥ 2. Satz A ist die Hauptreihe (die App zeigt ihn), B und C sind Kreuzproben mit anderen Zufalls-Seeds und eigener Abstimmung; sie messen nur die Kernwelten (13 statt 21).

### Die vier Kernfragen

<!-- TAB:kernfragen -->
**1. Wie viel gewinnt eine abgestimmte Einstellung, wenn der Abfall bekannt ist und anhält?** Schwelle, unbegrenzter Speicher, 100 Bewertungsprofile: Erzeuger G2 bei Abfall 5 % +0,6 % (z +1,5), 10 % +17,8 % (z +4,4), 15 % +25,6 % (z +5,5); Erzeuger G1 bei 10 % +23,6 % (z +8,2), 15 % +37,1 % (z +8,7). In den Kreuzproben (andere Zufalls-Seeds, getrennte Abstimmung) hat die Abstimmung bei G2 und Abfall 5 % in 0 von 3 Sätzen, bei 10 % in 3 von 3 und bei 15 % in 3 von 3 Sätzen einen erkennbaren Gewinn (z ≥ 2). Eine konstante Rate (ein Parameter, ohne Rückkopplung) gewinnt in Satz A in 19 von 21 Welten höchstens +1 %; die Ausnahmen in Satz A: G1, Schwelle, Abfall 10 %, Speicher unbegrenzt: +2,2 % (z +1,5); G1, Schwelle, Abfall 15 %, Speicher unbegrenzt: +4,1 % (z +2,4). Der größte Gewinn der konstanten Rate in den anderen Sätzen: Satz B +0,8 %, Satz C +0,0 %. Gilt nur bei bekanntem, anhaltendem Abfall; die Prozentzahlen hängen am Erzeuger und am Satz (G2, Schwelle, Abfall 10 %, unbegrenzter Speicher: Satz A +17,8 %, Satz B +8,8 %, Satz C +18,3 %).

**2. Wovon hängt das Vorzeichen der festen Einstellung ab?** Vom Sollwert im Verhältnis zu 1 − Abfall. Erzeuger G2, Abfall 10 % (1 − Abfall = 0,90): Sollwert 0,88 −9,0 %, 0,90 +0,4 %, 0,92 +12,3 %, 0,95 +17,8 %, 0,98 +0,0 %. Ohne Abfall verliert jeder gemessene Sollwert von 0,86 bis 0,98, bei 0,94 −99,7 %. Das Muster (Verlust unter 1 − Abfall − 0,02, Gewinn von 1 − Abfall + 0,03 bis 0,96, bei Sollwerten ab 0,98 höchstens +2 %) hält bei G2 in 87 von 87 geprüften Zeilen (vier Abfälle, 3 Sätze), bei G1 in 79 von 87; die 8 Ausnahmen bei G1 sind alle beim Sollwert 0,98 mit Gewinn über +2 % (größter Gewinn +10,6 %). Nur für die **feste** Einstellung, Schwelle, unbegrenzter Speicher.

**3. Was ändern ein kleiner Auffahrtsspeicher und ein zeitbegrenzter Abfall?** Abgestimmt, G2, Schwelle, Abfall 10 %: Speicher unbegrenzt +17,8 % (z +4,4), 160 Fz +7,5 % (z +6,2), 80 Fz +4,3 % (z +6,3), 40 Fz +2,3 % (z +5,9), 20 Fz +0,9 % (z +3,9). Einen erkennbaren Gewinn (z ≥ 2) hat die Abstimmung in dieser Welt (G2, Schwelle, Abfall 10 %) bei Speicher 40 Fz in 3 von 3 Sätzen, bei 20 Fz in 1 von 3 Sätzen. Hält der Abfall je Stau höchstens 15 Minuten (Annahme), gewinnt die abgestimmte Einstellung in Satz A bei Abfall 5 / 10 / 15 % +0,0 / +0,0 / −1,1 % (z +0,0 / +0,0 / −0,5) (erkennbarer Gewinn in 0 von 9 Fällen über alle Sätze; größter Gewinn +3,8 % mit z +1,6, Satz C, Abfall 15 %), die feste Einstellung κ 0,94 −62,5 / −28,4 / −13,8 %.

**4. Wie hängt der Gewinn an der Zähleinheit?** Dosieren verlagert Wartezeit von der Strecke auf die Auffahrt. Zählt die Wartezeit auf der Auffahrt doppelt (Gewicht 2), ergibt sich in Satz A, bewertet mit Gewicht 2 (Schwelle, unbegrenzter Speicher): G1, Abfall 10 %: auf Gewicht 1 abgestimmt −11,8 % (z −3,7), auf Gewicht 2 neu abgestimmt +4,0 % (z +2,0); G2, Abfall 10 %: auf Gewicht 1 abgestimmt +3,8 % (z +2,6), auf Gewicht 2 neu abgestimmt +3,8 % (z +2,6); G2, Abfall 5 %: auf Gewicht 1 abgestimmt −0,4 % (z −1,7), auf Gewicht 2 neu abgestimmt +0,0 % (z +0,0). Für G1 bei Abfall 10 % und auf Gewicht 1 abgestimmt lautet der Gewinn bei Gewicht 2 in den Sätzen A / B / C: −11,8 / −5,7 / −4,3 % (z −3,7 / −1,7 / −1,8). Auf Gewicht 2 neu abgestimmt ist der Gewinn bei Gewicht 2 in Satz A in 3 von 3 Welten nicht schlechter als null (z ≥ −2).
<!-- /TAB -->

### Vorab festgelegte Kriterien

Die Kriterien stehen vor dem ersten Lauf im Kopf von `tools/rmd_make_tables.py`. Die Tabelle zeigt, wie viele Fälle sie je Satz erfüllen (K1 zählt Verstöße, K2 die Sollwerte mit erkennbarem Gewinn bei Abfall 5 %, W1 und Z1 „k von m“, W2 die Abstimmungen am Rand des Rasters, W3 den Gewinn von A* beim zeitbegrenzten Abfall gegen den bei Schwelle, F1 die Welten, in denen die konstante Rate höchstens +1 % gewinnt).

<!-- TAB:kriterien -->
| Kriterium | Satz A | Satz B | Satz C |
| --- | --- | --- | --- |
| K1 G2: Vorzeichen der festen Einstellung folgt κ − (1 − Abfall), Verstöße | 0 von 29 | 0 von 29 | 0 von 29 |
| K1 G1: Vorzeichen der festen Einstellung folgt κ − (1 − Abfall), Verstöße | 3 von 29 | 3 von 29 | 2 von 29 |
| K2 G2: Sollwerte mit erkennbarem Gewinn bei Abfall 5 % (verlangt höchstens 2) | 1 | 1 | 1 |
| K2 G1: Sollwerte mit erkennbarem Gewinn bei Abfall 5 % (verlangt höchstens 2) | 2 | 1 | 2 |
| W1: erkennbarer Gewinn von A* bei Abfall ≥ 10 % und Speicher 40 oder 20 Fz | 4 von 5 | 2 von 4 | 2 von 4 |
| W2: Abstimmungen am Rand des Rasters | 0 von 42 | 1 von 26 | 0 von 26 |
| W3: Gewinn von A*, zeitbegrenzter Abfall 10 % gegen Schwelle 10 % (G2, unbegrenzt), in % | +0,0 gegen +17,8 | +0,0 gegen +8,8 | +0,0 gegen +18,3 |
| Z1: auf Gewicht 2 abgestimmt, bei Gewicht 2 nicht schlechter als null (z ≥ −2) | 3 von 3 | 3 von 3 | 3 von 3 |
| F1: konstante Rate gewinnt höchstens +1 %, Welten; größter Gewinn in % | 19 von 21; +4,1 | 13 von 13; +0,8 | 13 von 13; +0,0 |
<!-- /TAB -->

### Sprung gegen Anstieg (Handbeispiel, ohne Zufall)

Bei einer Rechtecknachfrage (6000 plus 1800 Fz/h, eine Stunde lang) liefert ALINEA (K_R 200, κ 0,94) bei Abfall 10 % dieselbe Verzögerung wie ohne Dosierung, 608,2 Fz·h: Die Strecke bricht sofort zusammen, danach fließen an der Einfädelzelle nur 6750 Fz/h ab, und die Messzelle dahinter misst 67,5 Fz/km, weniger als den Sollwert von 70,5 Fz/km. Für ALINEA ist dort freier Verkehr, die Rate bleibt bei 1800 Fz/h. Die Handformel der Punktwarteschlange rechnet für dieselbe Nachfrage 1820/3 = 606,67 Fz·h ohne Dosierung und mit Sollwert 0,94 einen Gewinn von 191,77 Fz·h (31,6 %); sie erklärt das Vorzeichen des Gewinns, aber nicht seine Größe. Beim langsamen Anstieg (von 0,55 auf 1,04 Kapazität in 20 Minuten, Plateau 1 Stunde, Abstieg 30 Minuten; ALINEA mit K_R 50) dosiert ALINEA, und bei diesem einen Anstiegsprofil folgt das Vorzeichen κ − 0,90, bis auf 0,98: bei κ 0,88 und 0,90 verliert sie (−49,7 und −22,7 %), bei 0,94 gewinnt sie +24,2 %, und bei 0,98 dosiert sie nicht mehr (Verzögerung wie ohne Dosierung).

<!-- TAB:sprung -->
| Nachfrage | Einstellung | Verzögerung (Fz·h) | gegen ohne Dosierung (%) |
| --- | --- | --- | --- |
| Sprung | ohne Dosierung | 608,2 | – |
| Sprung | ALINEA K_R 200, κ 0,94 | 608,2 | – |
| Anstieg | ohne Dosierung | 1201,7 | – |
| Anstieg | ALINEA K_R 50, κ 0,88 | 1798,7 | −49,7 |
| Anstieg | ALINEA K_R 50, κ 0,90 | 1474,5 | −22,7 |
| Anstieg | ALINEA K_R 50, κ 0,92 | 1178,9 | +1,9 |
| Anstieg | ALINEA K_R 50, κ 0,94 | 910,8 | +24,2 |
| Anstieg | ALINEA K_R 50, κ 0,96 | 1183,5 | +1,5 |
| Anstieg | ALINEA K_R 50, κ 0,98 | 1201,7 | – |
<!-- /TAB -->

### Das Sollwert-Fenster der festen Einstellung (Satz A, K_R 200, Schwelle, unbegrenzter Speicher)

Die Spalte „Handformel %“ rechnet nicht mit den Profilen der Erzeuger, sondern mit einer Rechtecknachfrage von 7800 Fz/h über eine Stunde (Punktwarteschlange).

Abfall 5 %, 100 Bewertungsprofile je Erzeuger:

<!-- TAB:fenster5 -->
| Sollwert κ | G2: Gewinn % (z) | G1: Gewinn % (z) | Handformel % |
| --- | --- | --- | --- |
| 0,86 | −83,2 (−7,1) | −108,6 (−12,3) | −120,9 |
| 0,88 | −61,6 (−6,8) | −81,4 (−11,4) | −91,9 |
| 0,90 | −42,0 (−6,5) | −57,2 (−10,7) | −64,2 |
| 0,92 | −24,3 (−6,2) | −35,6 (−9,7) | −37,7 |
| 0,94 | −9,0 (−5,4) | −18,4 (−8,7) | −12,3 |
| 0,95 | −1,9 (−2,0) | −7,0 (−4,6) | +0,0 |
| 0,96 | +1,8 (+3,2) | +2,7 (+3,2) | +12,0 |
| 0,98 | +0,0 (−1,0) | +4,0 (+2,9) | +35,4 |
| 1,00 | +0,0 (+0,0) | +0,0 (+0,0) | +57,8 |
<!-- /TAB -->

Abfall 10 %:

<!-- TAB:fenster10 -->
| Sollwert κ | G2: Gewinn % (z) | G1: Gewinn % (z) | Handformel % |
| --- | --- | --- | --- |
| 0,86 | −19,5 (−6,9) | −34,7 (−7,1) | −34,6 |
| 0,88 | −9,0 (−4,6) | −18,1 (−4,6) | −16,9 |
| 0,90 | +0,4 (+0,2) | −3,3 (−1,0) | +0,0 |
| 0,92 | +12,3 (+5,2) | +13,2 (+5,1) | +16,1 |
| 0,94 | +18,2 (+5,2) | +20,9 (+8,1) | +31,6 |
| 0,95 | +17,8 (+4,4) | +23,6 (+8,2) | +39,1 |
| 0,96 | +8,7 (+3,0) | +19,8 (+6,5) | +46,4 |
| 0,98 | +0,0 (−1,0) | +8,3 (+3,2) | +60,6 |
| 1,00 | +0,0 (+0,0) | +0,0 (+0,0) | +74,3 |
<!-- /TAB -->

### Alle Welten (Satz A)

<!-- TAB:welten -->
| Erzeuger | Abfallmodell | Abfall | Speicher | ohne Dosierung (Fz·h je Profil) | A* abgestimmt | konstante Rate | feste Einstellung A0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | Schwelle | 10 % | unbegrenzt | 1154,4 | +23,6 % (+8,2) | +2,2 % (+1,5) | +20,9 % (+8,1) |
| G1 | Schwelle | 15 % | unbegrenzt | 1666,9 | +37,1 % (+8,7) | +4,1 % (+2,4) | +37,4 % (+9,4) |
| G2 | Hysterese | 10 % | unbegrenzt | 547,3 | +17,8 % (+4,4) | −0,2 % (−1,3) | +18,2 % (+5,1) |
| G2 | Schwelle | 5 % | unbegrenzt | 294,1 | +0,6 % (+1,5) | −0,4 % (−1,8) | −9,0 % (−5,4) |
| G2 | Schwelle | 5 % | 20 Fz | 294,1 | +0,0 % (+0,0) | −0,1 % (−1,0) | −1,5 % (−5,8) |
| G2 | Schwelle | 5 % | 40 Fz | 294,1 | +0,1 % (+0,7) | −0,1 % (−1,1) | −1,6 % (−4,8) |
| G2 | Schwelle | 10 % | unbegrenzt | 546,5 | +17,8 % (+4,4) | −0,2 % (−1,4) | +18,2 % (+5,2) |
| G2 | Schwelle | 10 % | 20 Fz | 546,5 | +0,9 % (+3,9) | +0,0 % (+0,0) | +0,3 % (+1,1) |
| G2 | Schwelle | 10 % | 40 Fz | 546,5 | +2,3 % (+5,9) | +0,0 % (−0,1) | +2,1 % (+4,9) |
| G2 | Schwelle | 10 % | 80 Fz | 546,5 | +4,3 % (+6,3) | −0,1 % (−0,5) | +4,6 % (+7,0) |
| G2 | Schwelle | 10 % | 160 Fz | 546,5 | +7,5 % (+6,2) | −0,1 % (−0,5) | +7,8 % (+7,6) |
| G2 | Schwelle | 15 % | unbegrenzt | 903,0 | +25,6 % (+5,5) | +0,0 % (+0,5) | +29,0 % (+5,5) |
| G2 | Schwelle | 15 % | 20 Fz | 903,0 | +1,4 % (+3,9) | +0,0 % (+0,3) | +0,8 % (+1,8) |
| G2 | Schwelle | 15 % | 40 Fz | 903,0 | +3,4 % (+6,4) | +0,1 % (+0,5) | +3,5 % (+6,1) |
| G2 | zeitbegrenzt (15 min) | 5 % | unbegrenzt | 172,0 | +0,0 % (+0,0) | −0,6 % (−1,9) | −62,5 % (−5,8) |
| G2 | zeitbegrenzt (15 min) | 10 % | unbegrenzt | 219,7 | +0,0 % (+0,0) | −0,6 % (−1,7) | −28,4 % (−4,7) |
| G2 | zeitbegrenzt (15 min) | 10 % | 40 Fz | 219,7 | −0,4 % (−1,0) | −0,1 % (−1,1) | −7,0 % (−7,7) |
| G2 | zeitbegrenzt (15 min) | 15 % | unbegrenzt | 271,4 | −1,1 % (−0,5) | −0,4 % (−1,7) | −13,8 % (−3,4) |
| G2 | Zwei Kapazitäten | 5 % | unbegrenzt | 284,3 | +2,5 % (+2,1) | −0,7 % (−1,9) | −10,5 % (−5,0) |
| G2 | Zwei Kapazitäten | 10 % | unbegrenzt | 521,7 | +20,3 % (+5,0) | −0,5 % (−1,6) | +17,3 % (+4,9) |
| G2 | Zwei Kapazitäten | 15 % | unbegrenzt | 860,7 | +30,7 % (+5,4) | −0,1 % (−0,7) | +29,0 % (+5,5) |
<!-- /TAB -->

### Zähleinheit: Wartezeit der Auffahrt einfach oder doppelt (Satz A)

<!-- TAB:einheit -->
| Erzeuger | Abfall | auf Gewicht 1 abgestimmt, bewertet mit Gewicht 1 | auf Gewicht 1 abgestimmt, bewertet mit Gewicht 2 | auf Gewicht 2 abgestimmt, bewertet mit Gewicht 2 |
| --- | --- | --- | --- | --- |
| G1 | 10 % | +23,6 % (+8,2) | −11,8 % (−3,7) | +4,0 % (+2,0) |
| G2 | 5 % | +0,6 % (+1,5) | −0,4 % (−1,7) | +0,0 % (+0,0) |
| G2 | 10 % | +17,8 % (+4,4) | +3,8 % (+2,6) | +3,8 % (+2,6) |
<!-- /TAB -->

Die Prozentzahlen streuen: die beiden Hälften zu je 50 Bewertungsprofilen weichen bei A* in den 47 Welten um bis zu 9,3 Prozentpunkte voneinander ab (Median 0,4 Prozentpunkte; in 16 der 47 Welten um mindestens 1 Prozentpunkt). In der Welt G2, Schwelle, Abfall 10 %, unbegrenzter Speicher liegt der Gewinn von A* in den Sätzen A, B und C bei +17,8, +8,8 und +18,3 %. Die Prozentzahlen sind deshalb Größenordnungen für diese Annahmen, keine Vorhersagen.

## Ehrliche Grenzen

<!-- TAB:annahmen -->
**Annahmen.** Alle Zahlen (Strecke, Fundamentaldiagramm, Nachfrage, Abfall, Einfädelregel, Reglerparameter, Raster) sind erfundene Annahmen eines Lehrmodells. Die Dosierung ist **ALINEA mit der Dichte der Messzelle**
statt der Belegung; ihre Verstärkung $K_R$ (Fz/h je Fz/km) ist nicht mit den Zahlen der Literatur (Fz/h je Prozent Belegung) vergleichbar. Der Kapazitätsabfall ist kein fester Wert; die Spanne 0 bis 15 % ist eine Annahme.
Das Modell *zeitbegrenzt* (höchstens 15 Minuten je Stau) ist eine **Annahme dieser Demo**; die Dauer ist nicht an der Literatur belegt.

**Grenzen.** Die Gewinne gelten für die erfundenen Profile (Erzeuger G1 und G2), die Strecke und die in den Tabellen genannten Welten; mit anderen Erzeugern ändern sich die Prozentzahlen (G1 und G2 unterscheiden sich schon in den gemessenen Welten, siehe die Tabelle der Welten).
Die abgestimmte Einstellung kennt den Abfall und den Speicher der Welt und wird auf 40 eigenen Profilen gewählt, das Raster hat 49 Kandidaten (K_R 25 bis 800, Sollwert 0,84 bis 1 und „nie dosieren“) für ALINEA und 15 konstante Raten für den Gegner. Gewinne und Verluste sind Mittel
über 100 Bewertungsprofile; die Streuung zwischen den zwei Hälften zu je 50 Profilen kann mehrere Prozentpunkte betragen. In einigen Welten ist der Gewinn der abgestimmten Einstellung nicht erkennbar oder negativ (Tabelle der Welten).
Mit Feldzahlen zu ALINEA vergleicht die Demo nichts; gegen Messdaten ist nichts geprüft.

**Bekannte Probleme.** Das Live-Ergebnis in Experiment 1 beruht auf 40 Profilen: z ist dort ein Richtwert, belegt ist die eingefrorene Reihe mit 100 Profilen. Welten, die nicht eingefroren sind (alle, die die Tabelle der Welten nicht nennt, und Gewicht 2 außer in
den drei Zähleinheit-Welten), zeigen nur die Live-Rechnung der festen Einstellung.
<!-- /TAB -->

Wo die Annahmen enden:

<!-- TAB:grenzen -->
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Der Abfall gilt, solange der Stau besteht (Schwelle, Zwei Kapazitäten)** | Gilt er höchstens 15 Minuten je Stau (zeitbegrenzt, eine Annahme), hat die abgestimmte Einstellung in keiner Reihe einen erkennbaren Gewinn (höchstens +3,8 %), und die feste Einstellung verliert (Kernfrage 3). | kapazitaetsabfall-demo (Abfallmodelle ohne Regler) |
| **Der Abfall ist bekannt, wenn abgestimmt wird** | Die Abstimmung sieht den Abfall des Szenarios. Ein falsch angenommener Abfall verschiebt den günstigen Sollwert (Experiment 2); wie gut sich der Abfall im Betrieb schätzen lässt, zeigt die Demo nicht. | – |
| **Unbegrenzter oder großer Auffahrtsspeicher** | Bei kleinem Speicher wird früh voll freigegeben, und der Gewinn schrumpft (Kernfrage 3). Ein Rückstau auf die Stadtstraße, Umlenkung und Wegewahl sind nicht modelliert. | – |
| **Jeder Fahrer zählt gleich** | Zählt die Wartezeit auf der Auffahrt doppelt, kann das Vorzeichen der nicht neu abgestimmten Einstellung kippen (Erzeuger G1, Kernfrage 4). Andere Gewichte sind nicht gemessen. | – |
| **Eine Strecke, eine Einfädelung, Messzelle 13, Periode 60 s** | Mehrere Auffahrten, Koordination und Messverzug sind nicht gemessen; die Rückkopplung ist ohne Totzeit gerechnet. | windup-pi-demo, regelung-verzug-demo (lineare Regelstrecken) |
| **Eine konstante Rate (ein Parameter)** | Ein Zeitplan mit mehreren Raten ist nicht gemessen; die konstante Rate ist hier der einfache Gegner, nicht „die feste Dosierung“. | – |
| **Erfundene Nachfrageprofile (G1 und G2)** | Die Prozentzahlen hängen am Erzeuger: G1 und G2 unterscheiden sich in den Gewinnen deutlich, Feldprofile sind nicht geprüft. | – |
<!-- /TAB -->

* **Keine Tests im Browser:** Die Tests prüfen die Oberfläche mit Streamlits AppTest (in der CI unter Linux); Darstellung und Mausbedienung im Browser prüfen sie nicht.
* **Die Abfallmodelle sind Annahmen:** welches Modell eine echte Auffahrt beschreibt, zeigen die Messungen dieser Demo nicht; die Befunde gelten je Modell.
* **Die Literaturangaben** stehen im 📐-Expander der App. Die Originalaufsätze zu ALINEA und zum Zelltransmissionsmodell sind dort nach den genannten neueren, frei lesbaren Arbeiten zitiert.

## Befunde und Korrekturen gegenüber dem Plan

Der Plan (Messungen eines Vorläufers mit anderen Zufalls-Seeds) wurde mit eigenem Streckenmodul, eigenen Erzeugern und eigenen Zufalls-Seeds neu gemessen; wo sich etwas gegenüber den vorab festgelegten Kriterien verschob, steht es hier. Entscheidung E4 a: der schwächere Aufhänger (Frage nach dem Wann, nicht eine behauptete Überlegenheit), keine Q-Variante, die Versuche 3 und 4 des Plans entfallen.

* **K1 gilt für G2, nicht für G1:** die Verstöße sind bei G2 0 von 87 Zeilen, bei G1 8 von 87; alle liegen beim Sollwert 0,98 (G1 gewinnt dort in Satz A bei Abfall 5, 10 und 15 % +4,0, +8,3 und +10,6 %, mehr als die erlaubten +2 %). Das Fenster der festen Einstellung ist bei G1 breiter.
* **F1 gilt nicht überall:** die konstante Rate gewinnt in Satz A bei G1 mit Abfall 10 % +2,2 % (z +1,5) und mit Abfall 15 % +4,1 % (z +2,4); in G2 und in den Sätzen B und C bleibt sie bei höchstens +0,8 %. Eine allgemeine Aussage über die konstante Rate ist deshalb nicht belegt, nur „in 19 von 21 Welten höchstens +1 %“.
* **Abfall 5 %:** die abgestimmte Einstellung hat bei G2 in keinem der drei Sätze einen erkennbaren Gewinn (+0,6, +0,6, +0,2 % mit z +1,5, +1,7, +1,4).
* **Kleiner Speicher (W1; G2, Schwelle, Abfall 10 und 15 %):** bei 40 Fz hat die Abstimmung in allen drei Sätzen einen erkennbaren Gewinn, bei 20 Fz nur in Satz A (+0,9 %, z +3,9; in B −0,0 %, in C +0,6 %, z +1,9).
* **Zähleinheit:** das Vorzeichen der auf Gewicht 1 abgestimmten Einstellung kippt bei G1 und Abfall 10 % in allen drei Sätzen (−11,8, −5,7, −4,3 %), erkennbar aber nur in Satz A (z −3,7; −1,7 und −1,8 in B und C). Auf Gewicht 2 neu abgestimmt ist der Gewinn bei Gewicht 2 in 3 von 3 Welten je Satz nicht schlechter als null (Z1).
* **Streuung zwischen den Sätzen:** G2, Abfall 10 %: +17,8, +8,8 und +18,3 % (Satz B liegt weit darunter; z bleibt bei +4,5).
* **Handformel gegen Strecke:** die Handformel erklärt das Vorzeichen; bei der Sprungnachfrage des Handbeispiels (Abfall 10 %, κ 0,94) dosiert ALINEA in der Strecke nicht, die Handformel nennt trotzdem +31,6 %.
* **Handformel gegen die zweite Demo der Linie:** `kapazitaetsabfall-demo` hat keine Handformel-Datei zum Kopieren, sondern eine eigene Fließkomma-Fassung (`flaeche_rechteck`) und eine Schrittrechnung (`hand_lauf`); `tests/test_kopien.py` speichert den Hash von `rmd_handformel.py` und vergleicht die Flächen für vier Nachfrage-Abfall-Paare mit beiden Fassungen, wenn der Nachbarordner vorliegt (Schrittrechnung auf 0,2 % genau, Fließkomma-Fassung auf 12 Stellen). Die übrigen Kopien (CTM-Kern, Zufallszahlen, `modul_frisch.py`) prüft derselbe Test.

## Tests

`python -m pytest tests -q` (Test-venv, `requirements-dev.txt`): **178 Tests**. Laufzeit 119 s in einem Lauf (rechnerabhängig, Messung vom 2026-12-08).

* **Strecke** (`test_strecke.py`): Handwerte der Punktwarteschlange (Teil B des Handbeispiels), Erhaltung der Fahrzeuge in allen Läufen, der Nullregler und die Rate 1800 sind keine Dosierung, ALINEA stationär bei Dichte gleich κ ρ_c, die Einfädelregel von Hand, jedes Abfallmodell von Hand und mit Zweig-Test (jedes weicht irgendwo ab), der Speicher.
* **Orakel** (`test_oracle_auffahrt_dosierung.py`): die Verzögerung aus den Summenkurven (Zugang minus Abgang, ohne die Zellsumme der Demo) auf erzeugten Profilen, vier Abfallmodellen und drei Einstellungen; die Handformel in exakten Brüchen gegen eine Schrittrechnung und gegen die Strecke; Randfälle ohne und mit geringer Nachfrage.
* **Handformel** (`test_handformel.py`): 1820/3, 414,89, 191,77 und −102,42 als Brüche, das Vorzeichen folgt κ − (1 − δ), der Gleichstand.
* **Kopien** (`test_kopien.py`): `rmd_ctm.py` (normalisiert) und `rmd_rng.py` sind byte-gleich mit ihren Vorlagen; der Vergleich mit dem Nachbarn läuft nur, wenn dessen Ordner vorliegt; für `rmd_handformel.py` gibt es einen Hash-Test und den Wertevergleich mit `kapazitaetsabfall-demo`.
* **Nachfrage** (`test_nachfrage.py`): Erzeuger deterministisch aus dem Zufalls-Seed, Grenzen der Profile, Handwerte des Trapezes.
* **Verdikte, Presets, Layout** (`test_verdicts.py`, `test_presets.py`, `test_layout.py`): Verdikte an von Hand gesetzten Werten, jedes Preset zeigt das in seiner Hilfe genannte Urteil, jeder Regler der Seitenleiste hebt die Markierung des Presets auf.
* **Messreihen** (`test_tabellen.py`): `data/rmd_messung.json` ist vollständig und endlich, Kriterien und Tabellen der App stimmen mit den Reihen; `tools/rmd_make_tables.py --check` rechnet eine Teilmenge neu und vergleicht.
* **Aussagen** (`test_claims.py`, `test_texte.py`): jede Tabelle dieser README wird aus den Reihen neu gebildet, die Sätze mit Zahlen sind als Aussagen über ganze Reihen geprüft (Zählungen über alle Sätze und Welten), die App-Texte stehen wörtlich hier, verbotene Formulierungen kommen nicht vor.
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), beide Experimente einzeln (`test_app_experimente.py`), Footer, Laufzeit-Importe, `modul_frisch.py`.

Die CI läuft unter Linux (`ubuntu-latest`). Nicht von Tests geprüft: Darstellung und Mausbedienung im Browser.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets, Zwischenstand der Messläufe |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Ergebnis, vier Kernfragen, zwei Experimente, Grenzen, Annahmen, 📐-Expander |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update der Cloud neu (Kopie aus der ersten Demo der Linie) |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `rmd_constants.py` | Regler-Grenzen, feste Annahmen, Zufalls-Seeds der Sätze, Farben, Presets |
| `rmd_ctm.py` | CTM-Kern (Senden, Empfangen, Zeitschritt); Kopie des Kerns der ersten Demo der Linie, nur das Präfix geändert |
| `rmd_evaluation.py` | Analysen, Verdikte, Kernantworten und Kriterien aus den eingefrorenen Reihen |
| `rmd_handformel.py` | Handformel der Punktwarteschlange in exakten Brüchen |
| `rmd_layout.py` | Fester Kopf (Stylesheet) |
| `rmd_nachfrage.py` | Nachfrage-Erzeuger G1 und G2 |
| `rmd_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `rmd_regler.py` | ALINEA, konstante Rate, Raster, Abstimmung, Gewinnstatistik |
| `rmd_rng.py` | Zufallszahlen (SplitMix64, byte-gleiche Kopie der Vorlage) |
| `rmd_strecke.py` | Strecke mit Einfädelstelle, Abfallmodelle, Speicher, Verzögerung |
| `rmd_texte.py` | Texte der App (Grenzen, Annahmen, Mathe-Block) |
| `rmd_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `data/rmd_messung.json` | eingefrorene Messreihen (Fenster, Welten, Zähleinheit, Handbeispiel) |
| `tools/rmd_make_tables.py` | erzeugt `data/` neu (wiederaufnehmbar) und prüft eine Teilmenge (`--check`) |
| `tools/rmd_readme_tables.py` | erzeugt die Tabellen dieser README aus `data/` |
| `tests/` | Kern, Handformel, Orakel, Kopien, Nachfrage, Verdikte, Presets, Tabellen, Aussagen, Texte, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Keine Messdaten:** nichts ist gegen reale Zähldaten oder eine echte Auffahrt geprüft.
* **Kein Zeitplan mit mehreren konstanten Raten** und keine Vorhersage der Nachfrage.
* **Keine anderen Regler** (zum Beispiel Rückkopplung mit Vorsteuerung, koordinierte Dosierung mehrerer Auffahrten): nicht gemessen.
* **Keine Aussage über andere Strecken:** eine Einfädelstelle, drei Spuren, eine Richtung.
* **Kein PDF-Export** der Ergebnisse.

## Lokal ausführen

```bash
pip install -r requirements-dev.txt
streamlit run app.py
pytest tests/ -v
```

Die eingefrorenen Reihen neu erzeugen: `python tools/rmd_make_tables.py --teil alles --satz A` (und B, C; danach `--zusammenbauen`; längere Laufzeit, rund eine halbe Stunde je Satz); `python tools/rmd_make_tables.py --check` rechnet eine Teilmenge nach und vergleicht. Die Tabellen dieser README setzt `python tools/rmd_readme_tables.py --schreiben` neu aus `data/`.

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
