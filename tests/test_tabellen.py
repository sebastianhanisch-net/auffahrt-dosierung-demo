"""Eingefrorene Messreihen (`data/rmd_messung.json`): Aufbau, Erhaltung, Zufalls-Seeds, Gegenprobe durch Neu-Rechnen einer Teilmenge (relative Toleranz 1e-7, plattformfest als Band)
und eine Gegenprobe mit veränderter Datei (der Vergleich schlägt wirklich an)."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

import rmd_constants as C
import rmd_evaluation as E

WURZEL = Path(__file__).resolve().parent.parent


def _tool():
    spec = importlib.util.spec_from_file_location("rmd_make_tables", WURZEL / "tools" / "rmd_make_tables.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def daten():
    return E.laden()


def test_aufbau_der_reihen(daten):
    assert set(daten) == {"meta", "k", "w", "z", "hand"}
    sets = {s: [k for k in daten["w"] if k.startswith(f"{s}|")] for s in "ABC"}
    assert len(sets["A"]) == 21 and len(sets["B"]) == 13 and len(sets["C"]) == 13                # Satz A mit Zusatzwelten, B und C nur die Kernwelten
    assert all(len([k for k in daten["k"] if k.startswith(f"{s}|")]) == 8 for s in "ABC")        # 2 Erzeuger × 4 Abfälle
    assert all(len([k for k in daten["z"] if k.startswith(f"{s}|")]) == 3 for s in "ABC")
    assert set(next(iter(daten["k"].values()))["kappa"]) == {str(k) for k in E.R.KAPPA_FENSTER}


def test_meta_stimmt_mit_den_konstanten_ueberein(daten):
    m = daten["meta"]
    assert m["seed_basis"] == C.SEED_BASIS == 21361210
    assert m["saetze"] == {s: {g: list(v) for g, v in e.items()} for s, e in C.SAETZE.items()}
    assert (m["n_abstimmung"], m["n_bewertung"], m["raster_alinea"], m["raster_fest"]) == (40, 100, 49, 15)


def test_fahrzeugerhaltung_in_jedem_lauf(daten):
    assert max(r["bilanz_max"] for w in daten["w"].values() for r in w["res"].values()) < 1e-8


def test_jede_welt_hat_drei_einstellungen_und_hundert_profile(daten):
    for key, w in daten["w"].items():
        assert set(w["res"]) == {"A*", "F*", "A0"}, key
        assert all(r["n"] == 100 and r["gewinne"] + r["verluste"] <= 100 for r in w["res"].values()), key
        assert w["res"]["A0"]["einstellung"] == ["alinea", 200.0, 0.94], key


def test_gewaehlte_einstellungen_liegen_im_raster(daten):
    raster_a = {tuple(c) for c in E.R.RASTER_ALINEA}
    raster_f = {tuple(c) for c in E.R.RASTER_FEST}
    for key, w in daten["w"].items():
        assert tuple(w["res"]["A*"]["einstellung"]) in raster_a and tuple(w["res"]["F*"]["einstellung"]) in raster_f, key


def test_neu_rechnen_einer_teilmenge_stimmt_mit_der_datei_ueberein():
    """`--check` rechnet eine Fensterzeile, eine Welt mit den gespeicherten Einstellungen und das Handbeispiel neu (rund eine halbe Minute)."""
    assert _tool().pruefe() == 0


def test_der_vergleich_schlaegt_bei_veraenderter_datei_an(daten):
    t = _tool()
    kopie = copy.deepcopy(daten["k"]["A|G2|0.10"])
    assert t.nahe(kopie, daten["k"]["A|G2|0.10"])
    kopie["kappa"]["0.95"]["prozent"] += 1e-3
    assert not t.nahe(kopie, daten["k"]["A|G2|0.10"])
    assert t.nahe(1.0, 1.0 + 1e-9) and not t.nahe(1.0, 1.001) and not t.nahe([1, 2], [1, 2, 3])


def test_datei_ist_lf_und_gueltiges_json():
    roh = (WURZEL / "data" / C.DATEI_MESSUNG).read_bytes()
    assert b"\r\n" not in roh and json.loads(roh)["meta"]["seed_basis"] == C.SEED_BASIS
