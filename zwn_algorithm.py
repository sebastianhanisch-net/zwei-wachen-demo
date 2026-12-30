"""Kern der Demo (nur Standardbibliothek): die Pläne der beiden Wachen, die Gewinnwahrscheinlichkeit je Tür und die Zahl der gedeckten Türen.

Eine Aufstellung ist das Paar (Tür der Wache 1, Tür der Wache 2), Türen ab 0 gezählt. Ein Plan ist ein Wörterbuch {Aufstellung: Wahrscheinlichkeit}.
Die App rechnet keine Optimierung: Die Pläne unten sind fest hinterlegt (je ein optimaler bzw. bester gefundener; in manchen Fällen gibt es mehrere gleich gute); dass nichts Besseres geht, ist für die
Fälle mit gemeinsamem Los und „beide müssen hin“ elementar bewiesen, für „eine reicht“ mit drei Türen im Fachteil, für fünf Türen nur
numerisch belegt (tools/schranke.py)."""

import itertools
import math

import zwn_constants as C

GOLD = (math.sqrt(5) - 1) / 2               # drei Türen, „eine reicht“, ohne Los
FUENF = (math.sqrt(17) - 1) / 8             # fünf Türen, „eine reicht“, ohne Los


def plan_mit_los(regel: str, tueren: int) -> dict:
    """Mit gemeinsamem Los: gleichmäßig über die Aufstellungen, die so viele Türen wie möglich decken."""
    if regel == "beide":
        return {(i, i): 1 / tueren for i in range(tueren)}
    paare = [(i, j) for i in range(tueren) for j in range(tueren) if i != j]
    return {a: 1 / len(paare) for a in paare}


def einzelanteile(regel: str, tueren: int) -> list[list[float]]:
    """Ohne gemeinsames Los: je Wache die Anteile, mit denen sie an welche Tür geht."""
    if regel == "beide":
        gleich = [1 / tueren] * tueren
        return [list(gleich), list(gleich)]
    x, y = [0.0] * tueren, [0.0] * tueren
    if tueren == 2:
        x[0] = y[1] = 1.0
    elif tueren == 3:
        x[0], x[2] = GOLD, 1 - GOLD
        y[1], y[2] = GOLD, 1 - GOLD
    elif tueren == 4:
        x[0] = x[1] = y[2] = y[3] = 0.5
    else:
        x[0] = x[1] = y[3] = y[4] = FUENF
        x[2] = y[2] = 1 - 2 * FUENF
    return [x, y]


def plan_ohne_los(anteile: list[list[float]]) -> dict:
    """Unabhängige Würfel: die Wahrscheinlichkeit einer Aufstellung ist das Produkt der beiden Einzelanteile."""
    return {(i, j): a * b for (i, a), (j, b) in itertools.product(enumerate(anteile[0]), enumerate(anteile[1])) if a * b > 0}


def gewinnt(aufstellung: tuple, tuer: int, braucht: int) -> bool:
    """Stehen genug Wachen an der Tür, die der Gegner nimmt?"""
    return sum(1 for a in aufstellung if a == tuer) >= braucht


def je_tuer(plan: dict, tueren: int, braucht: int) -> list[float]:
    """Gewinnwahrscheinlichkeit des Teams, wenn der Gegner Tür b nimmt, für jedes b."""
    return [math.fsum(p for a, p in plan.items() if gewinnt(a, b, braucht)) for b in range(tueren)]


def wert(plan: dict, tueren: int, braucht: int) -> float:
    """Was das Team gegen den besten Gegner sicher hat: die schlechteste Tür."""
    return min(je_tuer(plan, tueren, braucht))


def gedeckt(aufstellung: tuple, tueren: int, braucht: int) -> int:
    """An wie vielen Türen stehen genug Wachen?"""
    return sum(1 for b in range(tueren) if gewinnt(aufstellung, b, braucht))


def meiste_tueren(tueren: int, braucht: int, wachen: int = 2) -> int:
    return min(tueren, wachen // braucht)


def deckung(plan: dict, tueren: int, braucht: int) -> dict[int, float]:
    """{Zahl der gedeckten Türen: Wahrscheinlichkeit} über die Aufstellungen des Plans (nur auftretende Zahlen)."""
    d: dict[int, float] = {}
    for a, p in plan.items():
        n = gedeckt(a, tueren, braucht)
        d[n] = d.get(n, 0.0) + p
    return d


def mittlere_deckung(plan: dict, tueren: int, braucht: int) -> float:
    return math.fsum(n * p for n, p in deckung(plan, tueren, braucht).items())


def gegner_zuerst(q: list[float], tueren: int, braucht: int) -> float:
    """Der Gegner sagt vorher, mit welchen Wahrscheinlichkeiten q er die Türen nimmt; das Team wählt danach die beste feste Aufstellung."""
    return max(math.fsum(q[b] for b in range(tueren) if gewinnt(a, b, braucht)) for a in itertools.product(range(tueren), repeat=2))


def braucht(regel: str) -> int:
    return C.BRAUCHT[regel]
