"""Formel für v = 3^d (Stufe 4): die Geraden des affinen Raums AG(d, 3), nach ihrer Richtung in Runden sortiert. Nur Standardbibliothek.

Punkte sind die Vektoren in {0, 1, 2}^d. Eine Gerade ist {p, p + r, p + 2r} (modulo 3) mit einer Richtung r ≠ 0; r und 2r geben dieselben Geraden, deshalb
zählt nur die Richtung, deren erster Eintrag ungleich 0 eine 1 ist. Die Geraden einer Richtung zerlegen alle Punkte (eine Runde), und durch je zwei
Punkte geht genau eine Gerade."""

from __future__ import annotations

from itertools import product

import kmn_check as CH


def directions(d: int) -> list[tuple[int, ...]]:
    return [r for r in product(range(3), repeat=d) if any(r) and next(x for x in r if x) == 1]


def line(point, direction) -> list[tuple[int, ...]]:
    return [tuple((a + t * b) % 3 for a, b in zip(point, direction)) for t in range(3)]


def rounds(d: int) -> list[list[tuple[int, ...]]]:
    """(3^d - 1)/2 Runden für 3^d Personen; Person = Nummer des Vektors zur Basis 3."""
    points = list(product(range(3), repeat=d))
    number = {p: i for i, p in enumerate(points)}
    plan = []
    for r in directions(d):
        seen, rnd = set(), []
        for p in points:
            group = tuple(sorted(number[q] for q in line(p, r)))
            if group not in seen:
                seen.add(group)
                rnd.append(group)
        plan.append(rnd)
    if not CH.is_valid(3 ** d, plan, exact=True):
        raise ValueError("die Geraden ergeben keinen Plan")
    return plan


def dimension_of(v: int):
    """d mit v = 3^d (d >= 1), sonst None."""
    d, power = 0, 1
    while power < v:
        power *= 3
        d += 1
    return d if power == v and d >= 1 else None
