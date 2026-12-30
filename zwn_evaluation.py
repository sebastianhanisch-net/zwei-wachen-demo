"""Kennzahlen der Wachen, die vorgerechnete Tabelle der Zufallsspiele und die Verdikte als reine Funktionen (Art, Text)."""

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import zwn_algorithm as A
import zwn_constants as C

DATEI = Path(__file__).resolve().parent / "data" / "zufall.csv"


def komma(x: float, stellen: int = 3) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(x: float, stellen: int = 1) -> str:
    """0.618 -> „61,8 %“."""
    return f"{komma(100 * x, stellen)} %"


def punkte(x: float, stellen: int = 1) -> str:
    """Abstand zweier Wahrscheinlichkeiten in Prozentpunkten: 0.05 -> „5,0 Prozentpunkte“."""
    return f"{komma(100 * x, stellen)} Prozentpunkte"


@dataclass(frozen=True)
class Fall:
    regel: str
    tueren: int
    plan_los: dict
    anteile: list
    plan_ohne: dict
    mit: float
    ohne: float
    deckung_los: dict
    deckung_ohne: dict
    gegner_zuerst: float

    @property
    def luecke(self) -> float:
        return self.mit - self.ohne

    @property
    def meiste(self) -> int:
        return A.meiste_tueren(self.tueren, C.BRAUCHT[self.regel])


def analyse(regel: str, tueren: int) -> Fall:
    k = C.BRAUCHT[regel]
    los = A.plan_mit_los(regel, tueren)
    anteile = A.einzelanteile(regel, tueren)
    ohne = A.plan_ohne_los(anteile)
    gleich = [1 / tueren] * tueren
    return Fall(regel, tueren, los, anteile, ohne, A.wert(los, tueren, k), A.wert(ohne, tueren, k), A.deckung(los, tueren, k), A.deckung(ohne, tueren, k),
                A.gegner_zuerst(gleich, tueren, k))


def anteil_weniger(deckung: dict, meiste: int) -> float:
    """Wahrscheinlichkeit, dass weniger Türen gedeckt sind als möglich."""
    return sum(p for n, p in deckung.items() if n < meiste)


def verdict_unterschied(regel: str, tueren: int) -> tuple[str, str]:
    f = analyse(regel, tueren)
    if f.luecke > C.GLEICHAUF:
        weniger = anteil_weniger(f.deckung_ohne, f.meiste)
        return "warning", (f"**Jede für sich verliert:** Mit gemeinsamem Los gewinnt das Team in {prozent(f.mit)} der Fälle, mit eigenen Würfeln nur in "
                           f"{prozent(f.ohne)}. Mit eigenen Würfeln kommen in {prozent(weniger)} der Fälle Aufstellungen heraus, die weniger Türen decken als möglich.")
    return "info", (f"**Kein Unterschied:** Auch mit eigenen Würfeln stehen die beiden immer an verschiedenen Türen; beide Wege gewinnen in {prozent(f.mit)} "
                    "der Fälle. Die Türen lassen sich vorher aufteilen.")


# --- Zufallsspiele (vorgerechnet) -----------------------------------------------------------------------------------------------------------


def lade_zufall(datei: Path = DATEI) -> list[dict]:
    with open(datei, encoding="utf-8", newline="") as f:
        return [{"tueren": int(r["tueren"]), "w": float(r["w"]), "instanz": int(r["instanz"]), "mit_los": float(r["mit_los"]),
                 "ohne_unten": float(r["ohne_unten"]), "ohne_oben": float(r["ohne_oben"]), "knoten": int(r["knoten"])}
                for r in csv.DictReader(f, delimiter=";")]


def klasse(zeile: dict) -> str:
    """„mit“: auch die obere Schranke des besten Plans ohne Los liegt mehr als 0,001 unter dem Wert mit Los.
    „ohne“: der beste gefundene Plan ohne Los kommt bis auf 0,001 heran. Sonst „offen“."""
    if zeile["mit_los"] - zeile["ohne_oben"] > C.LUECKE_AB:
        return "mit"
    if zeile["mit_los"] - zeile["ohne_unten"] <= C.LUECKE_AB:
        return "ohne"
    return "offen"


def abstand(zeile: dict) -> float:
    """Wert mit Los minus bester gefundener Wert ohne Los (nie negativ; Rundungsreste der Tabelle werden auf 0 gezogen)."""
    return max(zeile["mit_los"] - zeile["ohne_unten"], 0.0)


@dataclass(frozen=True)
class Zelle:
    tueren: int
    w: float
    anzahl: dict            # {"ohne": .., "mit": .., "offen": ..}
    median_belegt: float    # Median der Abstände bei belegter Lücke (0, wenn keine)
    groesste: float         # größter Abstand über alle Spiele
    abstaende: dict         # {Klasse: [Abstände]}

    @property
    def spiele(self) -> int:
        return sum(self.anzahl.values())


def zelle(zeilen: list[dict], tueren: int, w: float) -> Zelle:
    gruppen = {k: [] for k in C.KLASSEN}
    for z in zeilen:
        if z["tueren"] == tueren and abs(z["w"] - w) < 1e-9:
            gruppen[klasse(z)].append(abstand(z))
    alle = [a for g in gruppen.values() for a in g]
    return Zelle(tueren, w, {k: len(v) for k, v in gruppen.items()}, median(gruppen["mit"]) if gruppen["mit"] else 0.0, max(alle, default=0.0), gruppen)


def histogramm(werte: list[float]) -> list[int]:
    """Anzahl je Säule der Breite HISTOGRAMM_BREITE von 0 bis HISTOGRAMM_MAX; der oberste Rand zählt zur letzten Säule."""
    n = round(C.HISTOGRAMM_MAX / C.HISTOGRAMM_BREITE)
    anzahl = [0] * n
    for x in werte:
        anzahl[min(int(x / C.HISTOGRAMM_BREITE + 1e-9), n - 1)] += 1
    return anzahl


def verdict_zufall(z: Zelle) -> tuple[str, str]:
    mit, ohne, offen = z.anzahl["mit"], z.anzahl["ohne"], z.anzahl["offen"]
    if z.w == 0:
        return "info", (f"**Keine Lücke:** {ohne} von {z.spiele} Spielen kommen ohne gemeinsames Los genauso weit. Ist jede Gewinnchance die Summe zweier "
                        "Einzelbeiträge, zählt nur, wie oft jede Wache an welche Tür geht; dann ist das Los nie nötig (beweisbar).")
    text = (f"**Manchmal fehlt etwas:** In {mit} von {z.spiele} Spielen ist eine Lücke belegt, in {ohne} keine, {offen} "
            f"{'ist' if offen == 1 else 'sind'} offen.")
    if mit:
        text += f" Bei den belegten Lücken liegt die Hälfte unter {punkte(z.median_belegt)}."
    return "warning", text
