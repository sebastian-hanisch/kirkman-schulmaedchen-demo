"""„Erst das System, dann die Runden“: Steiner-Tripelsysteme mit Stinsons Hill-Climbing würfeln, alle Parallelklassen aufzählen, die Blöcke in
Parallelklassen zerlegen. Nur Standardbibliothek, Zufall: SplitMix64.

Ein Steiner-Tripelsystem STS(v) ist eine Menge von Dreiergruppen, in der jedes Paar genau einmal vorkommt; zerfällt sie in Runden, ist es ein
Kirkman-Tripelsystem. Stinsons Verfahren: Solange Paare offen sind, wähle eine Person x mit offenem Paar und zwei offene Partner y, z; füge {x, y, z}
hinzu und entferne die Gruppe, die {y, z} schon enthält (falls es eine gibt). Seine Verteilung ist nicht gleichverteilt, und für manche v kann es mit
positiver Wahrscheinlichkeit nie fertig werden (Heinlein und Östergård, arXiv:2208.12057); deshalb gibt es eine Schrittgrenze."""

from __future__ import annotations

from itertools import combinations

import kmn_check as CH
import kmn_exact as X

STEP_LIMIT = 200_000


def stinson(v: int, rng, step_limit: int = STEP_LIMIT):
    """Die Gruppen eines STS(v) (v ≡ 1 oder 3 mod 6) als sortierte Liste, oder None an der Schrittgrenze."""
    if v % 6 not in (1, 3):
        raise ValueError("STS(v) gibt es nur für v ≡ 1 oder 3 (mod 6)")
    pair_block: dict[frozenset, tuple] = {}
    blocks: set[tuple] = set()
    degree = [0] * v
    target = v * (v - 1) // 6
    steps = 0
    while len(blocks) < target:
        steps += 1
        if steps > step_limit:
            return None
        open_points = [x for x in range(v) if degree[x] < (v - 1) // 2]
        x = open_points[rng.below(len(open_points))]
        partners = [y for y in range(v) if y != x and frozenset((x, y)) not in pair_block]
        i = rng.below(len(partners))
        j = rng.below(len(partners) - 1)
        j += j >= i
        y, z = partners[i], partners[j]
        old = pair_block.get(frozenset((y, z)))
        if old is not None:
            blocks.remove(old)
            for pq in combinations(old, 2):
                del pair_block[frozenset(pq)]
            for p in old:
                degree[p] -= 1
        new = tuple(sorted((x, y, z)))
        blocks.add(new)
        for pq in combinations(new, 2):
            pair_block[frozenset(pq)] = new
        for p in new:
            degree[p] += 1
    return sorted(blocks)


def parallel_classes(v: int, blocks) -> list[tuple[int, ...]]:
    """Alle Parallelklassen (Nummern der Gruppen), jede genau einmal; erweitert wird immer an der kleinsten freien Person."""
    by_point = [[] for _ in range(v)]
    for k, block in enumerate(blocks):
        mask = sum(1 << p for p in block)
        for p in block:
            by_point[p].append((k, mask))
    found, chosen = [], []
    full = (1 << v) - 1

    def extend(used: int) -> None:
        if used == full:
            found.append(tuple(chosen))
            return
        p = (~used & (used + 1)).bit_length() - 1
        for k, mask in by_point[p]:
            if not mask & used:
                chosen.append(k)
                extend(used | mask)
                chosen.pop()

    extend(0)
    return found


def resolve(v: int, blocks, classes, budget=None):
    """Zerlegt die Gruppen in Parallelklassen (exakte Überdeckung). Rückgabe (Status, Plan oder None)."""
    if len(classes) < (v - 1) // 2:
        return X.NONE, None
    res = X.solve(len(blocks), [sum(1 << k for k in c) for c in classes], budget=budget)
    if res.status != X.FOUND:
        return res.status, None
    plan = [sorted(blocks[k] for k in classes[c]) for c in res.solutions[0]]
    if not CH.is_valid(v, plan, exact=True):
        raise ValueError("zerlegter Plan verletzt die Definition")
    return X.FOUND, plan
