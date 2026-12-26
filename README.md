# Kirkmans Rundenplan: jedes Paar genau einmal – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kirkman-schulmaedchen-demo.streamlit.app/)**

Teil der Reihe „Blockpläne und Designtheorie“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine
Learning“. Die [Demo zu Steinerschen Tripelsystemen](https://github.com/sebastian-hanisch/steiner-tripel-demo) verlangt nur, dass jedes Paar genau
einmal in einer Dreiergruppe vorkommt. Hier kommt eine Bedingung dazu: Die Gruppen müssen in **Runden** zerfallen, in denen jede Person genau einmal
vorkommt.

## Worum es geht

**Kirkmans Schulmädchenproblem** von 1850 ([Biografie im MacTutor-Archiv](https://mathshistory.st-andrews.ac.uk/Biographies/Kirkman/)): 15 Personen gehen sieben Tage lang in Dreiergruppen spazieren, und je zwei sollen genau einmal in
derselben Gruppe sein. Ein solcher Plan für v Personen heißt **Kirkman-Tripelsystem**. Es gibt ihn genau dann, wenn v ≡ 3 (mod 6) ist; bewiesen
1971 von Ray-Chaudhuri und Wilson (so wiedergegeben bei [Rees und Stinson](https://cs.uwaterloo.ca/~dstinson/papers/J82.pdf)). Die Existenz ist also
für jede solche Größe geklärt. Die Frage der Demo: **Wie viel muss man vorgeben, um den Plan zu finden?**

Die Leiter der Reihe: Stufe 0 keine Vorgabe · 1 Symmetriebrechung (ohne Lösungsverlust) · 2 vorgegebene Automorphismengruppe
(kann Lösungen verlieren) · 3 zusätzlich Multiplikator · 4 Formel oder Konstruktion
(nur eine Familie). Die Leiter ordnet nach Vorgabe, nicht nach Erfolg. Hier kommen die Stufen 0, 1, 2 und 4 vor; Stufe 3 ist nicht gemessen.

## Experimente in der App

1. **Jedes Paar genau einmal:** fertige Pläne für 9 (3×3-Gitter), 15 und 21 Personen, Runde für Runde, mit der Tafel „wer wen schon getroffen hat“.
2. **Genau oder höchstens einmal:** sechs und zwölf Personen vollständig durchsucht; drei Antworten: gibt es, gibt es nicht, offen.
3. **Ohne Vorgabe:** exakte Überdeckung (Stufe 0 oder 1), Lokalsuche oder „erst ein System, dann die Runden“, mit kleinem Live-Budget.
4. **Mit Drehsymmetrie:** zwei Bauarten, mit oder ohne Neustarts, dazu die Formel für 9, 27 und 81.
5. **Die falsche Bauart:** für 15 Personen enthält eine Bauart keinen Plan, die andere schon.
6. **Mischproben nach einem Rundenplan:** Pools aus Runden, ja/nein und fehlerfrei ausgewertet.

Presets in der Seitenleiste, PDF mit dem Plan aus Experiment 1, Permalink in der Adresszeile.

## Modell

* v Personen, Runden zu v/3 Dreiergruppen. **Genau einmal:** jedes Paar in genau einer Gruppe, (v − 1)/2 Runden, nur für v ≡ 3 (mod 6).
  **Höchstens einmal:** kein Paar zweimal, höchstens ⌊(v − 1)/2⌋ Runden.
* **Bauart „drei Kreise“** (v = 3m, m ungerade): Punkte auf drei Kreisen zu je m; eine Basisrunde, m-mal weitergedreht, dazu (m − 1)/2 feste
  Runden aus den Drehungen je eines Blocks.
* **Bauart „zwei Kreise und Mitte“** (v = 2m + 1, m ungerade; weil 3 die Zahl v teilen muss, ist v ≡ 3 mod 12): eine Basisrunde, m-mal gedreht. Für gerades m trifft der Block
  mit der reinen Differenz m/2 beim Drehen jedes Paar dieses Abstands zweimal (Zählargument).
* **Zähleinheiten, nicht verrechenbar:** Knoten der exakten Überdeckung (gesetzte Gruppen, bei der Drehsymmetrie gesetzte Basisblöcke), Schritte der
  Lokalsuche (Tausche), gesetzte Runden der vollständigen Suche.
* Formeln im Abschnitt „📐 Mathematische Formulierung“ der App.

## Methodik

| Verfahren | Beschreibung | Vorgabe |
|---|---|---|
| Exakte Überdeckung (`kmn_exact`, `kmn_direct`) | Algorithmus X, Item mit den wenigsten Optionen, Budget in Knoten; Items (Runde, Person) und Paare | keine (0), Stufe 1: Gruppen von Person 0 fest |
| Lokalsuche (`kmn_local`) | Tausch zweier Personen in einer Runde, nur an Konflikten, Tabu, Neustart nach 20 000 Schritten ohne Verbesserung (eigene Fassung) | keine (0) |
| Erst System, dann Runden (`kmn_sts`) | Stinsons Hill-Climbing, alle Parallelklassen, Zerlegung als exakte Überdeckung | keine (0) |
| Vollständige Suche (`kmn_atmost`) | alle Runden ausschreiben, verträgliche Runden suchen, erste Runde fest (bis 12 Personen) | ohne Verlust (1) |
| Drehsymmetrie (`kmn_structure`, `kmn_restart`) | nur Basisblöcke als exakte Überdeckung; Neustarts mit gemischter Reihenfolge | Gruppe (2) |
| Formel (`kmn_affine`) | v = 3^d: Geraden des affinen Raums AG(d, 3), je Richtung eine Runde | Familie (4) |
| CP-SAT (nur `tools/kmn_make_cpsat.py`) | zwei Modelle ohne Gruppe, vorgerechnet; die App braucht OR-Tools nicht | keine bzw. Symmetriebrechung |

## Befunde (gemessen, mit Voraussetzungen)

Eigene Verfahren: vorgerechnet in `kmn_tabellen.json` (`tools/kmn_make_tables.py`), mit festen Seeds wiederholbar. CP-SAT:
`kmn_cpsat.json` (`tools/kmn_make_cpsat.py`, OR-Tools 9.15.6755, 8 Worker). Sekunden hängen am Rechner.

**Ohne Gruppe**

| Personen | exakte Überdeckung, Stufe 0 und 1 | Lokalsuche | erst System, dann Runden | CP-SAT ohne Gruppe |
|---|---|---|---|---|
| 9 | 12 Knoten (feste und 10 gemischte Reihenfolgen, beide Stufen) | 5 von 5 (3 bis 6 Schritte) | 2 000 von 2 000 Systemen | nicht gerechnet |
| 15 | Stufe 0: fest 153, gemischt 10 von 10, Median 860,5 (höchstens 10 814) · Stufe 1: fest 245, Median 427 (höchstens 3 201) | 5 von 5 (Median 216, höchstens 20 555 Schritte) | 7 von 2 000 | 9 von 9 Läufen |
| 21 | 0 von 4: je Stufe ein Lauf mit 2 000 000 Knoten und 100 Neustarts zu 20 000 | 0 von 2 (je 200 000 Schritte; kleinste im Lauf erreichte Zahl überzähliger Begegnungen: 4) | 0 von 300 | 0 von 10 |
| 27 | 0 von 22: je Stufe feste und 10 gemischte Reihenfolgen, je 60 000 Knoten | 0 von 2 (je 100 000 Schritte; kleinste erreichte Zahl: 7) | 0 von 300 | 0 von 9 |

* CP-SAT in drei Varianten, je 3 Läufe zu 60 s: Modell „Gruppe × Runde × Person“ mit Symmetriebrechung und Modell „Runde × Dreiergruppe“ (die
  Darstellung der eigenen exakten Überdeckung) mit und ohne Symmetriebrechung; bei 21 zusätzlich ein Lauf mit 300 s. Bei 15 fand jede Variante in
  jedem Lauf einen Plan.
* Die Symmetriebrechung (Stufe 1) hilft bei 15 im Median der gemischten Läufe, nicht in jedem Fall. In der Tabelle (10 Läufe je Stufe) sinkt der
  Median von 860,5 auf 427 Knoten, die feste Reihenfolge braucht aber mehr (245 statt 153). Über 200 feste Zufalls-Seeds je Stufe:

| 15 Personen, 200 Läufe je Stufe, höchstens 300 000 Knoten je Lauf | Läufe mit Plan | Knoten im Median |
|---|---|---|
| Stufe 0 (ohne Vorgabe) | 190 von 200 | 1 926,5 |
| Stufe 1 (Gruppen von Person 0 fest) | 200 von 200 | 470,5 |

  Läufe ohne Plan zählen im Median mit den Knoten bis zum Budget. Seed gegen Seed ist Stufe 1 in 139 Fällen besser und in 61 schlechter (gleicher
  Seed heißt nicht gleiche Reihenfolge, weil die Stufen verschiedene Optionslisten mischen). Das ist nur bei 15 Personen gemessen.
* **„Nicht gefunden“ heißt nur das:** Den Plan für 21 und 27 gibt es (Satz oben). SAT-Löser und die Social-Golfer-Verfahren der Literatur sind
  nicht gemessen; ein stärkeres Verfahren kann ihn finden.

**Erst System, dann Runden** (gewürfelte Systeme mit Stinsons Verfahren; nicht gleichverteilt, also Anteile dieses Erzeugers)

| Personen | Systeme | Parallelklassen: kleinste / Median / größte | in Runden zerlegbar |
|---|---|---|---|
| 9 | 2 000 | 4 / 4 / 4 | 2 000 |
| 15 | 2 000 | 0 / 2 / 17 | 7 |
| 21 | 300 | 14 / 28 / 52 | 0 |
| 27 | 300 | 482 / 542 / 612 | 0 |

In der [Demo zu orthogonalen lateinischen Quadraten](https://github.com/sebastian-hanisch/orthogonale-quadrate-demo) gelingt derselbe Zweischritt
bei Ordnung 10 häufig; hier bei 15, 21 und 27 Personen selten oder in keinem der gewürfelten Systeme.

**Höchstens einmal.** Sechs Personen: nur 1 Runde (je zwei der 10 möglichen Runden teilen ein Paar). Zwölf Personen: 4 Runden gibt es, **5 gibt es
nicht** (vollständig durchsucht, 43 773 gesetzte Runden aus 15 400 Runden, 1 296 mit der ersten verträglich; ein zweiter, getrennt geschriebener Weg
im Orakeltest kommt zum selben Nein). „Genau einmal“ ist bei 12 schon durch Zählen ausgeschlossen. Lokalsuche unterhalb der Schranke (je 5 Läufe,
höchstens 100 000 Schritte):

| Personen | Runden (Schranke) | mit Plan | Schritte im Median |
|---|---|---|---|
| 15 | 6 (7) | 5 von 5 | 93 |
| 15 | 7 (7) | 5 von 5 | 78 |
| 18 | 6 (8) | 5 von 5 | 14 |
| 18 | 7 (8) | 5 von 5 | 60 |
| 18 | 8 (8) | 0 von 5 (kleinste erreichte Zahl überzähliger Begegnungen: 1) | – |
| 21 | 7 (10) | 5 von 5 | 19 |
| 21 | 8 (10) | 5 von 5 | 29 |
| 21 | 9 (10) | 5 von 5 | 21 959 |

Für 18 Personen gibt es laut Literatur 8 Runden: Ein Nearly-Kirkman-Tripelsystem (v/2 − 1 Runden, kein Paar doppelt) existiert für jedes durch
6 teilbare v ab 18 ([Rees und Stinson 1987](https://cs.uwaterloo.ca/~dstinson/papers/J69.pdf)); hier ist keines gebaut.

**Mit Drehsymmetrie** (feste Reihenfolge: ein Lauf mit 400 000 Knoten; Neustarts: 10 Läufe mit höchstens 20 Anläufen zu 20 000 Knoten, zusammen
dasselbe Budget; Zahlen = Knoten bis zum Plan)

| Personen | drei Kreise: fest | drei Kreise: Neustarts, Median | zwei Kreise + Mitte: fest | zwei Kreise + Mitte: Neustarts, Median |
|---|---|---|---|---|
| 9 | 4 | 10 von 10, 4 | nicht möglich | – |
| 15 | **leer (vollständig, 5 025)** | 10 von 10 Läufen leer | 9 | 10 von 10, 17 |
| 21 | 2 863 | 10 von 10, 77,5 | nicht möglich | – |
| 27 | 399 | 10 von 10, 242,5 | 1 088 | 10 von 10, 287 |
| 33 | 117 168 | 10 von 10, 407,5 | nicht möglich | – |
| 39 | Budget | 10 von 10, 799,5 | 573 | 10 von 10, 2 531,5 |
| 45 | Budget | 10 von 10, 662 | nicht möglich | – |
| 51 | Budget | 10 von 10, 887,5 | Budget | 10 von 10, 2 907,5 |
| 57 | Budget | 10 von 10, 10 531,5 | nicht möglich | – |
| 63 | Budget | 10 von 10, 4 764 | 29 288 | 10 von 10, 1 969 |
| 69 | Budget | 10 von 10, 9 770,5 | nicht möglich | – |
| 75 | Budget | 10 von 10, 1 678,5 | Budget | 10 von 10, 5 261,5 |

Zu „15: 10 von 10 Läufen leer“: Eine vollständige Suche, die leer endet, zeigt, dass die Bauart keinen Plan enthält; das gilt in jeder
Reihenfolge. Der Erzeuger rechnet den leeren Lauf deshalb einmal und übernimmt ihn für die übrigen Zufalls-Seeds.

* **Jede Größe v ≡ 3 (mod 6) von 9 bis 75 (12 Größen) ist mit Neustarts in mindestens einer Bauart in 10 von 10 Läufen gelöst.** Ob das darüber
  hinaus so bleibt, ist nicht gemessen.
* Die feste Reihenfolge endet bei „drei Kreise“ in den gemessenen Größen ab 39 am Budget; mit denselben Knoten auf Neustarts verteilt reichten dort
  höchstens 65 624 Knoten je Lauf.
* **Falsche Bauart:** Für 15 Personen enthält „drei Kreise“ keinen Plan (vollständige Suche, 5 025 Knoten; zweiter Weg im Orakeltest über 3 150
  Basisrunden mit passenden Differenzen, keine ergänzbar). Mit „zwei Kreise und Mitte“ ist er nach 9 Knoten da. „Leer“ heißt: **in dieser
  Bauart**, nicht „gibt es nicht“.
* **Formel:** AG(d, 3) liefert die Pläne für 9, 27 und 81 ohne Suche.

**Mischproben** (ja/nein, fehlerfrei, genau d positive Proben, ausgewertet mit COMP; Pools = Personen, Proben = Gruppen der ersten l Runden; je
Größe ein Rundenplan aus der Drehsymmetrie; Vergleich: je 10 Zufallsmatrizen, Median). Die Spalte „Rundenplan exakt“ gilt für den je Größe
benutzten Plan, nicht für Rundenpläne allgemein. „Nicht gebaut“ heißt: Die rundenweise gierige Zufallsbauweise wird so nah am vollen Plan nicht
eingesetzt (bei voller Rundenzahl müsste sie selbst einen Rundenplan bauen).

| Matrix (l Runden) | d | Rundenplan exakt | zufällig, höchstens ein gemeinsamer Pool | zufällig, nur gleich volle Pools |
|---|---|---|---|---|
| 15 × 20 (4) | 2 | 100 % | 100 % | 68,2 % |
| 15 × 20 (4) | 3 | 60,0 % | 61,6 % | 30,2 % |
| 15 × 35 (7, voller Plan) | 3 | 44,9 % | nicht gebaut | 9,3 % |
| 21 × 49 (7) | 3 | 56,7 % | 56,1 % | 24,9 % |
| 21 × 70 (10, voller Plan) | 3 | 40,0 % | nicht gebaut | 11,4 % |
| 45 × 105 (7) | 3 | 88,5 % | 88,6 % | 69,4 % |
| 45 × 105 (7) | 5 | 35,4 % | 35,6 % | 19,9 % |

* Bis d = 2 ist COMP in jeder Matrix dieser Art exakt: Zwei andere Proben treffen höchstens zwei der drei Pools einer Probe (Beweis; im Test
  vollständig aufgezählt für die Pläne aus 3, 4 und 7 Runden bei 15 Pools und für 5 Zufallsmatrizen 21 × 35).
* **Satz** (hier hergeleitet und gegen Aufzählung geprüft): In jeder Matrix, in der jede Probe in 3 Pools ist, jeder Pool l Proben hat und zwei Proben
  höchstens einen Pool teilen, ist die **mittlere** Zahl falsch Positiver bei d zufälligen positiven Proben dieselbe, bei gleicher Probenzahl b und
  gleichem l:
  b·[C(b−1,d) − 3·C(b−l,d) + 3·C(b−2l+1,d) − C(b−3l+2,d)] / C(b,d). Bei 15 × 20 und d = 3: genau 9/19; bei ungebremstem Zufall sind es dort im Median
  der 10 gewürfelten Matrizen etwa 1,17. Den Anteil exakter Ergebnisse legt der Satz nicht fest. Unterhalb des vollen Plans (15 × 20, 21 × 49,
  45 × 105; d = 1 bis 5, also 15 Vergleiche; bis d = 2 ist der Abstand nach dem Beweis oben null) lag der benutzte Rundenplan höchstens 1,63
  Prozentpunkte vom Median der 10 gierig gewürfelten Matrizen mit höchstens einem gemeinsamen Pool entfernt. Nähe zum Median heißt nicht, dass der
  Anteil dort von der Matrix unabhängig ist; wie weit die einzelnen gewürfelten Matrizen streuen, ist hier nicht ausgewertet.
* Folge für diese Kennzahlen: Beim Mittelwert falsch Positiver bringt der Rundenplan gegenüber einer anderen Matrix gleicher Größe mit gleich
  vollen Pools und höchstens einem gemeinsamen Pool nichts Zusätzliches, gegenüber ungebremstem Zufall viel. Beim Anteil exakter Ergebnisse gilt
  die Nähe nur für die Vergleiche unterhalb des vollen Plans; beim vollen Plan 15 × 35 hängt er an der gewählten Matrix (nächste Tabelle). Der
  Rundenplan liefert solche Matrizen, die sich zugleich rundenweise abschneiden lassen.
* Positivmengen: alle bei höchstens 200 000 Mengen, sonst eine Stichprobe von 40 000; Vergleichsmatrizen bei mehr als 3 000 Mengen Stichprobe von
  3 000.

**Voller Plan 15 × 35: Der Anteil hängt an der Matrix** (alle Positivmengen gezählt; jede Matrix hat 35 Proben, jeder Pool 7, zwei Proben teilen
höchstens einen Pool. Für COMP zählt nur, welche Proben es gibt, nicht ihre Einteilung in Runden.)

| volle Matrix 15 × 35 | Anzahl | exakt, d = 3 | exakt, d = 4 |
|---|---|---|---|
| der hier benutzte Rundenplan (zwei Kreise und Mitte) | 1 | 44,9 % | 5,2 % |
| andere in Runden zerlegbare Systeme der Messreihe „erst System, dann Runden“ | 7 | 33,5 % bis 33,9 % | 5,7 % |
| nicht in Runden zerlegbare Systeme (die ersten 30 der Messreihe) | 30 | 32,3 % bis 35,4 % | 5,6 % bis 5,7 % |

* Die 44,9 % sind der Wert dieses einen Plans, keine Eigenschaft von Rundenplänen. Bei d = 4 liegt derselbe Plan unter den anderen.
* Die Summe der falsch Positiven ist in allen 38 Matrizen gleich (d = 3: 7 560 über 6 545 Mengen), wie der Satz es verlangt.
* Eine volle Matrix mit höchstens einem gemeinsamen Pool muss kein Rundenplan sein: Sie ist ein Tripelsystem, und von 2 000 gewürfelten zerfallen
  nur 7 in Runden (Tabelle oben).
* Die Systeme stammen aus Stinsons Verfahren (nicht gleichverteilt); wie viele von ihnen bis auf Umbenennen verschieden sind, ist nicht geprüft.
  Für 21 × 70 sind keine anderen vollen Matrizen gemessen.

**Zum Verfahren Tapestry** (Ghosh und andere, „A Compressed Sensing Approach to Pooled RT-PCR Testing for COVID-19 Detection“, arXiv:2005.07895):
Die Autoren schlagen Kirkman-Matrizen vor und zeigen, dass sie bei bis zu zwei positiven Proben exakt auswerten. Die Versuche im Labor mit künstlich
zugesetzter RNA (Oligomere) nutzen laut Text für die Matrizen 16 × 40 und 24 × 60 Matrizen aus Simulated Annealing, **nicht** aus
Kirkman-Systemen; nur 30 × 120 heißt dort Kirkman-Matrix. Nach der eigenen Bedingung des Papiers (Zeilenzahl 6t + 3) kann es mit 30 Zeilen kein
solches System sein. Das Papier schreibt auch, ganze oder teilweise Kirkman-Matrizen ließen sich mit gierigen Suchverfahren für das
Social-Golfer-Problem bauen; wie die 30 × 120 erzeugt wurde, habe ich im Papier nicht gefunden (Volltext danach durchsucht). Seine
Prävalenzzahlen beruhen auf Simulationen mit eigenem Rauschmodell und lassen sich mit dem binären COMP hier nicht nachvollziehen; sie sind nicht
übernommen.

## Ehrliche Grenzen

* Ohne Gruppe sind nur die genannten Verfahren und Budgets gemessen. SAT-Löser, SAT modulo Symmetrien und die Social-Golfer-Verfahren der
  Literatur sind nicht gemessen.
* Die Drehsymmetrie ist nur bis 75 Personen gemessen, und nur in zwei Bauarten.
* Stufe 3 (Multiplikator) ist nicht gemessen.
* Pools: nur ja/nein, fehlerfrei, feste Zahl positiver Proben; keine Mengen, keine Verdünnung, kein Rauschen.
* Keine Wünsche, Sperrpaare oder Abteilungen.
* Vollständige Suche ist eine Rechnerprüfung, kein formaler Beweis.

## Befunde und Korrekturen gegenüber früheren Rechnungen

* Eine frühere Messung mit CP-SAT hatte für die Drehsymmetrie nur die Bauart „zwei Kreise und Mitte“ geprüft. Diese ist für 21 Personen gar nicht
  möglich (Zählargument). Mit „drei Kreise“ findet die eigene Suche den Plan für 21 nach 2 863 Knoten.
* Frühere Fehlschläge mit Drehsymmetrie bei größeren Größen sagten nichts über die Größe selbst: Die eigene Suche mit Neustarts löst „zwei Kreise
  und Mitte“ auch bei 63 in 10 von 10 Läufen und jede gemessene Größe bis 75 in mindestens einer Bauart in 10 von 10 Läufen. Woran jene Läufe
  scheiterten (Löser, Modell, Zeitlimit), ist hier nicht getrennt gemessen.
* Ohne Gruppe ist jetzt auch das CP-SAT-Modell „Runde × Dreiergruppe“ gemessen, das dieselbe Darstellung wie die eigene exakte Überdeckung nutzt:
  bei 21 und 27 in keinem Lauf ein Plan.
* Die Läufe ohne Vorgabe bei 21 und 27 und die Lokalsuche enden jetzt an Knoten- oder Schrittbudgets statt an Zeitlimits und wurden neu gemessen.
* Für „zwei Kreise und Mitte“ bei 27 braucht die feste Reihenfolge hier 1 088 Knoten; die Zahl hängt an der Nummerierung der Bedingungen.

## Verifikation

184 Tests (`pytest tests/ -q`), keiner hängt an einer Laufzeit.

* **Einheiten an Mini-Instanzen** (`test_units.py`): Prüfer am 3×3-Gitter, Differenzenklassen bei 21, Basisrunden von Hand, Knotenzahlen, Tausch-
  Differenz der Lokalsuche gegen volle Neuzählung (200 Zufallstausche), STS(9), vollständige Suche für 6, 9 und 12, AG(2, 3), Pools 15 × 20,
  Seed-Läufe der Symmetriebrechung und volle Matrizen am 3×3-Gitter.
* **Orakel** (`test_oracle_kirkman.py`): Prüfer gegen die Inzidenzmatrix, alle Rundenpläne für 9 gegen eine Aufzählung, zwölf Personen und die
  leere Bauart bei 15 auf einem zweiten Weg, COMP gegen die Definition, die Formel gegen Aufzählung in mehreren linearen Matrizen (und ein
  Gegenbeispiel ohne die Voraussetzung), exakte Überdeckung gegen alle Teilmengen; die Trennung in zerlegbare und nicht zerlegbare Systeme auf
  einem zweiten Weg und je eine volle Matrix jeder Gruppe nach der Definition von COMP ausgezählt (d = 3).
* **Eigenschaften:** Umbenennen und Teilmengen von Runden bleiben gültig, bis zu zwei positive Proben immer exakt, gemischte Reihenfolge ändert
  „leer“ nicht.
* **Zahlen dieser README** (`test_claims.py`): aus den Rechenkernen oder den eingefrorenen Dateien, deren Zeilen teils neu gerechnet werden; jeder
  gespeicherte Plan wird gegen die Definition geprüft.
* `python tools/kmn_make_tables.py --check` und `python tools/kmn_make_cpsat.py --check` (ohne OR-Tools) prüfen die gespeicherten Pläne; das erste
  rechnet auch die Seed-Läufe der Symmetriebrechung und die vollen Matrizen neu. Im Test sind die vollen Matrizen und Stufe 1 ganz neu gerechnet,
  Stufe 0 nur für die ersten 40 Seeds.
* `test_kopie.py`: `kmn_exact.py` stimmt mit der Quelle in orthogonale-quadrate-demo überein (übersprungen, wenn sie nicht daneben liegt).

Nicht im Test: die Rechenzeiten in der App (einmal mit dem Laufzeit-venv gemessen, je Eingabe höchstens etwa 2 s) und die Literaturangaben.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `kmn_check.py` | Prüfer nach der Definition |
| `kmn_exact.py`, `kmn_direct.py` | Algorithmus X; Suche ohne Vorgabe |
| `kmn_orbits.py`, `kmn_structure.py`, `kmn_restart.py` | Drehen, die zwei Bauarten, Neustarts |
| `kmn_local.py`, `kmn_sts.py`, `kmn_atmost.py` | Lokalsuche, System dann Runden, vollständige Suche |
| `kmn_affine.py`, `kmn_plans.py` | Formel, fertige Pläne |
| `kmn_pools.py` | Mischproben, COMP, Satz zum Mittelwert |
| `kmn_measure.py`, `kmn_tabellen.json`, `kmn_cpsat.json` | Messreihen |
| `kmn_evaluation.py`, `kmn_visualization.py`, `kmn_pdf_export.py` | Verdikte, Abbildungen, PDF |
| `kmn_constants.py`, `kmn_presets.py`, `kmn_layout.py`, `kmn_rng.py` | Einstellungen, Presets, fester Kopf, SplitMix64 |
| `tools/kmn_make_tables.py`, `tools/kmn_make_cpsat.py` | Erzeuger der eingefrorenen Dateien |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

* Klassen von Plänen bis auf Umbenennen zählen.
* Simulated Annealing und Auffüllen für Sitzpläne mit Abteilungen: [Tischrotation](https://github.com/sebastian-hanisch/tischrotation-demo). Lässt man
  im 3×3-Gitter die Zeilenrunde weg, sind die übrigen drei Runden der Fall „drei Abteilungen zu drei“.
* Zweiergruppen ([Spielplan eines Rundenturniers](https://github.com/sebastian-hanisch/round-robin-demo)) und größere Gruppen.
* Adaptive Gruppentests und Messungen je Probe: [Gruppentest](https://github.com/sebastian-hanisch/gruppentest-demo).
* RT-PCR-Mengen und Compressed Sensing.

## Verwandte Demos

* [Steinersche Tripelsysteme](https://github.com/sebastian-hanisch/steiner-tripel-demo): Existenz und Bau ohne Runden.
* [Orthogonale lateinische Quadrate](https://github.com/sebastian-hanisch/orthogonale-quadrate-demo): dieselbe Rechenform, anderer Ausgang.
* [Kramer-Mesner-Methode](https://github.com/sebastian-hanisch/kramer-mesner-demo): eine Gruppe vorgeben, allgemein.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
