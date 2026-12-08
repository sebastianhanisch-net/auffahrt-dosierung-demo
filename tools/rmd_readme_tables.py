"""Tabellen der README aus den eingefrorenen Reihen (data/rmd_messung.json) erzeugen und prüfen.

Die README enthält Blöcke zwischen `<!-- TAB:name -->` und `<!-- /TAB -->`. `--schreiben` setzt sie neu aus den Daten (dieselben Funktionen wie die App),
ohne Argument prüft das Werkzeug nur und meldet Abweichungen (Exit 1). tests/test_claims.py ruft `abweichungen()` auf: die README nennt nur Tabellen, die genau so in den Daten stehen.

Aufruf: <Test-venv-Python> -X utf8 -B tools/rmd_readme_tables.py [--schreiben] < /dev/null
"""

import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import rmd_evaluation as E  # noqa: E402
import rmd_texte as T  # noqa: E402

README = WURZEL / "README.md"
MUSTER = re.compile(r"(<!-- TAB:(?P<name>[a-z0-9_]+) -->\n)(?P<inhalt>.*?)(<!-- /TAB -->)", re.S)


def markdown(tabelle: dict) -> str:
    """Dict aus Spalten → Markdown-Tabelle (ein | in einer Zelle würde Spalten brechen: Zellen enthalten keins)."""
    kopf = list(tabelle)
    zeilen = list(zip(*[tabelle[k] for k in kopf], strict=True))
    for z in zeilen:
        assert all("|" not in str(c) for c in z), z
    out = ["| " + " | ".join(kopf) + " |", "|" + "|".join(" --- " for _ in kopf) + "|"]
    out += ["| " + " | ".join(str(c) for c in z) + " |" for z in zeilen]
    return "\n".join(out) + "\n"


def erzeuge(name: str) -> str:
    if name == "kriterien":
        return markdown(E.tabelle_kriterien())
    if name == "welten":
        return markdown(E.tabelle_alle_welten())
    if name.startswith("fenster"):
        return markdown(E.tabelle_fenster(int(name.removeprefix("fenster"))))
    if name == "sprung":
        return markdown(E.tabelle_sprung_anstieg(E.sprung_anstieg()))
    if name == "einheit":
        return markdown(E.tabelle_zaehleinheit())
    if name == "kernfragen":
        return "\n".join(t + "\n" for _, t in E.kernfragen())
    if name == "grenzen":
        return T.GRENZEN_TABELLE.strip("\n") + "\n"
    if name == "annahmen":
        return T.ANNAHMEN_MARKDOWN.strip("\n") + "\n"
    raise KeyError(name)


def bloecke(text: str) -> list[tuple[str, str]]:
    return [(m.group("name"), m.group("inhalt")) for m in MUSTER.finditer(text)]


def abweichungen(text: str | None = None) -> list[str]:
    """Namen der Blöcke, deren Inhalt von der Erzeugung abweicht, und ein Hinweis, wenn die README gar keine Blöcke hat."""
    text = README.read_text(encoding="utf-8") if text is None else text
    bl = bloecke(text)
    if not bl:
        return ["keine Tabellenblöcke in der README"]
    return [name for name, inhalt in bl if inhalt != erzeuge(name)]


def schreibe() -> int:
    text = README.read_text(encoding="utf-8")
    neu = MUSTER.sub(lambda m: m.group(1) + erzeuge(m.group("name")) + m.group(4), text)
    if neu != text:
        README.write_text(neu, encoding="utf-8", newline="\n")
    return len(bloecke(neu))


if __name__ == "__main__":
    if "--schreiben" in sys.argv:
        print(f"{schreibe()} Tabellenblöcke geschrieben")
    else:
        fehler = abweichungen()
        print("README-Tabellen stimmen mit den Daten überein" if not fehler else "Abweichungen: " + ", ".join(fehler))
        sys.exit(1 if fehler else 0)
