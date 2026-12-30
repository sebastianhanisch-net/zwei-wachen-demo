# Zwei Wachen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-zwei-wachen-demo.streamlit.app/)**

Zwei Wachen decken Türen, ein Gegner nimmt eine davon. Was bringt es, wenn beide dasselbe **gemeinsame Los** sehen, statt dass **jede für sich würfelt**? Alle ziehen gleichzeitig,
der Gegner kennt den Plan (die Wahrscheinlichkeiten), aber weder das Los noch die Würfel. Teil der Konzepte-Demos für die Website „Sebastian Hanisch – Operations Research und
Machine Learning“, Reihe „Team gegen Gegner“.

## Warum dieses Problem

Wer sich gegen einen Gegner absichert, muss unberechenbar sein. Ein Team hat dafür zwei Wege: ein Los, das alle gemeinsam sehen, oder je ein eigener Würfel. Ein Los für das ganze Team
kann jede beliebige Mischung von Aufstellungen ziehen; mit eigenen Würfeln bestimmt jede Wache nur, wie oft sie selbst an welche Tür geht.

**Kernbotschaft:** Mit einem gemeinsamen Los werden nur die Aufstellungen gelost, die so viele Türen wie möglich decken. Mit eigenen Würfeln kommen in 6 der 8 Fälle der Demo auch andere
vor; dann gewinnt das Team seltener (zwei Türen, beide müssen hin: 25,0 % statt 50,0 %; drei Türen, eine reicht: 61,8 % statt 66,7 %). Bei „eine reicht“ mit 2 und mit 4 Türen fehlt nichts.

**Voraussetzungen:** alle Türen sind gleich wertvoll; gewonnen ist, wenn genug Wachen an der Tür stehen, die der Gegner nimmt; alle ziehen gleichzeitig; der Gegner nimmt eine Tür; er kennt
den Plan, nicht den Ausgang des gemeinsamen Loses oder der eigenen Würfel. „Wert“ ist die Gewinnwahrscheinlichkeit, die das Team gegen den besten Gegner sicher hat.

## Modell

- **Aufstellung:** Tür der Wache 1 und Tür der Wache 2. Mit zwei bis fünf Türen.
- **Gewinnregel:** „beide müssen hin“ (beide Wachen an der Tür des Gegners) oder „eine reicht“.
- **Mit gemeinsamem Los:** beliebige Wahrscheinlichkeiten über die Aufstellungen (ein lineares Programm).
- **Jede würfelt für sich:** jede Wache hat eigene Anteile je Tür; die Aufstellung ist das Produkt (nicht konvex).

## Methodik

Die App rechnet keine Optimierung: Die Pläne sind fest hinterlegt (je ein optimaler bzw. bester gefundener Plan; in manchen Fällen gibt es mehrere gleich gute) und werden live ausgewertet. Dass nichts Besseres geht, ist
so belegt:

- mit Los: die Pläne der App erreichen den Wert eines LP über alle Aufstellungen (`tests/test_oracle_zwei_wachen.py`);
- ohne Los, „beide müssen hin“: 1/m² bei m Türen, bewiesen (Cauchy-Schwarz, Fachteil der App);
- ohne Los, „eine reicht“, 2 und 4 Türen: der Wert mit Los wird erreicht, mehr geht also nicht;
- ohne Los, „eine reicht“, 3 Türen: (√5 − 1)/2 ≈ 61,8 %, eigener Beweis im Fachteil der App;
- ohne Los, „eine reicht“, 5 Türen: (√17 − 1)/8 ≈ 39,0 % ist der **beste gefundene** Plan; rechnerisch ist belegt, dass keiner mehr als 39,05 % erreicht
  (`tools/schranke.py`, Verzweigen und Schranken).

Die Zufallsspiele des zweiten Reiters sind vorgerechnet (`data/zufall.csv`, erzeugt mit `python tools/messung.py`).

