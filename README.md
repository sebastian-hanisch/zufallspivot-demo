# Gleicher Erwartungswert, anderes Verhalten – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-zufallspivot-demo.streamlit.app/)**

Zufälliger Pivot beim **Korrelationsclustering**. Stück der Reihe „Probabilistische Methode“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe stellt zwei Fragen: **Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?** Diese Seite gehört zur zweiten.

In „Aus dem Erwartungswert wird ein Verfahren“ hielt jede Reihenfolge die Zusage. Beim Zufalls-Pivot ist die Reihenfolge der Zufall, zugesagt ist ein Mittelwert; einfache feste Regeln wie die zwei nach Grad haben keine Konstante. Alle Eingaben sind ausgedacht; ein Logistik-Vehikel gibt es nicht.

## Warum dieses Problem

Für jedes Paar von Personen liegt ein Urteil vor, „passt“ (+) oder „passt nicht“ (−). Gesucht ist eine Einteilung in beliebig viele Gruppen mit möglichst wenigen **Widersprüchen** (+ getrennt oder − zusammen). Der Pivot (KwikCluster, CC-Pivot) wählt eine offene Person gleichverteilt, nimmt ihre offenen +-Nachbarn dazu und wiederholt das mit dem Rest. Zugesagt ist E[Kosten] ≤ 3 · OPT. **Was sagt das über einen einzelnen Lauf?**

**Kernaussage.** Gehören alle zusammen, nur m′ Paare ohne gemeinsame Person passen nicht, dann kostet ein Pivot-Lauf im Mittel für jedes m′ von 1 bis n/2 das (3 − 6/n)-Fache des Optimums (n ≥ 3). „Gleicher Erwartungswert“ heißt: gleich als Vielfaches des Optimums; in Widersprüchen sind es bei n = 20 zwischen 2,7 und 27. Dort heißt dieselbe 2,7 bei m′ = 1: 90 % der Läufe optimal, 10 % das 18-Fache; bei m′ = 10: jeder Lauf und jede Pivotfolge genau 2,7, sodass Wiederholen nichts bringt. Voraussetzungen: vollständige 0/1-Eingabe, gleichverteilter Pivot, Gruppe = Pivot plus offene +-Nachbarn, diese gebaute Familie. **Die Familie selbst ist leicht:** „alle in eine Gruppe“ ist dort optimal. Teuer wird ein Pivot-Lauf (n > 3), wenn der erste Pivot an einem störenden Paar beteiligt ist: Die Gruppe ist genau seine offene +-Nachbarschaft, also bleibt sein Partner draußen. Solange 2m′ < n ist, vermeidet das eine passende Pivotwahl (bei n = 20, also bis m′ = 9, liefern „Grad absteigend“, „Gier je Dreieck“, die LP-Regel und die bedingte Erwartung mit derselben Gruppenbildung dort das Optimum, „Grad aufsteigend“ nicht), bei m′ = n/2 keine.

## Modell

* Eingabe: n Knoten, jedes Paar hat genau ein Urteil, Gewicht 1. Ausgabe: eine Einteilung in beliebig viele Gruppen. Kosten = Zahl der Widersprüche, OPT = kleinste Kosten.
* Zugesagt (Ailon, Charikar, Newman; Theorem 6.1 in Ailons Dissertation, siehe Quellen): E[Kosten] ≤ 3 · OPT, Erwartung über die Pivotwahl bei fester Eingabe. **Je Lauf ist nichts mit 3 zugesagt.** Wegen Kosten ≥ OPT folgt nach Markov (eine Zeile, eigene Folgerung): P(ein Lauf > (3 + ε) · OPT) ≤ 2/(2 + ε), also verfehlen k unabhängige Läufe die Marke alle höchstens mit (2/(2 + ε))^k. Dass Wiederholen unter 3 · OPT führt, folgt daraus nicht: Auf der gebauten Familie mit m′ = n/2 kostet jeder Lauf (3 − 6/n) · OPT, und das kommt 3 beliebig nahe.
* „Bester von k“ ist der Erwartungswert des Minimums von k unabhängigen Läufen („im Mittel“).
* Die Formeln stehen auch im 📐-Expander der App.

## Methodik

