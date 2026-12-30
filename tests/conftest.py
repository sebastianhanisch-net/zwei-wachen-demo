"""Pfad zum App-Ordner und zu tools/ (Messkern für die Gegenproben)."""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))
