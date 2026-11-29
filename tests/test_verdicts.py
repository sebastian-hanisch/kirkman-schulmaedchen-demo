"""Verdikte an handgesetzten Werten: jeder Zweig, jede Schwelle und jede Zahl im Text."""

import kmn_evaluation as ev
import kmn_exact as X

NB = " "


def test_zahlen_und_prozente():
    assert ev.num(2000000) == f"2{NB}000{NB}000" and ev.num(2.5) == "2,5" and ev.num(28.0) == "28"
    assert ev.num(1926.5) == f"1{NB}926,5"                                     # Tausenderabstand auch bei Kommazahlen
    assert ev.percent(0.6) == "60,0 %" and ev.plural(1, "a", "b") == "a" and ev.plural(2, "a", "b") == "b"


def test_fortschritt():
    assert ev.verdict_progress(15, 7, 7, 0) == ("success", "Nach 7 von 7 Runden ist jedes der 105 Paare genau einmal erreicht.")
    kind, text = ev.verdict_progress(9, 1, 4, 27)
    assert kind == "info" and "Noch 27 von 36 Paaren offen (nach 1 von 4 Runden)." == text


def test_drei_antworten():
    kind, text = ev.verdict_atmost("yes", 12, 4, "vollständige Suche", 5, None)
    assert kind == "success" and text.startswith("**Gibt es:** 4 Runden für 12 Personen") and "vollständige Suche)." in text
    kind, text = ev.verdict_atmost("yes", 18, 7, "Lokalsuche", None, 63)
    assert "Lokalsuche, 63 Schritte" in text
    assert "1 Runde für 6 Personen" in ev.verdict_atmost("yes", 6, 1, "vollständige Suche", 0, None)[1]
    kind, text = ev.verdict_atmost("no", 12, 5, "vollständige Suche", 43773, None)
    assert kind == "warning" and text == f"**Gibt es nicht:** 5 Runden für 12 Personen (vollständig durchsucht, 43{NB}773 gesetzte Runden)."
    assert "keine zweite Runde ist mit der ersten verträglich" in ev.verdict_atmost("no", 6, 2, "vollständige Suche", 0, None)[1]
    kind, text = ev.verdict_atmost("unknown", 18, 8, "Lokalsuche", None, 3000)
    assert kind == "info" and "In diesem Lauf nicht gefunden" in text and f"3{NB}000 Schritte" in text and "offen für diese Seite" in text
    assert "Laut Literatur gibt es 8 Runden" in text and "Miller" not in text
    assert "Literatur" not in ev.verdict_atmost("unknown", 18, 7, "Lokalsuche", None, 3000)[1]


def test_ohne_vorgabe():
    assert ev.verdict_open("exakt0", X.FOUND, 12, 100) == ("success", "Plan nach 12 Knoten.")
    assert ev.verdict_open("lokal", X.FOUND, 1, 100) == ("success", "Plan nach 1 Schritt.")
    assert ev.verdict_open("lokal", X.FOUND, 63, 100)[1] == "Plan nach 63 Schritten."
    assert ev.verdict_open("system", X.FOUND, 3, 10)[1].startswith("Plan im 3. gewürfelten System")
    assert ev.verdict_open("exakt0", X.OPEN, 5000, 5000) == ("info", f"Budget von 5{NB}000 Knoten erreicht: keine Antwort.")
    assert ev.verdict_open("lokal", X.OPEN, 500, 500, 6)[1] == "Budget von 500 Schritten erreicht: keine Antwort. Am wenigsten überzählige Begegnungen: 6."
    assert ev.verdict_open("system", X.OPEN, 8, 8)[1] == "In 8 gewürfelten Systemen zerfiel keines in Runden: keine Antwort."
    assert "1 gewürfelten System zerfiel" in ev.verdict_open("system", X.OPEN, 1, 1)[1]
    assert ev.verdict_open("exakt0", X.NONE, 100, 500)[0] == "warning"