* **Exakte Verteilung ohne Stichprobe.** Nach dem Pivot u bleibt R ∩ N⁻(u). Ein Merkspeicher über die erreichbaren Restmengen liefert die ganze Kostenverteilung (Gleitkomma). Im ungünstigsten Fall sind es exponentiell viele Restmengen (alle Paare −: alle 2^n); die Grenze liegt bei 300 000. Höchstens gerechnete Zahl (mit voller und leerer Menge): Paarfamilie 22 (2m′ + 2), Katalog mit n = 16: 1 174, gepflanzt mit n = 40: 9 013, Tabelle mit n = 40: 70 683.
* **Zeilen in Experiment 2.** Die Pivot-Zeilen bilden die Gruppe wie der Zufalls-Pivot: Zufall; bester von 100 (im Mittel); Grad aufsteigend / absteigend (Grad = +-Partner in der ganzen Eingabe); Gier je Dreieck (neue Widersprüche je zerstörtem schlechtem Dreieck; keine Zusage bekannt, nicht gesucht); Feste Regel mit LP-Schranke (kleinster Quotient neue Widersprüche / LP-Ladung, jeder Lauf ≤ 3 · LP; Algorithmus 4 bei Fischer u. a.); Bedingte Erwartung (das Verfahren der Seite „Aus dem Erwartungswert wird ein Verfahren“ dieser Reihe: kleinstes c(u) + E(Rest), jeder Lauf ≤ E des Zufalls-Pivot). Dazu stehen zum Vergleich Pivot + einmal Nachbessern (Mittel aus 20 Starts), „eine Gruppe“ und „alle einzeln“. Wählen mehrere Personen gleich gut, ist das Mittel über **alle** Gleichstände gezeigt, dazu der billigste und teuerste Weg; er begrenzt jede feste Gleichstandsregel.
* **Nachbessern (Lokalsuche):** eine Person verschieben (auch in eine neue Gruppe) oder zwei Gruppen verschmelzen, solange das echt spart. Gemessen mit zwei Gleichstandsregeln (Gruppe mit kleinstem Knoten bzw. zufällig gezogen). Ein nachgebesserter Pivot-Lauf kostet höchstens so viel wie der Lauf davor, also gilt auch für Pivot + Nachbessern E[Kosten] ≤ 3 · OPT; darüber hinaus wird keine Zusage behauptet. Die Pivot-Zeilen sind exakte Werte, das Nachbessern ein Mittel aus 20 Starts: Außerhalb der Paarfamilie (dort endet jeder nachgebesserte Lauf im Optimum) spricht das Verdikt von diesen Starts. Liegt ihr Mittel höchstens zwei Standardfehler von der besten Pivot-Zeile, sagt es, dass 20 Starts nicht entscheiden, wie die Erwartungswerte liegen (eine Faustregel, kein Test mit Garantie).
* **Optima.** n = 16 (Katalog, 120 Instanzen): metrisches LP bzw. ILP (HiGHS, `mip_rel_gap=0`), zweites Verfahren dynamische Programmierung über alle Teilmengen. Störung (2 400 Instanzen, n = 20) und gepflanzt (420 plus 30 Instanzen, n = 40): LP bzw. ILP; zweiter Beweis ohne Löser: ebenso viele schlechte Dreiecke ohne gemeinsames Paar (2 400 + 409 + 30) oder eine Dreieckspackung in Brüchen, deren Wert über OPT − 1 liegt (11). Zu jedem Optimum ist eine Einteilung gespeichert und wird nachgezählt. Für n = 40 mit Zufallsurteilen ist **kein** Optimum bewiesen; Bezug ist die beste gefundene Einteilung (100 Abstiege der Lokalsuche, die billigste Pivotfolge, die 20 Nachbesser-Starts, „eine Gruppe“).
* **LP-Ladung.** Die Lösung hängt am Löser, deshalb ist x eingefroren und wird nicht neu gelöst. Der Test prüft die Zulässigkeit in Brüchen und für n = 16, dass eine mitgespeicherte Packung höchstens 0,01 darunter liegt (also ist x bis auf diesen Abstand optimal, unabhängig vom Löser).
* **Zufall:** SplitMix64 (`zpv_rng.py`, Kopie der Vorlage), alle Instanzen aus festen Seeds. Die App braucht keinen Löser (kein scipy zur Laufzeit).

## Befunde (gemessen, keine Behauptungen)

### Paarfamilie, n = 20 (Formel und exakt)

E/OPT = 3 − 6/n und bester von k / OPT = 1 + (2m′/n)^k · (n − 3)/m′ (für n ≥ 3 und 1 ≤ m′ ≤ n/2).

| m′ | 1 | 3 | 5 | 8 | 10 |
|---|---|---|---|---|---|
| Anteil optimaler Läufe | 90 % | 70 % | 50 % | 20 % | 0 |
| teurer Lauf / OPT | 18 | 6,67 | 4,40 | 3,13 | 2,70 |
| E / OPT | 2,70 | 2,70 | 2,70 | 2,70 | 2,70 |
| bester von 3 | 1,017 | 1,153 | 1,425 | 2,088 | 2,700 |
| bester von 10 | 1,000 | 1,000 | 1,003 | 1,228 | 2,700 |
| bester von 100 | 1,000 | 1,000 | 1,000 | 1,000 | 2,700 |

* Läufe, bis mit mindestens 95 % ein optimaler dabei war (m′ = 1 bis 10): 2, 2, 3, 4, 5, 6, 9, 14, 29, nie.
* m′ = n/2: jede Pivotfolge kostet 3n/2 − 3 (alle Folgen bei n = 6 und 8 aufgezählt); es entstehen n verschiedene Einteilungen mit demselben Wert.
* Ein Verschmelzen repariert jeden teuren Lauf dieser Familie (Gewinn n − 3; bis n = 12 für jedes m′ nachgezählt).
* Die Endfälle stehen in der Literatur (m′ = 1: Ailon, Dissertation, Teil II, Kapitel 7; m′ = n/2: Fischer u. a., Beweis zu Satz 3). Die Reihe dazwischen ist eine Rechnung in drei Zeilen; ob sie veröffentlicht ist, wurde nicht gesucht.
* Sechs Personen: m′ = 1: Kosten 1 mit 2/3, 4 mit 1/3; m′ = 2: 2 mit 1/3, 5 mit 2/3; m′ = 3: immer 6; jedes Mal E/OPT = 2.

### Genau ein gekipptes Urteil (n = 20, m′ = 10)

