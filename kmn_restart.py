"""Neustarts: dasselbe Knotenbudget in viele Anläufe mit gemischter Optionsfolge teilen. Nur Standardbibliothek.

Anlauf a (0, 1, …) mischt die Optionen mit dem Seed base_seed·1000 + a. Ein Anlauf, der vollständig leer endet, beweist „leer“ für die ganze Aufgabe
(die Mischung ändert nur die Reihenfolge). Gezählt werden die Knoten aller Anläufe zusammen."""

from __future__ import annotations

from dataclasses import dataclass

import kmn_exact as X


@dataclass(frozen=True)
class RestartResult:
    status: str                      # found / none / open
    nodes: int                       # Knoten aller Anläufe
    attempts: tuple[int, ...]        # Knoten je Anlauf
    solution: X.ExactResult | None


def attempt_seed(base_seed: int, attempt: int) -> int:
    return base_seed * 1000 + attempt


def run(n_items: int, masks, per_attempt: int, max_attempts: int, base_seed: int) -> RestartResult:
    spent = []
    for attempt in range(max_attempts):
        res = X.solve(n_items, masks, budget=per_attempt, order_seed=attempt_seed(base_seed, attempt))
        spent.append(res.nodes)
        if res.status == X.FOUND:
            return RestartResult(X.FOUND, sum(spent), tuple(spent), res)
        if res.status == X.NONE:
            return RestartResult(X.NONE, sum(spent), tuple(spent), res)
    return RestartResult(X.OPEN, sum(spent), tuple(spent), None)
