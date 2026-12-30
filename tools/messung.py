"""Erzeugt data/zufall.csv: zufällige Gewinnchancen für zwei Wachen, m Türen, Gegner mit m Türen.

u(a1, a2, b) = (1 − w)·A + w·Z mit A = (f1(a1, b) + f2(a2, b))/2 (jede Wache trägt für sich bei) und Z unabhängig je Zug-Tripel;
f und Z gleichverteilt in [0, 1] aus SplitMix64. Je Spiel sind A und Z für alle Anteile w dieselben (gepaarter Vergleich).
Zwei Türen: der beste Wert ohne Los wird exakt durch Aufzählen aller Kandidatenpunkte bestimmt. Drei und vier Türen: Schrankenverfahren mit
höchstens 3000 Knoten; `ohne_unten` ist ein nachgerechneter Plan, `ohne_oben` eine obere Schranke. Die Zeitgrenze von 60 s ist nur ein Notanker.

Aufruf:  python tools/messung.py [Türen ...]        (ohne Angabe: 2, 3 und 4; rund 10 Minuten)
Ausgabe: data/zufall.csv
"""

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parent))

import numpy as np  # noqa: E402

import exakt2  # noqa: E402
import schranke as S  # noqa: E402
from zwn_rng import SplitMix64  # noqa: E402

N = 200
ANTEILE = (0.0, 0.25, 0.5, 0.75, 1.0)


def instanz(m: int, i: int, w: float) -> np.ndarray:
    r = SplitMix64(S.seed_for("s1zufall", m, i))
    f1 = np.array([r.random() for _ in range(m * m)]).reshape(m, m)
    f2 = np.array([r.random() for _ in range(m * m)]).reshape(m, m)
    z = np.array([r.random() for _ in range(m ** 3)]).reshape(m, m, m)
    a = (f1[:, None, :] + f2[None, :, :]) / 2
    return (1 - w) * a + w * z


def zeile(m: int, i: int, w: float) -> tuple:
    """(mit_los, ohne_unten, ohne_oben, knoten) für ein Spiel."""
    u = instanz(m, i, w)
    vlos = S.cor_value(u)[0]
    if m == 2:
        v = exakt2.exakt(u)[0]
        return vlos, v, v, 0
    r = S.global_value(u, tol=9e-4, max_nodes=3000, max_seconds=60.0, vcor=vlos, starts=4)
    return vlos, r["low"], r["up"], r["nodes"]


def main(groessen):
    ziel = HIER.parent / "data" / "zufall.csv"
    start = time.perf_counter()
    with open(ziel, "w", encoding="utf-8", newline="\n") as f:
        f.write("tueren;w;instanz;mit_los;ohne_unten;ohne_oben;knoten\n")
        for m in groessen:
            for w in ANTEILE:
                t = time.perf_counter()
                for i in range(N):
                    vlos, unten, oben, knoten = zeile(m, i, w)
                    f.write(f"{m};{w};{i};{vlos:.6f};{unten:.6f};{oben:.6f};{knoten}\n")
                f.flush()
                print(f"{m} Türen, w = {w}: {N} Spiele in {time.perf_counter() - t:.0f} s", flush=True)
    print(f"fertig nach {time.perf_counter() - start:.0f} s: {ziel}")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or [2, 3, 4])