Alle 190 Fälle gerechnet; es gibt nur zwei bis auf Umbenennen. **Fall A** (ein − wird +, 10 Paare): die Familie mit m′ = 9, E/OPT 2,7, zwei Personen ohne „passt nicht“, bester von 100: 1,0001. **Fall B** (ein + wird −, 180 Paare): OPT 11; Läufe kosten 28 (80 %), 26 (10 %), 41 (10 %), E = 29,1 (E/OPT 2,645), bester von 100 im Mittel 2,364; kein Pivot-Lauf ist optimal. In beiden Fällen ist „alle in eine Gruppe“ optimal.

### Störung mit Rate ε (je Zelle 200 Instanzen, Zufalls-Seeds 0 bis 199)

Mittel ± Standardfehler, als Vielfaches des Optimums. „Glückspivot“: eine Person ohne „passt nicht“, und „alle in eine Gruppe“ ist optimal.

| ε | jedes Paar: E | jedes Paar: bester von 100 | Glückspivot / unverändert | nur + wird −: E | nur + wird −: bester von 100 | nur − wird +: bester von 100 (E immer 2,700) | Glückspivot |
|---|---|---|---|---|---|---|---|
| 0,5 % | 2,655 ± 0,003 | 2,392 ± 0,027 | 10 / 79 | 2,646 ± 0,004 | 2,426 ± 0,016 | 2,624 ± 0,025 | 9 |
| 2 % | 2,537 ± 0,006 | 1,924 ± 0,031 | 29 / 5 | 2,524 ± 0,006 | 2,049 ± 0,016 | 2,326 ± 0,050 | 44 |
| 5 % | 2,345 ± 0,007 | 1,545 ± 0,023 | 44 / 0 | 2,326 ± 0,008 | 1,665 ± 0,013 | 1,935 ± 0,060 | 90 |
| 10 % | 2,086 ± 0,008 | 1,327 ± 0,014 | 42 / 0 | 2,069 ± 0,008 | 1,437 ± 0,008 | 1,587 ± 0,057 | 131 |

* In den zwei Arten mit neuen „passt nicht“ sinken die Zellmittel des Erwartungswerts **als Vielfaches des Optimums** mit der Rate (keine der 1 600 Instanzen liegt über 2,7). In Widersprüchen steigt er, weil das Optimum wächst: Ausgangsfamilie 27 bei Optimum 10, bei ε = 10 % im Mittel 54,8 bei 26,4 (jedes Paar) bzw. 57,0 bei 27,7 (+ wird −). Bei „nur − wird +“ bleibt E/OPT in allen 800 Instanzen 2,7 (die Eingabe ist wieder die Familie, mit gleichem oder kleinerem m′).
* **Zwei Wege, wie Wiederholen wieder wirkt.** (1) Bleibt durch ein verschwundenes „passt nicht“ eine Person ganz ohne „passt nicht“, führt sie als erster Pivot zu „alle in eine Gruppe“. In allen 399 gemessenen Instanzen mit einer solchen Person ist das optimal (Glückspivot), und der beste von 100 liegt dort höchstens beim 1,009-Fachen des Optimums. Wird nur „−“ zu „+“, werden bei jedem Kippen beide Partner so frei. Kann jedes Paar kippen, entsteht oft keiner: Von den Instanzen mit verschwundenem „passt nicht“ blieben bei ε = 0,5, 2, 5 und 10 % ohne Glückspivot 0 von 10, 10 von 39, 26 von 70 und 86 von 128. (2) Zusätzliche „passt nicht“ geben den Läufen verschiedene Kosten (in allen gemessenen Instanzen mit neuem „passt nicht“ mindestens zwei Werte), und der beste von 100 fällt auch ohne Glückspivot, jeweils als Vielfaches des mitwachsenden Optimums: jedes Paar kann kippen, Instanzen ohne Glückspivot mit den ungekippten (je 2,70) 2,47, 2,08, 1,70, 1,41 für ε = 0,5 bis 10 %, ohne sie 2,30, 2,06, 1,70, 1,41.
* „Alle in eine Gruppe“ war in allen 2 400 Instanzen optimal. **Das ist eine Zählung, kein Satz.** In den gemessenen Instanzen ist also auch die gestörte Familie mit diesem Mittel gelöst.
* Verdikte über alle 2 400 Instanzen: „Wiederholen gewinnt“ 1 314, „Unverändert“ 687, „Glückspivot“ 399; „Auch ohne Glückspivot ans Optimum“ und „Wiederholen bringt weniger als 0,05 · OPT“ kommen nicht vor (mit gesetzten Werten getestet).
* Standardeinstellung der App (jedes Paar, 2 %, kleinster Seed ab 1 mit gekipptem Urteil): Seed 1, 8 gekippt, Erwartungswert 2,37, bester von 100: 1,61.

### Reihenfolgeregeln (Experiment 2, je Zelle 30 Instanzen)

Mittel des Verhältnisses zum Bezug, **erste Zahl n = 16 (Bezug: Optimum), zweite n = 40** (Zufallsurteile: beste gefundene Einteilung, die wahren Verhältnisse sind mindestens so groß; gepflanzt: Optimum). Gepflanzt: 4 Gruppen, 8 bzw. 20 falsche Urteile.

