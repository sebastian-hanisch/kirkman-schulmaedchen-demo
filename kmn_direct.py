"""Ohne Vorgabe: alle Runden direkt als exakte Überdeckung suchen. Nur Standardbibliothek.

Option = (Runde d, Dreiergruppe). Items: (Runde, Person) und jedes Paar, alle genau einmal (nur für v ≡ 3 mod 6).
Stufe 0: alle Optionen. Stufe 1 (Symmetriebrechung ohne Lösungsverlust): In Runde d (ab 0) sitzt Person 0 mit 2d+1 und 2d+2. Das verliert nichts, weil
man in jedem Plan die Runden beliebig ordnen und die übrigen Personen so umbenennen kann."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import kmn_check as CH
import kmn_exact as X


@dataclass(frozen=True)
class Direct:
    v: int
    break_symmetry: bool
    n_items: int
    masks: tuple[int, ...]
    options: tuple[tuple[int, tuple[int, int, int]], ...]    # (Runde, Gruppe)


def build(v: int, break_symmetry: bool) -> Direct:
    if v % 6 != 3:
        raise ValueError("„Genau einmal“ geht nur für v ≡ 3 (mod 6)")
    rounds = (v - 1) // 2
    pair_index = {pq: rounds * v + i for i, pq in enumerate(combinations(range(v), 2))}
    masks, options = [], []
    for d in range(rounds):
        fixed = (0, 2 * d + 1, 2 * d + 2)
        for group in combinations(range(v), 3):
            if break_symmetry and group != fixed and (group[0] == 0 or fixed[1] in group or fixed[2] in group):
                continue
            mask = 0
            for p in group:
                mask |= 1 << (d * v + p)
            for pq in combinations(group, 2):
                mask |= 1 << pair_index[pq]
            masks.append(mask)
            options.append((d, group))
    return Direct(v, break_symmetry, rounds * v + len(pair_index), tuple(masks), tuple(options))


def plan_from(direct: Direct, chosen) -> list[list[tuple[int, int, int]]]:
    plan = [[] for _ in range((direct.v - 1) // 2)]
    for i in chosen:
        d, group = direct.options[i]
        plan[d].append(group)
    return [sorted(rnd) for rnd in plan]


@dataclass(frozen=True)
class DirectResult:
    status: str
    nodes: int
    plan: list | None


def solve(direct: Direct, budget=None, order_seed=None) -> DirectResult:
    res = X.solve(direct.n_items, direct.masks, budget=budget, max_solutions=1, order_seed=order_seed)
    if res.status != X.FOUND:
        return DirectResult(res.status, res.nodes, None)
    plan = plan_from(direct, res.solutions[0])
    if not CH.is_valid(direct.v, plan, exact=True):
        raise ValueError("gefundener Plan verletzt die Definition")
    return DirectResult(X.FOUND, res.nodes, plan)
