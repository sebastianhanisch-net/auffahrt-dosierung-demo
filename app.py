"""Auffahrt-Dosierung: wann hilft ALINEA? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine dreispurige Strecke mit einer Einfädelung (Zelltransmissionsmodell), erfundene Tagesprofile, Kapazitätsabfall in vier Modellen und ALINEA gegen eine abgestimmte
konstante Rate und eine nicht abgestimmte feste Einstellung. Aufbau nach DEMO-PLAYBOOK §2; Messreihen in data/, erzeugt von tools/rmd_make_tables.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import rmd_constants as C
import rmd_evaluation as E
import rmd_handformel as H
import rmd_regler as R
import rmd_texte as T
from rmd_layout import dunkles_design, kopf_css
from rmd_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from rmd_visualization import build_fenster, build_gewinne, build_zeitreihe

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Auffahrt-Dosierung – Sebastian Hanisch", layout="wide")

dez, vz = E.dez, E.vz


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return E.analyse_live(settings)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in rmd_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚦 Auffahrt-Dosierung: wann hilft ALINEA?")
st.markdown(
    """
Eine **Auffahrt-Dosierung** (englisch ramp metering) hält Fahrzeuge an der Auffahrt zurück, damit auf der Autobahn weniger Stau entsteht. **ALINEA** ist eine einfache Regel dafür: Ein **Integralregler** stellt die
Freigaberate der Auffahrt so nach, dass die gemessene Dichte hinter der Einfädelung einen **Sollwert** hält (einen Anteil κ der kritischen Dichte). Das lohnt sich in diesem Modell nur, wenn ein zusammengebrochener Verkehr
weniger Fahrzeuge je Stunde abfließen lässt als ein fließender: dem **Kapazitätsabfall** δ. Gemessen wird in **Fahrzeugstunden Verzögerung**, gegen eine Strecke ohne Dosierung, gegen eine auf denselben 40 Profilen
abgestimmte konstante Rate (15 Raten gegen 49 ALINEA-Kandidaten) und gegen eine nicht abgestimmte feste Einstellung. Die Antwort auf „Wann hilft ALINEA?“ hat vier Teile: der Sollwert im Verhältnis zu 1 − δ, der Platz auf der Auffahrt (**Auffahrtsspeicher**), das Modell des Abfalls und die Zähleinheit.

*Alle Daten sind erfunden; das Anwendungsbeispiel ist eine dreispurige Autobahn mit einer Einfädelung und Tagesprofilen der Nachfrage. Das ist ein Lehrmodell, keine Verkehrsplanung und keine Beratung.*