| Zeile | 30 % + | 50 % + | 70 % + | gepflanzt |
|---|---|---|---|---|
| Zufalls-Pivot, Mittel | 1,44 / 1,40 | 1,38 / 1,27 | 1,45 / 1,50 | 1,81 / 2,48 |
| bester von 100 (im Mittel) | 1,12 / 1,24 | 1,14 / 1,16 | 1,12 / 1,26 | 1,01 / 1,00 |
| Grad aufsteigend | 1,26 / 1,27 | 1,35 / 1,26 | 1,63 / 1,67 | 1,30 / 2,07 |
| Grad absteigend | 1,73 / 1,62 | 1,46 / 1,29 | 1,18 / 1,28 | 2,70 / 4,27 |
| Gier je Dreieck | 1,09 / 1,17 | 1,13 / 1,15 | 1,12 / 1,25 | 1,00 / 1,00 |
| Feste Regel mit LP-Schranke | 1,15 / 1,21 | 1,25 / 1,23 | 1,18 / 1,29 | 1,00 / 1,00 |
| Bedingte Erwartung | 1,11 / 1,18 | 1,13 / 1,14 | 1,12 / 1,25 | 1,00 / 1,00 |
| Pivot + einmal Nachbessern | 1,04 / 1,03 | 1,04 / 1,03 | 1,01 / 1,00 | 1,01 / 1,00 |
| eine Gruppe | 4,23 / 3,04 | 1,77 / 1,40 | 1,04 / 1,00 | 11,71 / 29,47 |
| alle einzeln | 1,68 / 1,32 | 1,71 / 1,39 | 2,52 / 2,30 | 3,64 / 9,53 |

* **Die bessere Gradrichtung kippt mit der Dichte** (Zellmittel bei 30 % und 70 % +, n = 16 und 40, gegen das Zufallsmittel). Je Instanz bei n = 16 (Mittel über die Gleichstände; in Klammern: in jedem Gleichstandsweg): bei 30 % liegt „aufsteigend“ in 30 von 30 unter dem Zufallsmittel (26), „absteigend“ in 29 darüber (27); bei 70 % „aufsteigend“ in 28 darüber (24), „absteigend“ in 29 darunter (26). Bei 50 % gemischt (15 / 15 und 9 / 21 unter / über).
* Gier liegt in allen acht Zellmitteln vor beiden Gradregeln, auch mit ihrem teuersten Gleichstandsweg gegen den billigsten der Gradregel. Je Instanz (n = 16, 120 Instanzen) lag im Mittel über die Gleichstände keine Gradregel echt vor Gier; mit günstigster Wahl der Gradregel gegen ungünstigste der Gierregel je einmal.
* **Beide Gradregeln haben keine Konstante** (n = 20): ein einziges „passt nicht“: „aufsteigend“ 18 bei OPT 1; „+-Stern“ (eine Person passt zu allen, die übrigen paarweise nicht): „absteigend“ 171 bei OPT 18.
* **LP-Regel gegen Gier, gegen die bedingte Erwartung und gegen den besten von 100** (gepaart, LP minus Vergleich, ± Standardfehler; positiv = LP teurer; in jeder Zelle trennbar mit 2 Standardfehlern):

| Zelle | − Gier | − bedingte Erwartung | − bester von 100 |
|---|---|---|---|
| n = 16, 30 % | +0,063 ± 0,014 | +0,043 ± 0,015 | +0,034 ± 0,015 |
| n = 16, 50 % | +0,119 ± 0,015 | +0,125 ± 0,017 | +0,114 ± 0,016 |
| n = 16, 70 % | +0,057 ± 0,018 | +0,058 ± 0,018 | +0,059 ± 0,018 |
| n = 40, 30 % | +0,039 ± 0,006 | +0,031 ± 0,008 | −0,035 ± 0,006 |
| n = 40, 50 % | +0,077 ± 0,007 | +0,088 ± 0,007 | +0,065 ± 0,007 |
| n = 40, 70 % | +0,038 ± 0,013 | +0,038 ± 0,013 | +0,031 ± 0,013 |

Der Aufwand von LP-Regel und 100 Läufen ist dabei nicht gleichgesetzt. In der Zusage unterscheiden sich LP-Regel und bedingte Erwartung nicht (beide in jedem Lauf ≤ 3 · OPT), wohl aber im Aufwand: ein LP polynomieller Größe statt einer Rekursion über Restmengen. Im Mittel ist die LP-Regel in den sechs Zufallszellen teurer als die bedingte Erwartung.

* **Pivot + einmal Nachbessern** hat in den sechs Zufallszellen das kleinste Mittel aller Zeilen (bei 70 %, n = 40: 1,000 gegen 1,001 für „eine Gruppe“).
* **Bei 70 % + ist „alle in eine Gruppe“ im Zellmittel billiger als jede Pivot-Zeile** (n = 16: 1,04 gegen mindestens 1,12; n = 40: 1,00 gegen mindestens 1,25). Je Instanz: billiger als jede Pivot-Zeile in 16 von 30 (n = 16) bzw. 30 von 30 (n = 40), billiger als der mittlere Pivot in 30 von 30, gleich dem Bezug in 15 bzw. 26.
* **Die LP-Regel hängt an der LP-Lösung:** Bei je 8 Umnummerierungen mit neu gelöstem LP änderte sich ihr Wert in 8 von 120 Instanzen (dabei je 4 bei 30 % und 70 %, keine bei 50 % und gepflanzt); die größte dabei gesehene Spanne war 0,278 · OPT. Mehr Umnummerierungen können mehr und größere Änderungen zeigen. Die App sagt das und meldet in Experiment 2, wenn eine dieser 8 Lösungen einen der beiden angezeigten Vergleiche der LP-Regel kippen würde.

