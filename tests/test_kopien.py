"""Kopier-Tests: `rmd_ctm.py` (CTM-Kern) und `rmd_rng.py` (SplitMix64) sind Kopien, die in Schwesterdemos der Linie wörtlich wiederkehren.

Zwei Prüfungen je Datei: (1) gespeicherter Hash über den Quelltext (Zeilenende LF, Präfix `rmd_` durch `@@_` ersetzt; läuft immer);
(2) Vergleich mit dem Nachbarordner, wenn er neben diesem Ordner liegt (überspringt sich sonst, der Hash-Test läuft trotzdem).
Der Hash ist der des eingefrorenen Kerns aus zelltransmission-demo (`ztm_ctm.py`, 7202 Bytes); wer den Kern ändert, ändert ihn in allen Kopien und trägt den neuen Hash hier ein.
Die Handformel der Punktwarteschlange (`rmd_handformel.py`) ist keine Datei-Kopie: die Schwesterdemo zum Kapazitätsabfall (`kapazitaetsabfall-demo`, Stück 2) hat keine eigene Handformel-Datei,
sondern in `kfa_engpass.py` eine Fließkomma-Fassung mit Grundlast (`flaeche_rechteck`) und eine Schrittrechnung (`hand_lauf`). Darum gibt es hier (1) einen gespeicherten Hash der eigenen Datei
(läuft immer) und (2) einen Vergleich der Werte mit der Fassung im Nachbarordner, wenn er da ist; die Fläche wird außerdem gegen die Schrittrechnung geprüft (tests/test_handformel.py)."""

import hashlib
import importlib
import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent.parent
HASH_CTM = "50052510301576dcb0edfffe5aa1ef3f69445c507288935fe41dfe7f2efa7808"
HASH_RNG = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
HASH_HANDFORMEL = "75607dff0f82034ba74056a29755fd103ca6fd44a5ca811fe2dea4b62bc3a864"
# Nachbarn, die den CTM-Kern kopieren: (Ordner, Datei, Präfix); unveröffentlicht, liegen nur lokal daneben.
NACHBARN = (("zelltransmission-demo", "ztm_ctm.py", "ztm_"), ("kapazitaetsabfall-demo", "kfa_ctm.py", "kfa_"))


def _normiert(pfad: Path, praefix: str) -> str:
    return pfad.read_bytes().decode("utf-8").replace("\r\n", "\n").replace(praefix, "@@_")


def _hash(pfad: Path, praefix: str) -> str:
    return hashlib.sha256(_normiert(pfad, praefix).encode("utf-8")).hexdigest()


def test_ctm_quelltext_stimmt_mit_dem_gespeicherten_hash_ueberein():
    assert _hash(WURZEL / "rmd_ctm.py", "rmd_") == HASH_CTM


def test_rng_quelltext_stimmt_mit_dem_gespeicherten_hash_ueberein():
    assert _hash(WURZEL / "rmd_rng.py", "rmd_") == HASH_RNG


def test_handformel_quelltext_stimmt_mit_dem_gespeicherten_hash_ueberein():
    """Wer `rmd_handformel.py` ändert, trägt den neuen Hash hier ein und prüft den Vergleich mit dem Nachbarn (nächster Test)."""
    assert _hash(WURZEL / "rmd_handformel.py", "rmd_") == HASH_HANDFORMEL


def test_handformel_gibt_dieselben_werte_wie_die_fassung_in_kapazitaetsabfall_demo():
    """Nachbar `kfa_engpass.py`: `flaeche_rechteck(0, λ, 1, c)` (Grundlast null, eine Stunde) und die Schrittrechnung `hand_lauf` mit Abfall δ und Nennkapazität Q.
    Beide rechnen dieselbe Fläche ½ (λ − c) λ / c wie `rmd_handformel.flaeche`; der Nachbarordner wird nur gelesen (kein Bytecode dort)."""
    ordner = WURZEL.parent / "kapazitaetsabfall-demo"
    if not (ordner / "kfa_engpass.py").is_file():
        pytest.skip("kapazitaetsabfall-demo liegt nicht neben diesem Ordner")
    import rmd_handformel as H

    alt = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ordner))
    try:
        kfa = importlib.import_module("kfa_engpass")
    finally:
        sys.path.remove(str(ordner))
        sys.dont_write_bytecode = alt
    schritte = int(round(3600.0 / kfa.DT_S))
    for lam, delta in ((7800.0, 0.10), (7800.0, 0.05), (8200.0, 0.15), (9000.0, 0.10)):
        c = (1.0 - delta) * 7500.0
        hand = float(H.flaeche(lam, c))
        assert hand == pytest.approx(kfa.flaeche_rechteck(0.0, lam, 1.0, c), rel=1e-12, abs=0), (lam, delta)
        assert hand == pytest.approx(kfa.hand_lauf([lam] * schritte, 7500.0, delta).flaeche, rel=2e-3), (lam, delta)


def test_rng_ist_die_vorlage_des_website_repos_falls_vorhanden():
    vorlage = WURZEL.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if not vorlage.is_file():
        pytest.skip("Vorlage nicht neben diesem Ordner")
    assert _normiert(vorlage, "rmd_") == _normiert(WURZEL / "rmd_rng.py", "rmd_")


@pytest.mark.parametrize("ordner, datei, praefix", NACHBARN)
def test_ctm_kopie_im_nachbarordner_ist_gleich_bis_auf_den_praefix(ordner, datei, praefix):
    kopie = WURZEL.parent / ordner / datei
    if not kopie.is_file():
        pytest.skip(f"{ordner} liegt nicht neben diesem Ordner")
    assert _normiert(kopie, praefix) == _normiert(WURZEL / "rmd_ctm.py", "rmd_")


def test_der_kern_wird_wirklich_benutzt():
    """Die Strecke rechnet Senden und Empfangen mit dem Kern: gleiche Werte wie die Formeln aus dem Plan (je Spur min(v_f ρ, Q) bzw. min(Q, w (ρ_j − ρ)))."""
    import numpy as np

    import rmd_strecke as S

    rho = np.linspace(0.0, 450.0, 91)                    # 3 Spuren: 0 bis ρ_j · 3
    s, r = S.senden_empfangen(rho)
    rn = rho / 3
    assert np.allclose(s, 3 * np.minimum(100.0 * rn, 2500.0), rtol=0, atol=1e-9)
    assert np.allclose(r, 3 * np.minimum(2500.0, 20.0 * (150.0 - rn)), rtol=0, atol=1e-9)