## Befunde

**Die Wachen** (Anteil der Fälle, in denen das Team gewinnt):

| Türen | beide müssen hin: mit Los | jede für sich | eine reicht: mit Los | jede für sich |
|---|---|---|---|---|
| 2 | 50,0 % | 25,0 % | 100,0 % | 100,0 % |
| 3 | 33,3 % | 11,1 % | 66,7 % | 61,8 % |
| 4 | 25,0 % | 6,2 % | 50,0 % | 50,0 % |
| 5 | 20,0 % | 4,0 % | 40,0 % | 39,0 % |

**Warum?** Mit eigenen Würfeln stehen die Wachen bei „beide müssen hin“ und zwei Türen in 50 % der Fälle an verschiedenen Türen, und das fängt nie. Bei den gezeigten Plänen ist jede Tür gleich
oft gedeckt, darum gilt: Gewinnwahrscheinlichkeit = mittlere Zahl gedeckter Türen geteilt durch die Zahl der Türen. Wie oft eine Aufstellung herauskommt, die weniger Türen deckt als möglich
(ohne Los):

| Türen | beide müssen hin | eine reicht |
|---|---|---|
| 2 | 50,0 % | 0,0 % |
| 3 | 66,7 % | 14,6 % |
| 4 | 75,0 % | 0,0 % |
| 5 | 80,0 % | 4,8 % |

**Wer muss sich zuerst festlegen?** Der Wert mit Los ist der Wert, den das Team hätte, wenn der Gegner zuerst offenlegen müsste, mit welchen Wahrscheinlichkeiten er die Türen nimmt (die
Tür selbst bleibt verdeckt, bis alle gezogen haben). Dann genügt eine feste Aufstellung ganz ohne Los. Würde er dagegen die Tür selbst verraten, gingen beide Wachen einfach hin und gewännen immer.

**Andere Gewinnchancen** (zwei Wachen, Gegner mit so vielen Zügen wie es Türen gibt; Gewinnchance je Kombination = (1 − w) · Mittel zweier Einzelbeiträge + w · Zufall, je 200 Spiele, 3000 Spiele
zusammen). Zahl der Spiele mit belegter Lücke (in Klammern: Median der belegten Lücken / größter Abstand, in Prozentpunkten), „offen“ weder belegt noch ausgeschlossen. Als Lücke zählt ein Abstand von mehr als 0,1 Prozentpunkten zum Wert mit Los:

| Zufallsanteil w | 2 Türen | 3 Türen | 4 Türen |
|---|---|---|---|
| 0 % | 0 | 0 | 0 |
| 25 % | 20 (1,4 / 3,0) | 75 (0,9 / 3,7), 6 offen | 134 (1,1 / 6,2), 15 offen |
| 50 % | 26 (1,4 / 7,2) | 113 (1,3 / 9,0), 7 offen | 160 (1,8 / 7,9), 7 offen |
| 75 % | 32 (2,1 / 8,9) | 129 (1,7 / 6,5), 6 offen | 168 (2,4 / 9,2), 5 offen |
| 100 % | 35 (2,9 / 13,6) | 132 (2,1 / 14,6), 3 offen | 176 (2,7 / 10,2), 5 offen |

- Bei w = 0 gibt es in keinem der 600 Spiele eine Lücke (und das ist beweisbar: dann zählt nur, wie oft jede Wache an welche Tür geht).
- Bei zwei Türen haben 20 bis 35 von 200 Spielen mit w > 0 eine Lücke, bei vier Türen 134 bis 176. Die Anzahl der belegten Lücken wächst in jeder Türenzahl mit dem Zufallsanteil.
- Die Mediane der belegten Lücken liegen zwischen 0,9 und 2,9 Prozentpunkten.
- Bei völlig zufälligen Chancen und drei Türen ist in 132 von 200 Spielen eine Lücke belegt.

## Ehrliche Grenzen

