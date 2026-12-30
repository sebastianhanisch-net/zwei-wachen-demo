"""Zwei Wachen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zwei Wachen decken Türen, ein Gegner nimmt eine davon. Was bringt ein gemeinsames Los gegenüber eigenen Würfeln?
Die Pläne der Wachen sind fest hinterlegt und werden live ausgewertet (kein Löser); die Zufallsspiele im zweiten Reiter sind vorgerechnet
(data/zufall.csv, Neuberechnung: tools/messung.py).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: weniger Rundungsunterschiede
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import zwn_constants as C
import zwn_evaluation as ev
from zwn_layout import dunkles_design, kopf_css
from zwn_pdf_export import bericht
from zwn_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from zwn_visualization import figur_abdeckung, figur_histogramm

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Zwei Wachen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _zufall():
    return ev.lade_zufall()


def _tabelle(kopf, zeilen):
    """Markdown-Tabelle aus Kopfzeile und Zeilen."""
    return "| " + " | ".join(kopf) + " |\n|" + "---|" * len(kopf) + "\n" + "\n".join("| " + " | ".join(z) + " |" for z in zeilen)


def _plan_mit_los_tabelle(fall):
    """Mit Los: welche Aufstellung mit welcher Wahrscheinlichkeit gelost wird (Reihenfolge der Wachen egal)."""
    gruppen = {}
    for (a, b), p in fall.plan_los.items():
        schluessel = (min(a, b), max(a, b))
        gruppen[schluessel] = gruppen.get(schluessel, 0.0) + p
    zeilen = [[f"beide an Tür {a + 1}" if a == b else f"eine an Tür {a + 1}, eine an Tür {b + 1}", ev.prozent(p)] for (a, b), p in sorted(gruppen.items())]
    return _tabelle(["Aufstellung", "wird gelost mit"], zeilen)


def _plan_ohne_los_tabelle(fall):
    zeilen = [[f"Wache {i + 1}"] + [ev.prozent(x) if x > 1e-12 else "–" for x in anteile] for i, anteile in enumerate(fall.anteile)]
    return _tabelle(["geht an"] + [f"Tür {b + 1}" for b in range(fall.tueren)], zeilen)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in zwn_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚪 Zwei Wachen")
st.markdown(
    """
Zwei **Wachen** sollen **Türen** decken, ein **Gegner** nimmt eine davon. Alle ziehen gleichzeitig; der Gegner kennt den **Plan** der Wachen, aber nicht, was Los oder
Würfel diesmal sagen. Was bringt es, wenn beide dasselbe **gemeinsame Los** sehen, statt dass **jede für sich würfelt**?

