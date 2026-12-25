"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import rmd_constants as C
import rmd_strecke as S


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_zeitreihe(ohne, mit, kappa):
    """Ein Profil, zwei Läufe (ohne Dosierung, feste Einstellung): Dichte der Messzelle, Dosierrate und Auffahrtsschlange über die Zeit."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.07,
                        subplot_titles=("Dichte der Messzelle 13 (Fz/km)", "Rate, mit der die Auffahrt freigegeben wird (Fz/h)", "Schlange auf der Auffahrt (Fz)"))
    for lauf, name, farbe in ((ohne, "ohne Dosierung", C.COLOR_OHNE), (mit, "feste Einstellung", C.COLOR_FEST)):
        v = lauf["verlauf"]
        fig.add_trace(go.Scatter(x=v["t"], y=v["dichte"], mode="lines", name=name, line=dict(color=farbe, width=2), legendgroup=name,
                                 hovertemplate="%{x:.0f} min: %{y:.1f} Fz/km<extra></extra>"), row=1, col=1)
        fig.add_trace(go.Scatter(x=v["t"], y=v["rate"], mode="lines", name=name, line=dict(color=farbe, width=2), legendgroup=name, showlegend=False,
                                 hovertemplate="%{x:.0f} min: %{y:.0f} Fz/h<extra></extra>"), row=2, col=1)
        fig.add_trace(go.Scatter(x=v["t"], y=v["auf"], mode="lines", name=name, line=dict(color=farbe, width=2), legendgroup=name, showlegend=False,
                                 hovertemplate="%{x:.0f} min: %{y:.0f} Fz<extra></extra>"), row=3, col=1)
    fig.add_hline(y=S.RHO_C, line_dash="dash", line_color=C.COLOR_LINIE, row=1, col=1, annotation_text="kritische Dichte", annotation_position="top left")
    fig.add_hline(y=kappa * S.RHO_C, line_dash="dot", line_color=C.COLOR_FEST, row=1, col=1, annotation_text=f"Sollwert {kappa:.2f}".replace(".", ","), annotation_position="bottom left")
    fig.update_xaxes(title_text="Zeit (min)", row=3, col=1)
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.12), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_gewinne(zeilen):
    """Balken: Gewinn in Prozent je Einstellung; `zeilen` = [(Name, Prozent, z-Text, Farbe)]."""
    fig = go.Figure(go.Bar(x=[z[0] for z in zeilen], y=[z[1] for z in zeilen], marker_color=[z[3] for z in zeilen],
                           text=[z[2] for z in zeilen], textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.add_hline(y=0, line_color="rgba(128,128,128,0.8)")
    fig.update_yaxes(title_text="Gewinn (% der Verzögerung ohne Dosierung)")
    return _base(fig, 340)


def build_fenster(serien, delta, hand=None, live=None):
    """Gewinn in Prozent über den Sollwert kappa. `serien` = [(Name, [kappa], [Prozent], Farbe)]; senkrechte Linie bei kappa = 1 − Abfall;
    `hand` = (kappas, Prozent) der Handformel (Punktwarteschlange), `live` = (kappas, Prozent) der Live-Messung."""
    fig = go.Figure()
    for name, ks, ps, farbe in serien:
        fig.add_trace(go.Scatter(x=ks, y=ps, mode="lines+markers", name=name, line=dict(color=farbe, width=3), hovertemplate="κ = %{x}: %{y:.1f} %<extra></extra>"))
    if hand is not None:
        fig.add_trace(go.Scatter(x=hand[0], y=hand[1], mode="lines", name="Handformel (Rechtecknachfrage 7800 Fz/h)", line=dict(color=C.COLOR_ABGESTIMMT, width=2, dash="dot"),
                                 hovertemplate="κ = %{x}: %{y:.1f} %<extra></extra>"))
    if live is not None:
        fig.add_trace(go.Scatter(x=live[0], y=live[1], mode="markers", name="live (12 Profile)", marker=dict(color="#e69f00", size=9, symbol="diamond"),
                                 hovertemplate="κ = %{x}: %{y:.1f} %<extra></extra>"))
    fig.add_vline(x=1 - delta, line_dash="dash", line_color=C.COLOR_LINIE, annotation_text="κ = 1 − Abfall", annotation_position="top left")
    fig.add_hline(y=0, line_color="rgba(128,128,128,0.8)")
    fig.update_xaxes(title_text="Sollwert κ (Anteil der kritischen Dichte)")
    fig.update_yaxes(title_text="Gewinn (% der Verzögerung ohne Dosierung)")
    return _base(fig, 380)