### Gepflanzte Gruppen (n = 40, je Zelle 30 Instanzen)

Zellmittel als Vielfaches des Optimums; Standardfehler des Erwartungswerts je Zelle höchstens 0,025.

| Gruppen, f | Erwartungswert | Median-Lauf | optimale Läufe | bester von 10 | bester von 100 | Median optimal und E ≥ 2 |
|---|---|---|---|---|---|---|
| 2, 1 | 2,78 | 1,00 | 92,5 % | 1,00 | 1,00 | 30 von 30 |
| 2, 2 | 2,80 | 1,00 | 87,4 % | 1,00 | 1,00 | 30 |
| 2, 4 | 2,76 | 1,00 | 74,3 % | 1,00 | 1,00 | 30 |
| 2, 8 | 2,73 | 1,45 | 53,8 % | 1,00 | 1,00 | 23 |
| 2, 16 | 2,67 | 2,20 | 27,7 % | 1,05 | 1,00 | 0 |
| 2, 32 | 2,55 | 2,46 | 8,9 % | 1,23 | 1,00 | 0 |
| 2, 64 | 2,34 | 2,33 | 0,5 % | 1,54 | 1,18 | 0 |
| 4, 1 | 2,62 | 1,00 | 87,3 % | 1,00 | 1,00 | 30 |
| 4, 2 | 2,62 | 1,00 | 77,2 % | 1,00 | 1,00 | 30 |
| 4, 4 | 2,61 | 1,12 | 59,7 % | 1,00 | 1,00 | 28 |
| 4, 8 | 2,56 | 2,30 | 34,3 % | 1,02 | 1,00 | 0 |
| 4, 16 | 2,50 | 2,37 | 11,0 % | 1,18 | 1,00 | 0 |
| 4, 32 | 2,38 | 2,35 | 1,6 % | 1,45 | 1,06 | 0 |
| 4, 64 | 2,13 | 2,12 | 0,0 % | 1,61 | 1,32 | 0 |

* Das Auseinanderfallen von Mittel und typischem Lauf tritt auch ohne gebaute Falle auf, bei wenigen falschen Urteilen. **Das Extrem „Wiederholen hilft gar nicht“ tritt in diesen 14 Zellen nicht auf:** Der beste von 100 liegt im Zellmittel höchstens bei 1,32, bei f = 1 bei 1,00.
* **Pivot + einmal Nachbessern** traf in allen 8 400 Starts (420 Instanzen mal 20) das Optimum, mit beiden Gleichstandsregeln der Lokalsuche. Der Pivot-Start ist dafür hier nicht nötig: Dieselbe Lokalsuche aus „alle einzeln“, aus „eine Gruppe“ oder aus zufälligen 8 Gruppen traf ebenfalls in allen 8 400 Starts, mit beiden Gleichstandsregeln. Dass die Lokalsuche scheitern kann, zeigen die Katalog-Instanzen mit n = 16: dort trafen 47 %, 34 %, 90 % und 96 % der Starts (30, 50, 70 % +, gepflanzt).
* „Alle in eine Gruppe“ und „alle einzeln“ waren in allen 420 Instanzen teurer als der mittlere Pivot-Lauf.
* Verdikte über alle 420 Instanzen: „Mittel weit über dem optimalen Median“ 201, „Mittel und Median verschieden“ 100, „bester von 100 bleibt darüber“ 86, „höchstens 0,1 auseinander“ 33; der Fall „Median optimal, Mittel unter 2“ kommt nicht vor (mit gesetzten Werten getestet).

### Lokalsuche als Verfahren (n = 40, 90 Instanzen mit Zufallsurteilen)

Gleiche gezählte Arbeit: 100 gezogene Pivot-Läufe samt Kostenberechnung lesen im Mittel rund 85 600 Paar-Urteile; mit demselben Budget je Instanz lief eine Lokalsuche mit Neustarts aus zufälligen Einteilungen in 8 Gruppen (nicht abgestimmt) 5- bis 11-mal. Sie war in **90 von 90** Instanzen billiger als der beste der 100 gezogenen Läufe und auch billiger als dessen Mittelwert; ihr Verhältnis zu diesem Mittelwert lag im Mittel bei 0,82 / 0,87 / 0,79 (30 / 50 / 70 % +). „Alle in eine Gruppe“ war in keiner der 90 Instanzen billiger als diese Lokalsuche. Das gilt für diese Zählweise und diese Instanzen; für die Lokalsuche wird keine Zusage behauptet.

### Fehlende Urteile (nur Gegenbeispiel)

+ nur zwischen zwei Seiten zu je s, innerhalb der Seiten kein Urteil (OPT 0). Behandelt der Pivot „kein Urteil“ wie „nicht zusammen“, verletzt er in jeder Folge s(s − 1) Urteile (s = 3, 5, 10: 6, 20, 90). Kein Faktor.

## Befunde und Korrekturen

Erwartet war nach der ersten Rechnung vor dem Bau (anderer Zufallsgenerator, andere Instanzen) zum Teil anderes; hier steht, was sich verschoben hat. Die Seite wurde an die Messung angepasst.

