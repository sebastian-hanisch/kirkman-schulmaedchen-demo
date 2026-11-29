"""Exakte Überdeckung (Algorithmus X nach Knuth) mit Bitmasken, mit Knotenbudget; nur Standardbibliothek.

Kopie von ogq_exact.py aus der Demo orthogonale-quadrate-demo; geändert sind nur diese Kopfzeile und der Import des Zufallsgenerators. Ein Test vergleicht
den Rest mit der Quelle, wenn sie neben diesem Repository liegt (tests/test_kopie.py).

Regeln, jede als eigene Funktion: `item_columns`, `option_conflicts`, `choose_item` (das offene Item mit den wenigsten freien Optionen, bei Gleichstand
das kleinste). Zähleinheit: ein **Knoten** ist eine gesetzte Option, auch wenn sie später zurückgenommen wird. Das Budget zählt Knoten, nie Sekunden."""

from __future__ import annotations

from dataclasses import dataclass

from kmn_rng import SplitMix64

FOUND = "found"      # mindestens eine Lösung
NONE = "none"        # vollständig durchsucht, keine Lösung
OPEN = "open"        # Budget erreicht, keine Lösung gefunden: nichts entschieden


@dataclass(frozen=True)
class ExactResult:
    status: str
    nodes: int
    solutions: tuple[tuple[int, ...], ...]   # je Lösung die Nummern der Optionen (Zählung wie in der Eingabe)
    complete: bool                           # True: die Suche ist vollständig zu Ende gelaufen (alle Lösungen aufgezählt)


def option_order(n_options: int, order_seed) -> list[int]:
    """Reihenfolge der Optionen: ohne Seed wie in der Eingabe, mit Seed gemischt (SplitMix64)."""
    order = list(range(n_options))
    if order_seed is not None:
        SplitMix64(order_seed).shuffle(order)
    return order


def item_columns(n_items: int, options) -> list[int]:
    """Je Item die Bitmaske der Optionen, die es enthalten."""
    columns = [0] * n_items
    for i, mask in enumerate(options):
        rest = mask
        while rest:
            low = rest & -rest
            columns[low.bit_length() - 1] |= 1 << i
            rest ^= low
    return columns


def option_conflicts(mask: int, columns) -> int:
    """Bitmaske aller Optionen, die mit einer Option der Itemmaske `mask` mindestens ein Item teilen (die Option selbst eingeschlossen)."""
    conflicts = 0
    while mask:
        low = mask & -mask
        conflicts |= columns[low.bit_length() - 1]
        mask ^= low
    return conflicts


def choose_item(open_items: int, free_options: int, columns) -> tuple[int, int]:
    """Das offene Item mit den wenigsten freien Optionen (Gleichstand: kleinste Nummer) und seine Zahl freier Optionen.
    Bei höchstens einer Option wird sofort abgebrochen: weniger geht nicht sinnvoll weiter."""
    best, best_count = -1, None
    rest = open_items
    while rest:
        low = rest & -rest
        item = low.bit_length() - 1
        count = (columns[item] & free_options).bit_count()
        if best_count is None or count < best_count:
            best, best_count = item, count
            if count <= 1:
                break
        rest ^= low
    return best, best_count


def solve(n_items: int, options, budget=None, max_solutions=1, order_seed=None) -> ExactResult:
    """Algorithmus X. `max_solutions=None` zählt alle Lösungen auf. `budget` begrenzt die Knoten (None = unbegrenzt)."""
    order = option_order(len(options), order_seed)
    masks = [options[i] for i in order]
    columns = item_columns(n_items, masks)
    cache: dict[int, int] = {}
    solutions: list[tuple[int, ...]] = []
    choice: list[int] = []
    nodes = 0
    aborted = False      # Budget erreicht
    stopped = False      # genug Lösungen gefunden

    def search(free: int, open_items: int) -> bool:
        """True = Suche beenden (Budget oder genug Lösungen)."""
        nonlocal nodes, aborted, stopped
        if not open_items:
            solutions.append(tuple(order[i] for i in choice))
            if max_solutions is not None and len(solutions) >= max_solutions:
                stopped = True
                return True
            return False
        item, count = choose_item(open_items, free, columns)
        if count == 0:
            return False
        candidates = columns[item] & free
        while candidates:
            low = candidates & -candidates
            candidates ^= low
            if budget is not None and nodes >= budget:
                aborted = True
                return True
            nodes += 1
            i = low.bit_length() - 1
            if i not in cache:
                cache[i] = option_conflicts(masks[i], columns)
            choice.append(i)
            stop = search(free & ~cache[i], open_items & ~masks[i])
            choice.pop()
            if stop:
                return True
        return False

    search((1 << len(masks)) - 1, (1 << n_items) - 1)
    status = FOUND if solutions else (OPEN if aborted else NONE)
    return ExactResult(status, nodes, tuple(solutions), not aborted and not stopped)


def check_cover(n_items: int, options, chosen) -> bool:
    """Unabhängiger Prüfer: die gewählten Optionen überdecken jedes Item genau einmal."""
    seen = [0] * n_items
    for i in chosen:
        for item in range(n_items):
            seen[item] += (options[i] >> item) & 1
    return all(s == 1 for s in seen)
