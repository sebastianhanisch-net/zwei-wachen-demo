"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), Beschriftungen mit Dezimalkomma, Legende außerhalb der Daten."""

import plotly.graph_objects as go

import zwn_constants as C
from zwn_evaluation import Fall, Zelle, histogramm, prozent

LINKE_NAMEN = ("jede würfelt für sich", "mit gemeinsamem Los")     # Plotly setzt die erste Zeile nach unten


def _name_der_deckung(regel: str, n: int, meiste: int) -> str:
    if regel == "beide":
        return "beide an derselben Tür (1 Tür gedeckt)" if n == 1 else "an verschiedenen Türen (fängt nie)"
    return "an verschiedenen Türen (2 Türen gedeckt)" if n == meiste else "beide an derselben Tür (1 Tür gedeckt)"


def figur_abdeckung(fall: Fall) -> go.Figure:
    """Zwei liegende Stapelbalken: wie viele Türen deckt die gezogene Aufstellung ab?"""
    stufen = sorted(set(fall.deckung_los) | set(fall.deckung_ohne) | {fall.meiste - 1}, reverse=True)
    fig = go.Figure()
    for n in stufen:
        werte = [fall.deckung_ohne.get(n, 0.0), fall.deckung_los.get(n, 0.0)]
        fig.add_trace(go.Bar(y=list(LINKE_NAMEN), x=werte, name=_name_der_deckung(fall.regel, n, fall.meiste), orientation="h",
                             marker_color=C.FARBE_VOLL if n == fall.meiste else C.FARBE_WENIGER,
                             text=[prozent(v) if v > 0.04 else "" for v in werte], textposition="inside", insidetextanchor="middle",
                             textfont=dict(color="#ffffff", size=13),
                             hovertemplate="%{y}: %{customdata}<extra></extra>", customdata=[prozent(v) for v in werte]))
    fig.update_layout(barmode="stack", height=250, margin=dict(l=10, r=10, t=55, b=40), plot_bgcolor="rgba(0,0,0,0)", separators=",.",
                      legend=dict(orientation="h", yanchor="bottom", y=1.04, x=0),
                      xaxis=dict(title="Anteil der Fälle", range=[0, 1], tickvals=[0, 0.25, 0.5, 0.75, 1], ticktext=["0 %", "25 %", "50 %", "75 %", "100 %"],
                                 fixedrange=True),
                      yaxis=dict(fixedrange=True))
    return fig


def figur_histogramm(z: Zelle) -> go.Figure:
    """Abstand „Wert mit Los − bester gefundener Wert ohne Los“ in Prozentpunkten über alle Spiele, nach Klasse gestapelt."""
    fig = go.Figure()
    breite = 100 * C.HISTOGRAMM_BREITE
    mitten = [breite * (i + 0.5) for i in range(round(C.HISTOGRAMM_MAX / C.HISTOGRAMM_BREITE))]
    for klasse in C.KLASSEN:
        anzahl = histogramm(z.abstaende[klasse])
        fig.add_trace(go.Bar(x=mitten, y=anzahl, width=[breite * 0.92] * len(mitten), name=C.KLASSEN_NAMEN[klasse], marker_color=C.FARBEN_KLASSEN[klasse],
                             customdata=[f"{i * breite:.1f}".replace(".", ",") + " bis " + f"{(i + 1) * breite:.1f}".replace(".", ",") for i in range(len(mitten))],
                             hovertemplate="%{customdata} Prozentpunkte: %{y} Spiele<extra>" + C.KLASSEN_NAMEN[klasse] + "</extra>"))
    fig.update_layout(barmode="stack", height=330, margin=dict(l=10, r=10, t=40, b=45), plot_bgcolor="rgba(0,0,0,0)", separators=",.",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      xaxis=dict(title="Abstand mit Los − ohne Los (Prozentpunkte)", range=[0, 100 * C.HISTOGRAMM_MAX], dtick=2.5, fixedrange=True),
                      yaxis=dict(title="Spiele", fixedrange=True))
    return fig
