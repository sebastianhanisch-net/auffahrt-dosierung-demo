"""Texte: die App-Texte stehen wörtlich in der README, Zahlen im Text sind die Konstanten des Codes, verbotene Formulierungen kommen nirgends vor."""

import re
from pathlib import Path

import pytest

import rmd_constants as C
import rmd_regler as R
import rmd_strecke as S
import rmd_texte as T

WURZEL = Path(__file__).resolve().parent.parent
README = (WURZEL / "README.md").read_text(encoding="utf-8")
TEXT_DATEIEN = ["README.md", "app.py", "rmd_texte.py", "rmd_evaluation.py", "rmd_constants.py", "rmd_visualization.py", "rmd_presets.py"]
VERBOTEN = [
    r"\bträgt\b", r"\btragen\b", r"\bSchwanz\b", r"Saatwert", r"abgestimmt nie Schaden", r"nie schädlich", r"bringt nichts", r"Annahmenpaket",
    r"\bgeplant\b", r"\bfolgt noch\b", r"läuft lokal", r"(?<!Zufalls-)Seed(?!_)",
]


def test_app_texte_stehen_wortlich_in_der_readme():
    for name, text in (("Tabelle Grenzen", T.GRENZEN_TABELLE), ("Annahmen", T.ANNAHMEN_MARKDOWN)):
        assert text.strip("\n") in README, name


@pytest.mark.parametrize("datei", TEXT_DATEIEN)
def test_keine_verbotenen_formulierungen(datei):
    text = (WURZEL / datei).read_text(encoding="utf-8")
    for muster in VERBOTEN:
        treffer = [m.group(0) for m in re.finditer(muster, text)]
        # die Verbotsliste selbst steht nicht in den geprüften Dateien; rmd_constants darf „Seed“ nur in Namen wie SEED_BASIS tragen
        assert not treffer, (datei, muster, treffer[:3])


def test_zahlen_in_den_texten_sind_die_konstanten():
    assert len(R.RASTER_ALINEA) == 49 and len(R.RASTER_FEST) == 15
    assert C.N_ABSTIMMUNG == 40 and C.N_BEWERTUNG == 100 and C.N_HALB == 50
    assert "auf 40 eigenen Profilen" in T.ANNAHMEN_MARKDOWN and "49 Kandidaten" in T.ANNAHMEN_MARKDOWN and "15 konstante Raten" in T.ANNAHMEN_MARKDOWN
    assert "über 100 Bewertungsprofile" in T.ANNAHMEN_MARKDOWN.replace("\n", " ") and "zu je 50 Profilen" in T.ANNAHMEN_MARKDOWN
    assert min(k[1] for k in R.RASTER_ALINEA[1:]) == 25.0 and max(k[1] for k in R.RASTER_ALINEA[1:]) == 800.0
    assert min(k[2] for k in R.RASTER_ALINEA[1:]) == 0.84 and max(k[2] for k in R.RASTER_ALINEA[1:]) == 1.0
    assert S.ZB_SCHRITTE * S.DT_S == 15 * 60 and "15 Minuten" in T.ANNAHMEN_MARKDOWN
    assert S.RATE_MIN == 200.0 and S.RATE_MAX == 1800.0 and S.PERIODE * S.DT_S == 60.0
    assert "Messzelle 13, Periode 60 s" in T.GRENZEN_TABELLE


def test_readme_nennt_modell_und_methodik_wie_der_code():
    assert "Raster 49 ALINEA-Kandidaten" in README and "15 konstante Raten von 400 bis 1800 Fz/h" in README
    assert (R.RASTER_FEST[0][1], R.RASTER_FEST[-1][1]) == (400.0, 1800.0)
    assert "auf 40 Profilen gewählt" in README and "auf 100 anderen Profilen bewertet" in README
    assert "Q = 7500 Fz/h" in README and "ρ_c = 75 Fz/km" in README and "24 Zellen, Zeitschritt Δt = 10 s" in README
    assert (S.Q_CAP, S.RHO_C, S.ZELLEN, S.DT_S) == (7500.0, 75.0, 24, 10.0)
    assert "Port 11313" in README
    assert "port = 11313" in (WURZEL / ".streamlit" / "config.toml").read_text(encoding="utf-8")


def test_readme_hat_den_platzhalter_fuer_den_fuss_und_keine_todos():
    assert "TODO" not in README and "@@" not in README
    assert README.rstrip().endswith("[Interaktive Demos](https://sebastianhanisch.net/demos.html).")
