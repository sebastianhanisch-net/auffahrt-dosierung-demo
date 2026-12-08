"""Konstanten: Regler-Grenzen der Seitenleiste, feste Annahmen, Zufalls-Seeds der Messreihen, Farben und Presets.

Rechenbudget (DEMO-PLAYBOOK §1c): Standardansicht in wenigen Sekunden. Ein Lauf eines Profils (etwa 900 bis 1 400 Schritte à 10 s) braucht auf dem Entwicklungsrechner
etwa 20 ms. Experiment 1 live: 40 Profile, ohne Dosierung und mit fester Einstellung (80 Läufe, etwa 2 s). Experiment 2 live (hinter einem Knopf): 15 Sollwerte
mal 12 Profile (180 Läufe plus 12, etwa 5 s). Alles Größere (Abstimmung auf 40 Profilen mit 64 Kandidaten, 100 Bewertungsprofile je Welt) ist eingefroren (`data/`)."""

# --- Seitenleiste: die Welt von Experiment 1 -------------------------------------------------------------------------------------------------
ERZEUGER = ("G2", "G1")
ERZEUGER_NAMEN = {"G2": "G2: Doppelspitze (rund 60 % der Profile mit Spitze über der Kapazität)", "G1": "G1: Trapez (Nachbau des ersten Erzeugers)"}
DEFAULT_ERZEUGER = "G2"
DELTA_WAHL = (0, 5, 10, 15)                        # Kapazitätsabfall in Prozent
DEFAULT_DELTA = 10
MODI = ("schwelle", "hysterese", "zweikap", "zeitbegrenzt")
MODUS_NAMEN = {"schwelle": "Schwelle", "hysterese": "Hysterese", "zweikap": "Zwei Kapazitäten", "zeitbegrenzt": "zeitbegrenzt (15 min)"}
DEFAULT_MODUS = "schwelle"
SPEICHER_WAHL = (20, 40, 80, 160, 0)               # Auffahrtsspeicher in Fahrzeugen; 0 bedeutet unbegrenzt
DEFAULT_SPEICHER = 0
GEWICHT_WAHL = (1, 2)
DEFAULT_GEWICHT = 1
KAPPA_MIN, KAPPA_MAX, KAPPA_STEP, DEFAULT_KAPPA = 0.84, 1.00, 0.01, 0.94
SEED_MAX, DEFAULT_SEED = 999999, 17                 # Zufalls-Seed der Live-Profile (nicht der eingefrorenen Messreihen)
K_R_FEST = 200.0                                   # K_R der festen Einstellung A0 und der Sollwert-Fenster

# --- Live-Rechnungen ----------------------------------------------------------------------------------------------------------------------------
N_LIVE_E1 = 40                                     # Profile in Experiment 1 (z nur Richtwert, belegt ist die eingefrorene Reihe mit 100 Profilen)
N_LIVE_E2 = 12                                     # Profile je Sollwert in Experiment 2 live
SCHWELLE_Z = 2.0                                   # |z| ab hier gilt ein Gewinn oder Verlust als erkennbar (Kriterium vorab, nie geändert)

# --- Messreihen (tools/rmd_make_tables.py): Zufalls-Seeds, getrennt für Abstimmung und Bewertung ---------------------------------------------------
SEED_BASIS = 21061210 + 100000 * 3                 # 21361210; die Pläne benutzten 8120301.., 20261210.. und 20561210..
N_ABSTIMMUNG, N_BEWERTUNG, N_HALB = 40, 100, 50
SAETZE = {
    # Satz: {Erzeuger: (Abstimmung, Bewertung 1, Bewertung 2)}
    "A": {"G2": (SEED_BASIS + 1, SEED_BASIS + 2, SEED_BASIS + 3), "G1": (SEED_BASIS + 21, SEED_BASIS + 22, SEED_BASIS + 23)},
    "B": {"G2": (SEED_BASIS + 11, SEED_BASIS + 12, SEED_BASIS + 13), "G1": (SEED_BASIS + 31, SEED_BASIS + 32, SEED_BASIS + 33)},
    "C": {"G2": (SEED_BASIS + 41, SEED_BASIS + 42, SEED_BASIS + 43), "G1": (SEED_BASIS + 51, SEED_BASIS + 52, SEED_BASIS + 53)},
}
DATEI_MESSUNG = "rmd_messung.json"

COLOR_OHNE = "#8a8a8a"
COLOR_FEST = "#2F6B65"
COLOR_ABGESTIMMT = "#4c78a8"
COLOR_LINIE = "#c0392b"
COLOR_OTHER = "rgba(150,150,150,0.55)"

DEFAULT_PRESET = "Sollwert passt zum Abfall"
PRESETS = {
    "Sollwert passt zum Abfall": {"erzeuger": "G2", "delta": 10, "modus": "schwelle", "speicher": 0, "gewicht": 1, "kappa": 0.94},
    "Sollwert zu niedrig": {"erzeuger": "G2", "delta": 10, "modus": "schwelle", "speicher": 0, "gewicht": 1, "kappa": 0.88},
    "Kein Abfall, trotzdem dosiert": {"erzeuger": "G2", "delta": 0, "modus": "schwelle", "speicher": 0, "gewicht": 1, "kappa": 0.94},
    "Kleiner Auffahrtsspeicher": {"erzeuger": "G2", "delta": 10, "modus": "schwelle", "speicher": 20, "gewicht": 1, "kappa": 0.94},
    "Abfall nur 15 Minuten": {"erzeuger": "G2", "delta": 10, "modus": "zeitbegrenzt", "speicher": 0, "gewicht": 1, "kappa": 0.94},
    "Wartezeit auf der Auffahrt doppelt": {"erzeuger": "G1", "delta": 10, "modus": "schwelle", "speicher": 0, "gewicht": 2, "kappa": 0.94},
    "Sollwert gleich 1: kein Eingriff": {"erzeuger": "G2", "delta": 10, "modus": "schwelle", "speicher": 0, "gewicht": 1, "kappa": 1.0},
}
PRESET_HELP = {
    "Sollwert passt zum Abfall": "Abfall 10 %, Sollwert 0,94 liegt über 1 − Abfall = 0,90: die feste Einstellung gewinnt (Erzeuger G2, unbegrenzter Auffahrtsspeicher).",
    "Sollwert zu niedrig": "Abfall 10 %, aber Sollwert 0,88 unter 0,90: die feste Einstellung drosselt zu früh und verliert.",
    "Kein Abfall, trotzdem dosiert": "Ohne Kapazitätsabfall gibt es nichts zu gewinnen: die feste Einstellung verlagert Wartezeit von der Strecke auf die Auffahrt und vergrößert sie insgesamt.",
    "Kleiner Auffahrtsspeicher": "Passt nur 20 Fahrzeuge auf die Auffahrt, wird früh voll freigegeben: der Gewinn schrumpft auf etwa null.",
    "Abfall nur 15 Minuten": "Der Abfall hält je Stau höchstens 15 Minuten (Annahme): die feste Einstellung verliert, die abgestimmte gewinnt nichts.",
    "Wartezeit auf der Auffahrt doppelt": "Zählt man die Wartezeit auf der Auffahrt doppelt, verliert die nicht neu abgestimmte feste Einstellung (Erzeuger G1, Abfall 10 %); mit Gewicht 1 gewinnt sie.",
    "Sollwert gleich 1: kein Eingriff": "Sollwert gleich der kritischen Dichte: ALINEA greift nicht ein, der Gewinn ist null. Ein Preset ohne Effekt.",
}
