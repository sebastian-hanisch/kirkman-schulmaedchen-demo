"""Prüfer für Rundenpläne mit Dreiergruppen, nur nach der Definition. Jede angezeigte und jede gespeicherte Lösung läuft hier durch.

Ein Plan ist eine Liste von Runden, jede Runde eine Liste von Dreiergruppen über den Personen 0 bis v-1. Jede Runde muss alle v Personen genau einmal
enthalten. „Genau einmal“: Jedes der v(v-1)/2 Paare sitzt in genau einer Gruppe zusammen. „Höchstens einmal“: kein Paar zweimal."""

from __future__ import annotations

from itertools import combinations


def meetings(v: int, plan) -> list[list[int]]:
    """Symmetrische Matrix: wie oft je zwei Personen zusammen in einer Gruppe waren."""
    table = [[0] * v for _ in range(v)]
    for rnd in plan:
        for group in rnd:
            for a, b in combinations(group, 2):
                table[a][b] += 1
                table[b][a] += 1
    return table


def check_rounds(v: int, plan, exact: bool) -> list[str]:
    """Verletzungen in Worten; leere Liste = in Ordnung."""
    problems = []
    for index, rnd in enumerate(plan):
        if any(len(g) != 3 for g in rnd):
            problems.append(f"Runde {index + 1}: eine Gruppe hat nicht drei Personen.")
        if sorted(p for g in rnd for p in g) != list(range(v)):
            problems.append(f"Runde {index + 1}: nicht jede Person genau einmal.")
    if problems:
        return problems
    table = meetings(v, plan)
    twice = sum(1 for a, b in combinations(range(v), 2) if table[a][b] > 1)
    missing = sum(1 for a, b in combinations(range(v), 2) if table[a][b] == 0)
    if twice:
        problems.append(f"{twice} Paare treffen sich mehr als einmal.")
    if exact and missing:
        problems.append(f"{missing} Paare treffen sich nie.")
    return problems


def is_valid(v: int, plan, exact: bool) -> bool:
    return not check_rounds(v, plan, exact)


def open_pairs(v: int, plan) -> int:
    """Zahl der Paare, die sich noch nicht getroffen haben."""
    table = meetings(v, plan)
    return sum(1 for a, b in combinations(range(v), 2) if table[a][b] == 0)


def counting_bound(v: int) -> int:
    """Obergrenze der Rundenzahl, wenn kein Paar zweimal vorkommen darf: jede Person trifft je Runde zwei neue."""
    return (v - 1) // 2


def exact_possible_by_counting(v: int) -> bool:
    """„Genau einmal“ braucht v durch 3 teilbar (Gruppen) und (v-1)/2 ganz (Runden): also v ≡ 3 (mod 6)."""
    return v % 6 == 3