- Gleich wertvolle Türen, Sieg oder Niederlage, gleichzeitige Wahl, ein Gegner, der eine Tür nimmt. Mit verschieden wertvollen Türen sind die Zahlen andere.
- Der Gegner sieht weder das gemeinsame Los noch die eigenen Würfel. Was Fehler oder Mithören anrichten, ist nicht Teil dieser Demo.
- Zwei Wachen. Was bei „k von n“ Wachen passiert, zeigt die Demo nicht.
- Die Zufallsspiele sind erfunden; die Anteile gelten für diese Erzeugung und diese Größen, nicht für Spiele allgemein.
- Die Grundfrage ist bekannt; die Demo zeigt sie an kleinsten Eingaben.

## Literatur

- B. von Stengel, D. Koller: *Team-maxmin equilibria*, Games and Economic Behavior 21, 1997 (Volltext gelesen). Dort heißt der Wert ohne Los Team-Maxmin; dort steht auch, dass das Team bei
  zuerst festgelegtem Gegner keine gemeinsame Zufallswahl braucht. Die ausgeschriebene Fassung des Arguments in der App ist ein Standardargument.
- N. Basilico, A. Celli, G. De Nittis, N. Gatti: *Team-maxmin equilibrium: efficiency bounds and algorithms*, AAAI 2017, arXiv 1611.06134 (in Teilen gelesen: die Schranken für den Faktor zwischen mit und ohne
  gemeinsames Los). Bei zwei Teammitgliedern mit m Zügen ist der Wert mit Los nie mehr als das m-Fache des Werts ohne Los, und dieser Faktor kommt vor.
- A. X. Jiang, A. D. Procaccia, Y. Qian, N. Shah, M. Tambe: *Defender (Mis)coordination in Security Games*, IJCAI 2013 (Volltext gelesen). Dort steht die Zahl 0,618 gegen 2/3 in einem anderen Aufbau,
  in dem jede Wache nur zwei der drei Ziele decken darf.

## Tests

`tests/test_claims.py` und `tests/test_presets.py` rechnen die Zahlen dieser README, der Hilfetexte und der App nach. Dazu: Handrechnung (`test_algorithm.py`), ein zweiter Rechenweg mit linearen Programmen und einem Vollraster
(`test_oracle_zwei_wachen.py`), die Gegenprobe der vorgerechneten Tabelle (`test_oracle_zufallstabelle.py`), Verdikte, Randfälle, Presets, AppTest, Layout, Footer, Laufzeit-Importe und `modul_frisch`. Zusammen 166 Tests.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `zwn_algorithm.py` | feste Pläne, Gewinnwahrscheinlichkeit je Tür, gedeckte Türen |
| `zwn_evaluation.py` | Kennzahlen, Tabelle der Zufallsspiele, Verdikte |
| `zwn_constants.py`, `zwn_presets.py`, `zwn_layout.py` | Reglerwerte und Presets, Permalink, fester Kopf |
| `zwn_visualization.py`, `zwn_pdf_export.py` | Abbildungen, PDF |
| `zwn_rng.py` | eigener Zufallsgenerator (SplitMix64) |
| `data/zufall.csv` | vorgerechnete Zufallsspiele (3000 Zeilen) |
| `tools/messung.py`, `tools/schranke.py`, `tools/exakt2.py` | Erzeugung der Tabelle, Schrankenverfahren, exakter Wert bei zwei Türen |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit- und Testbibliotheken |
| `.streamlit/config.toml`, `.github/workflows/tests.yml`, `.gitignore` | Einstellungen und CI |

## Bewusst nicht umgesetzt

- Verschieden wertvolle Türen, mehr als zwei Wachen, „k von n“.
- Wie man den besten Plan ohne Los findet, wie viele Ergebnisse das Los braucht und was passiert, wenn nur manche Wachen ein Los sehen: eigene Demos derselben Reihe.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