def test_symmetriebrechung():
    kind, text = ev.verdict_symmetry(X.FOUND, 860, X.FOUND, 427)
    assert kind == "info" and "427 Knoten, Stufe 0: 860 Knoten" in text and "einzelner Lauf" in text
    assert "keine Antwort im selben Budget" in ev.verdict_symmetry(X.OPEN, 500, X.FOUND, 400)[1]
    for args in ((X.FOUND, 153, X.FOUND, 245), (X.FOUND, 100, X.FOUND, 100), (X.OPEN, 500, X.OPEN, 500), (X.FOUND, 100, X.OPEN, 500)):
        text = ev.verdict_symmetry(*args)[1]
        assert text.startswith("In diesem Lauf bringt Stufe 1 keinen erkennbaren Vorteil") and "einzelner Lauf, keine Regel" in text


def test_drehsymmetrie():
    kind, text = ev.verdict_structure(X.FOUND, 78, 1, "mit", 2000, "drei")
    assert kind == "success" and "Plan nach 78 Knoten in 1 Anlauf;" in text and "nur die Basisblöcke" in text
    assert "in 3 Anläufen" in ev.verdict_structure(X.FOUND, 5000, 3, "mit", 10000, "drei")[1]
    kind, text = ev.verdict_structure(X.NONE, 5025, 1, "mit", 10000, "drei")
    assert kind == "warning" and "„drei Kreise“ gibt es keinen Plan (vollständig durchsucht)" in text and "sagt das nichts" in text
    kind, text = ev.verdict_structure(X.OPEN, 2000, 1, "ohne", 2000, "drei")
    assert kind == "info" and "mit Neustarts probieren" in text
    assert f"in 5 Anläufen erreicht" in ev.verdict_structure(X.OPEN, 10000, 5, "mit", 10000, "zwei")[1]


def test_falsche_bauart():
    assert ev.verdict_trap(False, None, None) == ("warning", "**In dieser Bauart gibt es keinen Plan** (Zählargument). Den Plan gibt es trotzdem.")
    kind, text = ev.verdict_trap(True, X.NONE, 5025)
    assert kind == "warning" and f"vollständig durchsucht, 5{NB}025 Knoten" in text and "Den Plan gibt es trotzdem" in text
    kind, text = ev.verdict_trap(True, X.FOUND, 9)
    assert kind == "success" and "9 Knoten" in text and "nichts über die andere" in text
    assert ev.verdict_trap(True, X.OPEN, 5)[0] == "info"


def test_pools():
    kind, text = ev.verdict_pools(2, 1.0, 0.68, 0.0)
    assert kind == "success" and "Immer exakt" in text and "nicht das RT-PCR-Verfahren" in text
    kind, text = ev.verdict_pools(3, 0.6, 0.302, 9 / 19)
    assert kind == "info" and text.startswith("60,0 % der Positivmengen exakt erkannt.")
    assert "30,2 %: Der hier benutzte Rundenplan ist besser." in text and "(0,47)" in text and "nicht das RT-PCR-Verfahren" in text
    assert "in jeder Matrix dieser Größe dieselbe" in text
    assert "kein Vorteil" in ev.verdict_pools(3, 0.3, 0.3, 1.0)[1]
    assert "Vergleich mit zufälligen Matrizen fehlt" in ev.verdict_pools(3, 0.3, None, 1.0)[1]


def _row(v, exact=0, local=0, system=0, cp_found=0, cp_runs=9):
    return {"v": v, "exact_found": exact, "local_found": local, "system_found": system, "cp_found": cp_found, "cp_runs": cp_runs}


def test_kernfrage():
    rows = [_row(9, exact=5, cp_runs=None), _row(15, local=1, cp_found=9), _row(21)]
    kind, text = ev.verdict_core(rows, (9, 75, 12, 12))
    assert kind == "success"
    assert "bei 9 und 15 Personen Pläne, bei 21 in keinem gemessenen Lauf." in text
    assert "CP-SAT ohne Gruppe (Läufe mit Plan): 15: 9 von 9; 21: 0 von 9." in text
    assert "für 12 von 12 Größen v ≡ 3 (mod 6) von 9 bis 75" in text
    assert ev.verdict_core(rows, (9, 75, 11, 12))[0] == "info"
    kind, text = ev.verdict_core([_row(9, system=3)], (9, 9, 1, 1))
    assert kind == "info" and "in keinem gemessenen Lauf" not in text


def test_aufzaehlung_in_worten():
    assert ev.enumeration([9]) == "9" and ev.enumeration([9, 15]) == "9 und 15" and ev.enumeration([9, 15, 21]) == "9, 15 und 21"
