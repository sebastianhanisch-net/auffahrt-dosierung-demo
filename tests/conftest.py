"""Gemeinsame Fixtures: Wurzelordner im Importpfad, das Diagramm der Strecke und die Mini-Nachfragen, die von Hand gerechnet sind (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rmd_nachfrage as N  # noqa: E402
import rmd_strecke as S  # noqa: E402


@pytest.fixture
def rechteck():
    """Handbeispiel Teil B: eine Stunde lang 6000 Fz/h Hauptstrecke plus 1800 Fz/h Auffahrt (zusammen 7800 gegen 7500 Kapazität), Vorrang p = 0,8."""
    n = int(round(1.0 / S.DT))
    return {"haupt": np.full(n, 6000.0), "rampe": np.full(n, 1800.0), "p": 0.8}


@pytest.fixture(scope="session")
def anstieg():
    """Langsam steigende Nachfrage: von 0,55 auf 1,04 Kapazität in 20 Minuten, Plateau 1 h, Abstieg 30 min; Auffahrtsanteil 1800/7800."""
    return N.trapez_nachfrage(0.55, 1.04, 1 / 3, 1.0, 0.5, 1800.0 / 7800.0)