| Größe | erwartet | gemessen |
|---|---|---|
| LP-Regel gegen besten von 100, n = 16, 30 % | nicht trennbar (+0,019 ± 0,010) | LP teurer, +0,034 ± 0,015 (knapp über 2 Standardfehlern) |
| LP-Regel beim Umnummerieren | 5 von 60 Instanzen, größte Spanne 0,111 · OPT | 8 von 120, größte gesehene Spanne 0,278 · OPT |
| 70 % +, n = 16: „eine Gruppe“ billiger als jede Pivot-Zeile je Instanz / optimal | 20 / 13 von 30 | 16 / 15 von 30 |
| Zellmittel „Grad aufsteigend“, 70 %, n = 16 | 1,73 | 1,63 |
| Störung 0,5 % (jedes Paar): E, bester von 100 | 2,653 / 2,403 | 2,655 / 2,392 |
| Störung 10 % (jedes Paar): E, bester von 100 | 2,068 / 1,298 | 2,086 / 1,327 |
| Unverändert bei 0,5 % | 68 von 200 | 79 von 200 |
| größter „bester von 100“ gepflanzt (Zellmittel) | 1,33 (9 Zellen) | 1,32 (14 Zellen) |
| gepflanzt, 4 Gruppen, f = 8: Median-Lauf | 2,37 | 2,30 |
| Pivot + Nachbessern optimal, gepflanzt n = 40 | 100 % in sechs Zellen | alle 8 400 Starts in 14 Zellen |
| Lokalsuche gegen besten von 100 | besser in 90 von 90 bei gleicher Laufzeit (Zeitvergleich) | Zeitvergleich ersetzt durch gezählte Paar-Urteile; 90 von 90 |
| meiste Restmengen in der Tabelle mit n = 40 | 91 357 | 70 683 |
| Restmengen der Paarfamilie (n = 20) | höchstens 11 | 2m′ + 2, also höchstens 22 (volle und leere Menge mitgezählt) |

Gestrichen, weil nicht selbst nachgerechnet oder nicht auf der Seite: Rundungsverfahren mit LP (außer dem Satz aus der Literatur), Zeitangaben als Vergleich, Mittel über Rauschfamilien. „Eine Gruppe“ war in 200 von 200 eingefrorenen Instanzen jeder Zelle optimal. Das ist eine Zählung über diese Instanzen und schließt gestörte Instanzen, auf denen es nicht so ist, nicht aus.

Abweichungen von der geplanten Bedienung: Experiment 4 und Experiment 3 nehmen nur die eingefrorenen Zufalls-Seeds (0 bis 29 bzw. 0 bis 199), damit alle Optima zweifach geprüft sind und die App keinen Löser braucht. Die Rate 0 fehlt als Reglerstufe (Seed und Art wären dort wirkungslos); die Ausgangsfamilie zeigt die Hauptansicht. Die zwei Fälle mit genau einem gekippten Urteil stehen als zwei feste Spalten nebeneinander statt als Knöpfe.

## Zahl → Test

| Zahlen | Test in `tests/test_claims.py` (sofern nicht anders genannt) |
|---|---|
| Tabelle n = 20, 95-%-Läufe, sechs Personen | `test_tabelle_n_zwanzig`, `test_laeufe_bis_95_prozent`, `test_sechs_personen`, `test_erwartungswert_fuer_jedes_m_bei_jeder_groesse_bis_zwanzig` |
| 2,7 bis 27 Widersprüche, vier Regeln am Optimum bis m′ = 9 | `test_gleich_ist_das_vielfache_nicht_die_zahl_der_widersprueche`, `test_vier_regeln_liefern_bis_m_neun_das_optimum` |
| alle Folgen bei m′ = n/2, ein Verschmelzen | `tests/test_oracle_zufallspivot.py` |
| Gradfamilien 18 und 171 | `test_gradfamilien_bei_n_zwanzig_und_optimum_des_sterns` |
| genau ein gekipptes Urteil | `test_genau_ein_gekipptes_urteil`, `test_alle_190_einzelfaelle_sind_je_gleich` |
| Störungstabelle und Sätze dazu | `test_stoerungszellen`, `test_glueckspivot_bringt_den_besten_von_100_nahe_ans_optimum`, `test_nur_passt_nicht_wird_passt_laesst_das_verhaeltnis_bei_2_7`, `test_zweige_ueber_alle_2400_instanzen`, `test_standardeinstellung_der_stoerung`, `test_neue_passt_nicht_senken_das_vielfache_und_heben_die_widersprueche`, `test_verschwundenes_passt_nicht_gibt_nicht_immer_einen_glueckspivot`, `test_neue_passt_nicht_geben_verschiedene_kosten_und_der_beste_faellt` |
| Zellentabelle und Gradrichtung | `test_readme_tabellen_zeilengenau`, `test_die_bessere_gradrichtung_kippt_mit_der_dichte`, `test_gradrichtung_je_instanz_gegen_das_zufallsmittel`, `test_gier_liegt_in_allen_acht_zellmitteln_vor_beiden_gradregeln_auch_mit_unguenstigstem_gleichstand`, `test_gradregel_je_instanz_gegen_gier` |
| gepaarte Unterschiede, Nachbessern-Zeile, 70 % | `test_lp_regel_gepaart_in_den_sechs_zufallszellen`, `test_pivot_mit_nachbessern_hat_in_den_sechs_zufallszellen_das_kleinste_mittel`, `test_siebzig_prozent_eine_gruppe_billiger_als_jede_pivot_zeile` |
| Umnummerieren, Restmengen, Beweisarten | `test_umnummerieren_und_neu_geloestes_lp`, `test_restmengen`, `test_beweisarten_der_eingefrorenen_optima`; `tests/test_data.py` |
| Tabelle gepflanzt und Sätze dazu | `test_readme_tabellen_zeilengenau`, `test_standardfehler_der_gepflanzten_erwartungswerte_hoechstens_0_025`, `test_nachbessern_trifft_in_allen_8400_starts_das_optimum`, `test_nachbessern_ohne_pivot_start_trifft_ebenfalls`, `test_zweige_ueber_alle_420_gepflanzten_instanzen`, `test_triviale_loesungen_sind_gepflanzt_immer_teurer_als_der_mittlere_lauf` |
| Lokalsuche bei gleicher gelesener Arbeit | `test_lokalsuche_bei_gleicher_gelesener_arbeit`, `tests/test_data.py::test_aufwand_stichprobe_neu_gerechnet` |
| fehlende Urteile | `test_fehlende_urteile_kein_faktor` |
| LP-Schranke höchstens OPT bzw. Bezug | `tests/test_data.py::test_ladungen_zulaessig_und_durch_packung_als_optimal_belegt` |
| nachgebesserter Lauf nicht teurer; Paarfamilie endet im Optimum; Verdikt dazu | `tests/test_search.py::test_nachgebesserter_pivot_lauf_ist_nicht_teurer_als_der_lauf`, `tests/test_search.py::test_paarfamilie_nach_jedem_ersten_pivot_endet_das_nachbessern_im_optimum`, `tests/test_verdicts.py::test_nachbesser_verdikt_sagt_wenn_20_starts_nicht_entscheiden` |