Weiter unten: **🎯 Ergebnis (Experiment 1)**, **❓ Vier Kernfragen**, **🔬 Experiment 2**, **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander
**📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/auffahrt-dosierung-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Ampel an der Auffahrt lässt Autos einzeln auf die Autobahn. Hier lohnt sich das Warten nur, wenn ein Stau weniger Autos durchlässt als eine volle, aber noch fließende Strecke, und wenn die Ampel so eingestellt ist, dass sie mehr durchbringt als der Stau. Bremst sie zu stark, schadet sie. Bremst sie zu spät, bleibt der Stau. Die Demo rechnet erfundene Tagesverläufe durch und vergleicht eine passend eingestellte Ampel, eine fest eingestellte und einen starren Takt mit dem Fall ohne Ampel. Gezählt wird die verlorene Zeit auf der Autobahn und auf der Auffahrt zusammen. Alle Werte sind angenommen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/auffahrt-dosierung-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Auffahrt-Dosierung", expanded=True):
    st.markdown(
        r"""
1. **Strecke.** Drei Spuren, 24 Zellen à 0,278 km, Zeitschritt 10 s (CFL-Zahl 1). Je Spur das Dreiecksdiagramm der Linie ($v_f = 100$ km/h, $w = 20$ km/h, $\rho_j = 150$ Fz/km), zusammen
   Kapazität $Q = 7500$ Fz/h und kritische Dichte $\rho_c = 75$ Fz/km. In Zelle 12 fädelt die Auffahrt ein; die Hauptstrecke hat Vorrang $p$ (0,5 bis 0,9).
2. **Kapazitätsabfall.** Gilt der Abfall, fließen an der Einfädelzelle nur $(1 - \delta)\,Q$ ab, mit $\delta$ = 0 bis 15 %. Vier **Modelle** legen fest, wann der Abfall gilt: *Schwelle* (solange die Nachfrage die Kapazität übersteigt),
   *Hysterese* (aus erst unter der abgesenkten Kapazität), *Zwei Kapazitäten* (solange die Zelle davor gestaut ist) und *zeitbegrenzt* (wie Zwei Kapazitäten, aber höchstens 15 Minuten je Stau; die 15 Minuten sind eine Annahme).
3. **ALINEA.** Alle 60 Sekunden wird die Freigaberate $r$ nachgeführt: $r \leftarrow r + K_R\,(\kappa\,\rho_c - \rho_{13})$, begrenzt auf 200 bis 1800 Fz/h, mit der gemessenen Dichte $\rho_{13}$ der Zelle 13. Liegt sie über dem Sollwert, wird gebremst.
   Die **feste Einstellung** der Demo ist $K_R = 200$ mit wählbarem Sollwert $\kappa$; die **abgestimmte** Einstellung wählt $K_R$ und $\kappa$ aus einem Raster von 49 Kandidaten (darunter „nie dosieren“) auf 40 eigenen Profilen.
4. **Auffahrtsspeicher.** Passen höchstens $B$ Fahrzeuge auf die Auffahrt, wird bei längerer Schlange voll freigegeben (Queue Override).
5. **Zählen.** Verzögerung in Fahrzeugstunden (Fz·h) = Zeit auf Strecke, Zugang und Auffahrt minus Freifahrtzeit, jeder Fahrer gleich gewichtet. Gewinn = Verzögerung ohne Dosierung minus mit Dosierung, **gepaart** je Profil;
   „%“ = Summe der Gewinne ÷ Summe der Verzögerung ohne Dosierung; $z$ = mittlerer Gewinn ÷ Standardfehler.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen. (Sie gilt für die Welt in der Seitenleiste.)")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Welt (Experiment 1)**")
    erzeuger = st.radio("Erzeuger der Nachfrage", C.ERZEUGER, key="erzeuger_radio", format_func=lambda e: C.ERZEUGER_NAMEN[e], help="Erfundene Tagesprofile der Nachfrage: G2 mit Doppelspitze, G1 trapezförmig.")
    delta = st.select_slider("Kapazitätsabfall δ (%)", C.DELTA_WAHL, key="delta_select", help="Anteil der Kapazität, der im Stau verloren geht. Null: es gibt nichts zu gewinnen.")
    modus = st.selectbox("Abfallmodell", C.MODI, key="modus_select", format_func=lambda m: C.MODUS_NAMEN[m], help="Wann der Abfall gilt: Schwelle, Hysterese, Zwei Kapazitäten oder zeitbegrenzt (15 Minuten je Stau, Annahme).")
    speicher = st.select_slider("Auffahrtsspeicher (Fahrzeuge)", C.SPEICHER_WAHL, key="speicher_select", format_func=E.speicher_text,
                                help="Wie viele Fahrzeuge auf der Auffahrt warten dürfen; bei längerer Schlange wird voll freigegeben.")
    gewicht = st.radio("Gewicht der Wartezeit auf der Auffahrt", C.GEWICHT_WAHL, key="gewicht_radio", horizontal=True, help="1: jeder Fahrer zählt gleich. 2: Wartezeit auf der Auffahrt zählt doppelt.")
    st.markdown("**Feste Einstellung**")
    kappa = st.slider("Sollwert κ (Anteil der kritischen Dichte)", *bounds("kappa_slider"), step=C.KAPPA_STEP, key="kappa_slider",
                      help="ALINEA mit K_R = 200 hält die Dichte hinter der Einfädelung bei κ mal der kritischen Dichte.")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed der 40 Live-Profile", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Profile ziehen", width="stretch", on_click=randomize_seed)

sync_query_params({"erzeuger_radio": erzeuger, "delta_select": int(delta), "modus_select": modus, "speicher_select": int(speicher), "gewicht_radio": int(gewicht),
                   "kappa_slider": round(float(kappa), 2), "seed_input": int(seed)})

settings = E.Settings(erzeuger, int(delta), modus, int(speicher), int(gewicht), round(float(kappa), 2), int(seed))

# --- Ergebnis (Experiment 1) --------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.subheader("🔬 Experiment 1: Eine Einstellung, vier Welten")
st.caption(
    f"Welt der Seitenleiste: Abfall {settings.delta} % ({C.MODUS_NAMEN[settings.modus]}), Auffahrtsspeicher {E.speicher_text(settings.speicher)}, Erzeuger {settings.erzeuger}, "
    f"Gewicht {settings.gewicht}. Live: {C.N_LIVE_E1} Profile aus dem Zufalls-Seed {settings.seed} (Rechenzeit wenige Sekunden)."
)
with st.spinner(f"Rechne {C.N_LIVE_E1} Profile ohne und mit Dosierung (wenige Sekunden) …"):
    a = _analyse(settings)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Verzögerung ohne Dosierung (Fz·h je Profil)", dez(a.ohne), help="Mittel über die Live-Profile; bei Gewicht 2 zählt die Wartezeit auf der Auffahrt doppelt.")
m2.metric("mit fester Einstellung (Fz·h je Profil)", dez(a.mit), delta=f"{vz(a.mit - a.ohne)} gegen ohne Dosierung", delta_color="inverse")
m3.metric("Gewinn (%)", "–" if a.st["prozent"] != a.st["prozent"] else vz(a.st["prozent"]), help="Summe der Gewinne ÷ Summe der Verzögerung ohne Dosierung. Positiv: die Dosierung hilft.")
m4.metric("z (Richtwert, n = 40)", dez(a.st["z"]), help="Mittlerer Gewinn ÷ Standardfehler; ab |z| ≥ 2 gilt ein Gewinn oder Verlust als erkennbar.")
kind, text = E.verdikt_live(a, settings)
getattr(st, kind)(text)
st.plotly_chart(build_zeitreihe(a.verlauf_ohne, a.verlauf_mit, settings.kappa), width="stretch", key="zeitreihe_chart")
st.caption(f"Profil Nr. {a.beispiel + 1} der Live-Profile (das erste mit Verzögerung ohne Dosierung): Dichte der Messzelle, Freigaberate und Schlange auf der Auffahrt, ohne Dosierung (grau) und mit der festen Einstellung (grün).")
st.markdown(
    f"**Wohin die Wartezeit wandert** (Mittel je Profil, Fz·h): ohne Dosierung Strecke und Zugang {dez(a.ohne_strecke)}, Auffahrt {dez(a.ohne_auffahrt)}; "
    f"mit fester Einstellung Strecke und Zugang {dez(a.mit_strecke)}, Auffahrt {dez(a.mit_auffahrt)}."
)

st.markdown("**Abgestimmt gegen fest (eingefroren, 100 Bewertungsprofile, Abstimmung auf 40 eigenen Profilen):**")
tab = E.tabelle_welt(settings)
if tab is None:
    st.info(E.hinweis_nicht_eingefroren(settings))
else:
    st.dataframe(tab["zeilen"], hide_index=True, width="stretch")
    kind, text = E.verdikt_welt(tab["row"], settings)
    getattr(st, kind)(text)
    st.plotly_chart(build_gewinne(tab["balken"]), width="stretch", key="gewinne_chart")

# --- Kernfragen ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Vier Kernfragen")
st.caption("Die Antworten stammen aus den eingefrorenen Messreihen (data/, Zufalls-Seeds und Bedingungen in der README); gemessen in dieser Demo, an erfundenen Daten und nur in den genannten Welten.")
for kind, text in E.kernfragen():
    getattr(st, kind)(text)
with st.expander("Alle eingefrorenen Welten (Gewinn in % der Verzögerung ohne Dosierung, z in Klammern)"):
    st.dataframe(E.tabelle_alle_welten(), hide_index=True, width="stretch")
    st.caption(E.fussnote_welten())

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Das Sollwert-Fenster")
st.markdown(
    "Die **Handformel** der Punktwarteschlange sagt das Vorzeichen: Ohne Dosierung fließt im Stau nur $(1 - \\delta)\\,Q$ ab, mit ALINEA etwa $\\kappa\\,Q$; die Dosierung gewinnt genau dann, wenn $\\kappa > 1 - \\delta$. "
    "Die Strecke zeigt, wo das gilt und wo nicht: Der Gewinn **verschwindet bei Sollwerten nahe 1 (G2) oder schrumpft (G1)**; im Anstiegsbeispiel unten (Abfall 10 %, K_R 50) erreicht die Dichte den Sollwert 0,98 vor dem Zusammenbruch nicht und liegt danach darunter."
)
d2 = st.select_slider("Kapazitätsabfall δ (%) für das Fenster", C.DELTA_WAHL, value=10, key="e2_delta")
serien, hand = E.fenster_serien(int(d2))
live = st.session_state.get("e2_live")
live_punkte = None
if live and live[0] == settings and live[1] == int(d2):
    live_punkte = ([k for k, _, _ in live[2]], [p for _, p, _ in live[2]])
st.plotly_chart(build_fenster(serien, int(d2) / 100.0, hand=hand, live=live_punkte), width="stretch", key="fenster_chart")
st.dataframe(E.tabelle_fenster(int(d2)), hide_index=True, width="stretch")
st.caption("Die Spalte und die Linie „Handformel“ rechnen nicht mit den Profilen der Erzeuger, sondern mit einer Rechtecknachfrage von 7800 Fz/h über eine Stunde (Punktwarteschlange).")
kind, text = E.verdikt_fenster(int(d2))
getattr(st, kind)(text)
with st.expander("Das Fenster der Seitenleiste live nachmessen"):
    st.caption(f"{len(R.KAPPA_LIVE)} Sollwerte × {C.N_LIVE_E2} Profile; Rechenzeit wenige Sekunden. Es gilt die Welt der Seitenleiste mit dem Abfall aus dem Regler oben (δ = {int(d2)} %).")
    if st.button("📏 Live nachmessen", key="e2_live_knopf"):
        with st.spinner(f"Rechne {len(R.KAPPA_LIVE)} Sollwerte mal {C.N_LIVE_E2} Profile (wenige Sekunden) …"):
            st.session_state["e2_live"] = (settings, int(d2), E.fenster_live(E.Settings(settings.erzeuger, int(d2), settings.modus, settings.speicher, 1, settings.kappa, settings.seed)))
    live = st.session_state.get("e2_live")
    if live and live[0] == settings and live[1] == int(d2):
        kind, text = E.verdikt_fenster_live(live[2], int(d2), settings)
        getattr(st, kind)(text)
    elif live:
        st.info("Die Seitenleiste oder der Abfall hat sich seit der letzten Messung geändert: bitte erneut nachmessen.")

st.markdown("**Sprunghafte Nachfrage gegen langsamen Anstieg** (Handbeispiel, ohne Zufall, eine Stunde, Abfall 10 %): Beim Sprung dieses Handbeispiels misst die Zelle hinter der Einfädelung nach dem Zusammenbruch 67,5 Fz/km, weniger als den Sollwert von 70,5 Fz/km: ALINEA bremst nicht.")
st.dataframe(E.tabelle_sprung_anstieg(E.sprung_anstieg()), hide_index=True, width="stretch")
kind, text = E.verdikt_sprung_anstieg(E.sprung_anstieg())
getattr(st, kind)(text)
with st.expander("Handformel gegen Strecke"):
    kappas = (0.88, 0.90, 0.92, 0.94, 0.96)
    st.dataframe(
        {"Sollwert κ": [dez(k, 2) for k in kappas],
         "Gewinn laut Handformel (Fz·h)": [dez(float(H.gewinn(7800.0, 0.10, k)), 1) for k in kappas],
         "Vorzeichen": ["Verlust" if k < 0.9 else ("Gleichstand" if k == 0.9 else "Gewinn") for k in kappas]},
        hide_index=True, width="stretch",
    )
    st.caption("Punktwarteschlange, Nachfrage 7800 Fz/h eine Stunde lang, Abfall 10 %, Kapazität 7500 Fz/h (Handrechnung im Test). Die Handformel erklärt das Vorzeichen, nicht die Größe: in der Strecke liegt der Umschlag zwischen 0,90 und 0,92.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.GRENZEN_TABELLE)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.ANNAHMEN_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/auffahrt-dosierung-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Autobahn mit einer Auffahrt, die Nachfrage im Tagesverlauf und der Kapazitätsabfall. Gesucht ist, ob eine Dosierung der Auffahrt die gesamte Verzögerung senkt.

| Symbol | Bedeutung |
|---|---|
| $Q$, $\rho_c$ | größter Fluss der Strecke (Kapazität) und die Dichte, bei der er erreicht wird |
| $\delta$ | Kapazitätsabfall: Anteil der Kapazität, der im Stau verloren geht |
| $r$ | Freigaberate der Auffahrt in Fahrzeugen je Stunde |
| $\kappa$ | Sollwert als Anteil der kritischen Dichte |
| $K_R$ | wie stark der Regler auf eine Abweichung reagiert |
| $\rho_{13}$ | gemessene Dichte hinter der Einfädelung |
| $V$, $G$ | Verzögerung in Fahrzeugstunden; Gewinn gegen den Fall ohne Dosierung |
| $\lambda$, $c$ | Nachfrage und Abfluss in der Überschlagsrechnung von Hand |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/auffahrt-dosierung-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.MATHE_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