Weiter unten: **Wer muss sich zuerst festlegen?**, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das gemeinsame Los", expanded=True):
    st.markdown(
        """
1. Die Wachen verabreden vorher einen **Plan**: welche Aufstellung mit welcher Wahrscheinlichkeit.
2. Kurz vor dem Einsatz wird ein **gemeinsames Los** gezogen, das beide Wachen sehen, der Gegner aber nicht. Beide stellen sich danach auf.
3. Ohne gemeinsames Los wirft jede Wache ihren **eigenen Würfel**. Sie bestimmt nur, wie oft sie selbst an welche Tür geht; welche Aufstellung entsteht, ergibt sich aus beiden Würfeln.
4. Die **Gewinnwahrscheinlichkeit** ist das, was das Team gegen den besten Gegner sicher hat. Das Team gewinnt, wenn genug Wachen an der Tür stehen, die der Gegner nimmt:
   bei „beide müssen hin“ zwei, bei „eine reicht“ eine.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    regel = st.radio("Gewinnregel", C.REGELN, format_func=C.REGEL_NAMEN.get, key="regel_wahl",
                     help="Beide müssen hin: nur wenn beide Wachen an der Tür des Gegners stehen, gewinnt das Team. Eine reicht: eine Wache dort genügt.")
    tueren = st.select_slider("Zahl der Türen", options=list(C.TUEREN), key="tueren_wahl", help="Alle Türen sind gleich viel wert; der Gegner nimmt eine.")

tueren = int(tueren)
fall = ev.analyse(regel, tueren)
verdikt = ev.verdict_unterschied(regel, tueren)

reiter_wachen, reiter_zufall = st.tabs(["Die Wachen", "Andere Gewinnchancen"])

# --- Reiter 1: die Wachen -------------------------------------------------------------------------------------------------------------------

with reiter_wachen:
    st.markdown("## 🎯 Ergebnis")
    st.markdown(f"Regel **{C.REGEL_NAMEN[regel]}**, **{tueren} Türen**. Die Zahlen sind der Anteil der Fälle, in denen das Team gewinnt, wenn der Gegner am besten wählt.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Mit gemeinsamem Los", ev.prozent(fall.mit))
    m2.metric("Jede würfelt für sich", ev.prozent(fall.ohne), delta=f"-{ev.punkte(fall.luecke)}" if fall.luecke > C.GLEICHAUF else None)
    m3.metric("Unterschied in Prozentpunkten", ev.komma(100 * fall.luecke, 1))

    st.markdown("**Wie viele Türen deckt die Aufstellung ab?**")
    st.plotly_chart(figur_abdeckung(fall), width="stretch", key="bild_abdeckung")
    mittel_los = sum(n * p for n, p in fall.deckung_los.items())
    mittel_ohne = sum(n * p for n, p in fall.deckung_ohne.items())
    st.caption(f"Gewinnwahrscheinlichkeit = mittlere Zahl gedeckter Türen geteilt durch die Zahl der Türen (hier ist jede Tür gleich oft gedeckt): mit Los "
               f"{ev.komma(mittel_los)} / {tueren} = {ev.prozent(mittel_los / tueren)}, jede für sich {ev.komma(mittel_ohne)} / {tueren} = {ev.prozent(mittel_ohne / tueren)}.")
    pdf_bereich = st.container()

    links, rechts = st.columns(2)
    with links:
        st.markdown("**Plan mit gemeinsamem Los**")
        st.markdown(_plan_mit_los_tabelle(fall))
    with rechts:
        st.markdown("**Eigene Würfel (ohne Los)**")
        st.markdown(_plan_ohne_los_tabelle(fall))
    hinweise = ["Gezeigt ist je ein optimaler bzw. bester gefundener Plan; in manchen Fällen gibt es mehrere gleich gute."]
    if regel == "eine" and tueren == 3:
        hinweise.append("Die 61,8 % sind der goldene Schnitt, (√5 − 1)/2; warum ohne Los nicht mehr geht, steht im Fachteil.")
    if regel == "eine" and tueren == 5:
        hinweise.append(f"Für fünf Türen ist das der beste gefundene Plan ohne Los; rechnerisch ist belegt, dass keiner mehr als {ev.prozent(C.SCHRANKE_EINE_5, 2)} erreicht.")
    st.caption(" ".join(hinweise))

    getattr(st, verdikt[0])(verdikt[1])

    st.markdown("---")
    st.markdown("### 🔬 Wer muss sich zuerst festlegen?")
    z1, z2, z3 = st.columns(3)
    z1.metric("Team zuerst, jede würfelt für sich", ev.prozent(fall.ohne))
    z2.metric("Team zuerst, mit gemeinsamem Los", ev.prozent(fall.mit))
    z3.metric("Gegner sagt zuerst, wie oft er welche Tür nimmt", ev.prozent(fall.gegner_zuerst),
              help="Das Team wählt danach die beste feste Aufstellung, ganz ohne Los und Würfel. Gezeigt ist die für den Gegner günstigste Angabe: jede Tür gleich oft.")
    st.markdown(
        "Müsste der Gegner zuerst sagen, **wie oft er welche Tür nimmt**, bräuchte das Team kein Los: Es stellt sich fest auf, und beide Wachen wissen vorher, wohin. "
        "Welche Tür es diesmal ist, sagt er auch dann nicht. Das Los ist also nur etwas wert, weil sich das Team **zuerst** festlegen muss."
    )

# --- Reiter 2: andere Gewinnchancen ---------------------------------------------------------------------------------------------------------

with reiter_zufall:
    st.markdown("## 🎲 Andere Gewinnchancen")
    st.markdown(
        "Bisher zählte nur, ob genug Wachen an der richtigen Tür stehen. Hier ist die **Gewinnchance** je Kombination (Tür der Wache 1, Tür der Wache 2, Tür des Gegners) "
        "eine zufällige Zahl. Der **Zufallsanteil** regelt, wie sehr: Bei 0 % trägt jede Wache für sich bei (die Chance ist das Mittel zweier Einzelbeiträge), "
        "bei 100 % ist jede Kombination völlig zufällig. Gerechnet sind je 200 Spiele; die Zahlen sind **vorgerechnet**, nicht live."
    )
    c1, c2 = st.columns(2)
    with c1:
        zufall_tueren = st.radio("Zahl der Türen", C.ZUFALL_TUEREN, key="zufall_tueren_wahl", horizontal=True)
    with c2:
        anteil = st.select_slider("Zufallsanteil", options=list(C.ZUFALLSANTEILE), key="anteil_wahl", format_func=lambda w: ev.prozent(w, 0))
    zelle = ev.zelle(_zufall(), int(zufall_tueren), float(anteil))
    n1, n2, n3, n4 = st.columns(4)
    n1.metric("Spiele mit Lücke", str(zelle.anzahl["mit"]), help="Auch eine rechnerische Obergrenze für die Pläne ohne Los liegt mehr als 0,1 Prozentpunkte unter dem Wert mit Los.")
    n2.metric("Spiele ohne Lücke", str(zelle.anzahl["ohne"]), help="Ein Plan ohne Los kommt bis auf 0,1 Prozentpunkte an den Wert mit Los heran.")
    n3.metric("Offen", str(zelle.anzahl["offen"]), help="Der beste gefundene Plan ohne Los liegt darunter, aber ein besserer ist nicht ausgeschlossen.")
    n4.metric("Median-Lücke in Punkten", ev.komma(100 * zelle.median_belegt, 1) if zelle.anzahl["mit"] else "–")
    st.plotly_chart(figur_histogramm(zelle), width="stretch", key="bild_histogramm")
    st.caption("Je Spiel: Gewinnwahrscheinlichkeit mit gemeinsamem Los minus der beste gefundene Plan mit eigenen Würfeln. Für zwei Türen ist alles exakt gerechnet; "
               "bei drei und vier Türen kann ein kleiner Teil offen bleiben.")
    art, text = ev.verdict_zufall(zelle)
    getattr(st, art)(text)

sync_query_params({"regel_wahl": regel, "tueren_wahl": tueren, "zufall_tueren_wahl": int(zufall_tueren), "anteil_wahl": float(anteil)})

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet |
|---|---|
| **Alle Türen sind gleich viel wert**, Sieg oder Niederlage | Mit verschieden wertvollen Türen sind die Zahlen andere; das ist hier nicht gerechnet. |
| **Der Gegner sieht weder das Los noch die Würfel** | Ob Mithören etwas verdirbt, zeigt diese Demo nicht. Was ein falsch ankommendes Los anrichtet, zeigt [Wenn das Los verrauscht ankommt](https://sebastianhanisch-gestoertes-signal-demo.streamlit.app). |
| **Das Los darf beliebig viele Ergebnisse haben** | Wie viele das Team braucht, zeigt [Wie viele Lose braucht das Team?](https://sebastianhanisch-wie-viele-lose-demo.streamlit.app) |
| **Beide Wachen sehen dasselbe Los** | Was bei drei Wachen passiert, wenn nicht alle alles sehen, zeigt [Wer sieht welchen Würfel?](https://sebastianhanisch-wer-sieht-den-wuerfel-demo.streamlit.app) |
| **Der beste Plan ohne Los ist hier von Hand hinterlegt** | Wie man ihn sonst findet, zeigt [Jede würfelt für sich](https://sebastianhanisch-ohne-gemeinsames-los-demo.streamlit.app). |
| **Die Zufallsspiele sind erfunden** | Die Anteile gelten für diese Erzeugung und diese Größen, nicht für Spiele allgemein. |

Verwandt: In [Die 100 Gefangenen und die Kästen](https://sebastianhanisch-gefangene-kaesten-demo.streamlit.app) hilft gemeinsamer Zufall schon gegen einen, der den Plan kennt. Im
[CHSH-Spiel](https://sebastianhanisch-chsh-spiel-demo.streamlit.app) gibt es keinen Gegner, und die Fragen stehen vorher mit festen Wahrscheinlichkeiten fest; dort bringt geteilter Zufall deshalb nichts.
Wie **ein** Spieler gegen einen Gegner mischt, zeigt [Nullsummenspiele](https://sebastianhanisch-nullsummenspiel-demo.streamlit.app).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist die Gewinnwahrscheinlichkeit $u(a_1, a_2, b)$ für jede Aufstellung und jede Tür des Gegners. Gesucht ist die größte Wahrscheinlichkeit, die das Team sicher hat.

| Symbol | Bedeutung |
|---|---|
| $m$ | Zahl der Türen |
| $a = (a_1, a_2)$ | Aufstellung: Tür der Wache 1 und der Wache 2 |
| $b$ | Tür des Gegners |
| $u(a, b)$ | Gewinnwahrscheinlichkeit des Teams (hier 0 oder 1) |
| $x_a$ | Wahrscheinlichkeit, mit der das Los die Aufstellung $a$ zieht |
| $x_1(a_1),\ x_2(a_2)$ | Anteile der einzelnen Wachen (eigene Würfel) |
| $q_b$ | Wahrscheinlichkeit, mit der der Gegner Tür $b$ nimmt |

**Mit gemeinsamem Los** (ein lineares Programm) und **mit eigenen Würfeln** (nicht konvex, weil die Anteile miteinander multipliziert werden):

$$V_L = \max_{x} \min_b \sum_{a} x_a\, u(a, b), \qquad V_O = \max_{x_1, x_2} \min_b \sum_{a_1, a_2} x_1(a_1)\, x_2(a_2)\, u(a_1, a_2, b) \le V_L$$

**Wer zuerst.** $V_L = \min_q \max_a u(a, q)$ mit $u(a, q) = \sum_b q_b\, u(a, b)$. Für jedes $x$ und $q$ ist $\min_b u(x, b) \le \sum_b q_b\, u(x, b) = \sum_a x_a\, u(a, q) \le \max_a u(a, q)$;
Gleichheit ist der Minimax-Satz für das Spiel „Team als eine Person gegen Gegner“. Rechts steht eine feste Aufstellung, die das Team ohne Los ausführt.

**Beide müssen hin.** $V_O = 1/m^2$, $V_L = 1/m$. Denn nach Cauchy-Schwarz ist $\sum_b \sqrt{x_1(b)\, x_2(b)} \le 1$, also ist das kleinste Produkt $x_1(b)\, x_2(b)$ höchstens $1/m^2$.

**Eine reicht, drei Türen.** Sei $u_b$ die Wahrscheinlichkeit, dass Wache 1 **nicht** an Tür $b$ steht, $v_b$ dasselbe für Wache 2, mit $\sum_b u_b = \sum_b v_b = 2$. Eine Tür bleibt leer mit $u_b v_b$.
Zu zeigen: $\max_b u_b v_b \ge \tau = t^2$ mit $t = (\sqrt5 - 1)/2$ (also $\tau = 1 - t$). Wären alle drei Produkte kleiner, hätte eine Wache an zwei Türen Werte unter $t$, etwa $u_1, u_2 < t$. Wegen $u_3 \le 1$ ist $u_1 + u_2 \ge 1$,
also $u_1, u_2 > \tau$, $v_1 < \tau/u_1$, $v_2 < \tau/u_2$, und damit $u_3 v_3 > g = (2 - u_1 - u_2)(2 - \tau/u_1 - \tau/u_2)$. $g$ ist in jeder Veränderlichen konkav und nimmt das Kleinste am Rand an;
dort ist $g \ge \tau$. Widerspruch.

**Literatur.** B. von Stengel, D. Koller: *Team-maxmin equilibria*, Games and Economic Behavior 21, 1997. Dort heißt der Wert ohne Los **Team-Maxmin**; dort steht auch, dass das Team bei
zuerst festgelegtem Gegner keine gemeinsame Zufallswahl braucht. N. Basilico, A. Celli, G. De Nittis, N. Gatti: *Team-maxmin equilibrium: efficiency bounds and algorithms*, AAAI 2017 (arXiv 1611.06134):
Bei zwei Teammitgliedern mit $m$ Zügen ist der Wert mit Los nie mehr als das $m$-Fache des Werts ohne Los, und dieser Faktor kommt vor. Die Zahl 0,618 steht bei A. X. Jiang u. a., IJCAI 2013, in einem
anderen Aufbau, in dem jede Wache nur zwei der drei Ziele decken darf.
        """
    )

with pdf_bereich:
    zeilen_pdf = [("Gewinnregel", C.REGEL_NAMEN[regel]), ("Zahl der Türen", tueren), ("Mit gemeinsamem Los", ev.prozent(fall.mit)),
                  ("Jede würfelt für sich", ev.prozent(fall.ohne)), ("Unterschied", ev.punkte(fall.luecke))]
    zeilen_pdf += [(f"Wache {i + 1} (eigener Würfel)", ", ".join(f"Tür {b + 1}: {ev.prozent(x)}" for b, x in enumerate(anteile) if x > 1e-12))
                   for i, anteile in enumerate(fall.anteile)]
    stand = (regel, tueren)
    if st.button("📄 PDF erstellen", key="pdf_knopf"):
        st.session_state["pdf"] = (bericht("Zwei Wachen", zeilen_pdf, [verdikt[1]]), stand)
    if st.session_state.get("pdf", (None, None))[1] == stand:
        st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="zwei-wachen.pdf", mime="application/pdf", key="pdf_laden")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
