"""Konstanten: Reglerwerte, Namen, Farben, Presets und die belegten Schranken aus der Messung (tools/messung.py)."""

REGELN = ("beide", "eine")
REGEL_NAMEN = {"beide": "beide müssen hin", "eine": "eine reicht"}
BRAUCHT = {"beide": 2, "eine": 1}          # so viele Wachen müssen an der Tür des Gegners stehen
TUEREN = (2, 3, 4, 5)
ZUFALL_TUEREN = (2, 3, 4)                  # Größen der vorgerechneten Zufallsspiele
ZUFALLSANTEILE = (0.0, 0.25, 0.5, 0.75, 1.0)
ZUFALLSSPIELE_JE_ZELLE = 200

DEFAULT_REGEL, DEFAULT_TUEREN = "beide", 2
DEFAULT_ZUFALL_TUEREN, DEFAULT_ANTEIL = 3, 0.5

# Obere Schranke für „eine reicht“, fünf Türen, ohne Los (tools/schranke.py; der Plan der App erreicht (√17 − 1)/8 = 0,390388)
SCHRANKE_EINE_5 = 0.390488

# Unterschiede unter diesen Größen gelten als keine Lücke
GLEICHAUF = 1e-9                            # exakte Pläne der App
LUECKE_AB = 1e-3                            # Zufallsspiele: ab diesem Abstand zählt eine Lücke

# Klassen der Zufallsspiele und ihre Darstellung
KLASSEN = ("ohne", "mit", "offen")
KLASSEN_NAMEN = {"ohne": "ohne Lücke", "mit": "mit belegter Lücke", "offen": "offen (nicht entschieden)"}
FARBEN_KLASSEN = {"ohne": "#8a8f98", "mit": "#b4541d", "offen": "#d6a028"}
FARBE_VOLL = "#2F6B65"                      # so viele Türen gedeckt wie möglich
FARBE_WENIGER = "#b4541d"                   # weniger Türen gedeckt

HISTOGRAMM_BREITE = 0.005
HISTOGRAMM_MAX = 0.15

PRESETS = {
    "Beide müssen hin": {"regel": "beide", "tueren": 2},
    "Eine reicht": {"regel": "eine", "tueren": 3},
    "Eine reicht, vier Türen": {"regel": "eine", "tueren": 4},
}
PRESET_HELP = {
    "Beide müssen hin": "Zwei Türen, beide Wachen müssen an die Tür des Gegners: mit gemeinsamem Los 50,0 %, jede würfelt für sich 25,0 %.",
    "Eine reicht": "Drei Türen, eine Wache genügt: mit gemeinsamem Los 66,7 %, jede für sich 61,8 % (der goldene Schnitt).",
    "Eine reicht, vier Türen": "Vier Türen, eine Wache genügt: auch ohne gemeinsames Los 50,0 %, es fehlt nichts.",
}
