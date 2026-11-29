"""„Höchstens einmal“ vollständig, für kleine v (6, 9, 12): Wie viele Runden gehen, ohne dass sich ein Paar zweimal trifft? Nur Standardbibliothek.

Gesucht wird in den ausgeschriebenen Runden: Zwei Runden sind verträglich, wenn sie kein Paar teilen. Ohne Verlust ist Runde 1 fest (die erste in der
Aufzählung; alle anderen Wahlen sind Umbenennungen) und die übrigen Runden werden in aufsteigender Nummer gewählt. Zähleinheit: **gesetzte Runden**.
Ein „nein“ ist hier eine vollständige Rechnerprüfung."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations

import kmn_check as CH

MAX_V = 12


@lru_cache(maxsize=None)
def all_rounds(v: int) -> tuple:
    """Jede Einteilung von v Personen (v durch 3 teilbar) in Dreiergruppen, genau einmal."""
    def split(rest):
        if not rest:
            yield []
            return
        a = rest[0]
        for b, c in combinations(rest[1:], 2):
            others = [x for x in rest if x not in (a, b, c)]
            for tail in split(others):
                yield [(a, b, c)] + tail
    return tuple(tuple(r) for r in split(list(range(v))))


def pair_mask(rnd, index) -> int:
    mask = 0
    for group in rnd:
        for pq in combinations(group, 2):
            mask |= 1 << index[pq]
    return mask


@dataclass(frozen=True)
class AtMostResult:
    v: int
    rounds_wanted: int
    exists: bool
    plan: list | None
    nodes: int                 # gesetzte Runden
    n_rounds: int              # alle Runden
    compatible_first: int      # mit Runde 1 verträgliche Runden


def search(v: int, w: int) -> AtMostResult:
    """Vollständig: Gibt es w Runden ohne doppeltes Paar? (v <= 12)."""
    if v % 3 or v > MAX_V:
        raise ValueError("nur für v durch 3 teilbar und v <= 12")
    index = {pq: i for i, pq in enumerate(combinations(range(v), 2))}
    rounds = all_rounds(v)
    masks = [pair_mask(r, index) for r in rounds]
    candidates = [i for i in range(len(rounds)) if not masks[i] & masks[0]]
    if w <= 1:
        return AtMostResult(v, w, True, [list(rounds[0])] if w == 1 else [], 0, len(rounds), len(candidates))
    compatible = []
    for a, i in enumerate(candidates):
        bits = 0
        for b in range(a + 1, len(candidates)):
            if not masks[i] & masks[candidates[b]]:
                bits |= 1 << b
        compatible.append(bits)
    chosen: list[int] = []
    nodes = 0

    def extend(pool: int, need: int) -> bool:
        nonlocal nodes
        if need == 0:
            return True
        while pool and pool.bit_count() >= need:
            low = pool & -pool
            b = low.bit_length() - 1
            pool ^= low
            nodes += 1
            chosen.append(candidates[b])
            if extend(pool & compatible[b], need - 1):
                return True
            chosen.pop()
        return False

    ok = extend((1 << len(candidates)) - 1, w - 1)
    plan = None
    if ok:
        plan = [list(rounds[0])] + [list(rounds[i]) for i in chosen]
        if not CH.is_valid(v, plan, exact=False):
            raise ValueError("gefundener Plan verletzt die Definition")
    return AtMostResult(v, w, ok, plan, nodes, len(rounds), len(candidates))


def max_rounds(v: int) -> int:
    """Größte Rundenzahl ohne doppeltes Paar (vollständig, v <= 12)."""
    w = 1
    while w < CH.counting_bound(v) and search(v, w + 1).exists:
        w += 1
    return w