Die Spalte „erwartet“ unter „Befunde und Korrekturen“ ist nicht getestet; die Vormessung liegt nicht im Repo. Die Tests vergleichen die Zellmittel auf die gedruckte Stellenzahl und die exakten Größen mit relativer Toleranz 1e-9. Die große Tabelle mit n = 40 und die Störungs- und gepflanzten Instanzen werden in der CI an einer Stichprobe neu gerechnet. `python tools/zpv_make_data.py --check` rechnet die Messungen aller fünf Abschnitte neu und vergleicht sie mit der Datei. Nicht neu gelöst werden dabei die eingefrorenen LP-Ladungen und die Packungen zu n = 16; sie werden in Brüchen geprüft. Die Werte nach dem Umnummerieren rechnet es mit neu gelösten LPs, sie hängen deshalb am Löser. Gespeicherte Einteilungen und Packungsbeweise prüft `tests/test_data.py`.

## Ehrliche Grenzen

* **Die Falle ist gebaut** und mit „alle in eine Gruppe“ oder einem Verschmelzen gelöst; auf den gemessenen Zufallsurteilen (n = 40, höchstens gleich viel gelesene Arbeit) ist die Lokalsuche als Verfahren besser. Gezeigt wird das Verhalten der Zusage, nicht ein Verfahren zum Einsatz.
* Satz 3 bei Fischer u. a. gilt für Verfahren, die als Gruppe **genau** die offene +-Nachbarschaft nehmen. LP-gestützte Verfahren bilden Gruppen anders (Ailon, Dissertation, Theorem 6.6: 5/2; hier nicht gezeigt).
* Gewichtete Urteile (Gewichte je Paar zusammen 1) haben mit dem Pivot auf den Mehrheitsurteilen nach Theorem 6.2 ebd. den Faktor 5; hier nicht gemessen.
* Keine Instanzen über n = 40. Der praktische Vorzug des Pivots (Tempo, Einfachheit auf großen Graphen) ist **nicht gezeigt**.
* Bei n = 40 mit Zufallsurteilen sind die Optima nicht bewiesen.
* Ob „Gier je Dreieck“ eine Zusage hat oder in der Literatur steht, wurde nicht gesucht. Die Aussagen zu ihr gelten für die gemessenen Instanzen.
* Die Rechenzeit auf Streamlit Cloud ist nicht gemessen.

## Quellen

| Aussage | Quelle | Wie gelesen |
|---|---|---|
| Theorem 6.1 (3 im Erwartungswert), 6.2 (gewichtet), 6.6 (LP-KwikCluster, 5/2); Teil II, Kapitel 7 (Hinweis auf die Derandomisierung durch van Zuylen; enges Beispiel, von Warren Schudy mitgeteilt) | N. Ailon: Studies in Algorithms, Dissertation, Princeton University, 2006, [PDF](https://www.cs.princeton.edu/techreports/2006/763.pdf). Teil II beruht auf der gemeinsamen Arbeit mit M. Charikar und A. Newman, in der Zeitschrift: Aggregating inconsistent information: ranking and clustering, Journal of the ACM 55(5), 2008 | Textauszug der genannten Stellen der Dissertation gelesen; die Nummern sind ihre, nicht die der Zeitschriftenfassung |
| Beweisgedanke: p_t/3 ist eine Packung schlechter Dreiecke | ebd., Beweis zu Theorem 6.1, der auf den zu Theorem 3.1 verweist | hier an Zufallsgraphen mit Brüchen nachgerechnet |
| Satz 3 mit Beweis (3 − 3/Paarzahl), Definition „PIVOT algorithm“, Algorithmus 4, Lemma 15 mit Beweis | N. Fischer, E. Kipouridis, J. Klausen, M. Thorup: A Faster Algorithm for Constrained Correlation Clustering, arXiv:2501.03154 | Textauszug der genannten Stellen gelesen |
| Satz 3.1 (Pivot mit dem kleinsten Quotienten aus Kosten und Budget), Satz 3.4 (deterministisches Verfahren mit Faktor 3: Budgets aus einem LP mit Dreiecksungleichungen, gepivotet auf dem daraus gerundeten Graphen) | A. van Zuylen, D. P. Williamson: Deterministic pivoting algorithms for constrained ranking and clustering problems, Mathematics of Operations Research (2009); [Preprint auf der Seite von Williamson](https://people.orie.cornell.edu/dpw/papers/pivoting.pdf) | Textauszug der genannten Stellen gelesen; die hier gerechnete Regel (Ladungs-LP, Pivot auf der Eingabe) steht in der Fassung von Fischer u. a. |

## Verwandte Demos

* Verwandtes Modell mit Beziehungsgewichten beider Vorzeichen und festen Tischgrößen: [Tischordnung](https://sebastianhanisch-tischordnung-demo.streamlit.app/).
* Offene Gruppenzahl über Modularität auf gewichteten Netzen: [Leiden](https://sebastianhanisch-leiden-demo.streamlit.app/).
* Das Rangfolge-Gegenstück (KwikSort derselben Arbeit von Ailon u. a. ordnet statt zu gruppieren); die wenigsten Beziehungen streichen: [Kreise auflösen](https://sebastianhanisch-kreise-aufloesen-demo.streamlit.app/).

Die übrigen Seiten dieser Reihe werden hier nur beim Namen genannt.

## Verifikation

- **282 Tests** (`pytest tests/`), lokal rund 65 bis 85 s mit zwei Prozessen (Richtwert).
- **Orakel** (`tests/test_oracle_zufallspivot.py`, `tests/orakel.py`, ohne Aufruf des Kerns): Verteilung gegen alle n! Reihenfolgen, Regeln gegen eine naive Fassung in Brüchen, Optimum gegen alle Einteilungen und eigene dynamische Programmierung, Beweisschritte der Zusagen, Formeln der Paarfamilie, gezogene Läufe bei n = 40 im Band von 5 Standardfehlern.
- **Einheiten** (`test_pivot.py`, `test_rules.py`, `test_search.py`, `test_scenario.py`): Handwerte an sechs Personen, Prüffunktionen, Zweig-Test der Regeln und Störungsarten.
- **Daten** (`test_data.py`): jedes Optimum mit Einteilung und zweitem Beweis, jede Ladung in Brüchen, Zeitgrenze des Lösers mit Ersatzlöser.
- **Verdikte** (`test_verdicts.py`): alle Reglerstellungen (Hauptansicht: 70 aus m′ und k, der Zusatz zum gezogenen Lauf an 200 Zufalls-Seeds je m′; Experiment 2: 130; Experiment 3: 2 400; Experiment 4: 420), dazu die nicht vorkommenden Zweige mit gesetzten Werten; jede Verdikt-Bedingung ist im Test neu gebildet.
- **Oberfläche** (`test_app.py`, `test_layout.py`, `test_presets.py`, `test_pdf.py`, `test_footer.py`) mit AppTest, dazu Laufzeit-Importe und das Nachladen der Hilfsmodule. **Nicht im Browser geprüft.**

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `zpv_constants.py` | Grenzen, Namen, Schwellen, Presets |
| `zpv_rng.py` | SplitMix64 (Kopie der Vorlage) |
| `zpv_scenario.py` | Instanzen: Paarfamilie, Zufallsurteile, gepflanzt, gestört |
| `zpv_pivot.py` | Pivot-Schritt, exakte Verteilung, Lauf, Prüffunktion |
| `zpv_rules.py` | Reihenfolgeregeln, schlechte Dreiecke, Prüfung von Ladung und Packung |
| `zpv_search.py` | Nachbessern (Lokalsuche) mit gezählter Arbeit |
| `zpv_data.py`, `zpv_data.json` | eingefrorene Optima, Ladungen, Zellen (Stand 2026-11-30) |
| `zpv_evaluation.py` | Kennzahlen und Verdikte als reine Funktionen |
| `zpv_format.py` | Zahlenformat mit Dezimalkomma |
| `zpv_visualization.py` | Plotly-Abbildungen |
| `zpv_pdf_export.py` | PDF-Blatt |
| `zpv_presets.py`, `zpv_layout.py` | Presets und Permalink, fester Kopf |
| `tools/zpv_make_data.py` | friert alle Messungen ein; `--check` rechnet neu und vergleicht |
| `tools/zpv_solvers.py` | LP, ILP, dynamische Programmierung, CP-SAT, Packungen (nur Werkzeug und Tests) |
| `tests/` | siehe Verifikation |

## Bewusst nicht enthalten

LP-Runden (5/2 und kleinere Faktoren), andere Rundungen, Dublettensuche oder ein anderes Vehikel, adaptive Gradregeln, eine Lokalsuche als eigenes Thema, die Häufigkeit einzelner Einteilungen, Mittel über Familien, ein Zeitvergleich in der App.

## Lokal ausführen

```bash
python -m venv venv
venv\Scripts\activate          # Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Gedacht für Python 3.14 in der Streamlit Cloud; die CI läuft mit 3.12.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
