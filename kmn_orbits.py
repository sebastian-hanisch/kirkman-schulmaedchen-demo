"""Drehen und Differenzenklassen für Punktmengen aus gleich großen Kreisen mit je m Punkten, dazu höchstens ein Fixpunkt; nur Standardbibliothek.

Punktnummern: Kreis k, Stelle x hat die Nummer k·m + x. Ein Fixpunkt hat die Nummer copies·m. Drehen um t verschiebt jede Stelle modulo m; der
Fixpunkt bleibt. Ein Paar von Punkten liegt beim Drehen genau in seiner Bahn; zwei Paare liegen in derselben Bahn, wenn sie dieselbe
**Differenzenklasse** haben:
* rein (beide im selben Kreis): Differenz bis aufs Vorzeichen,
* gemischt (zwei Kreise i < j): Differenz Stelle in j minus Stelle in i,
* Fixpunkt mit einem Punkt: der Kreis des Punktes."""

from __future__ import annotations

from itertools import combinations


def shift(p: int, t: int, m: int, copies: int) -> int:
    """Dreht den Punkt p um t Stellen auf seinem Kreis; der Fixpunkt (p >= copies·m) bleibt."""
    if p >= copies * m:
        return p
    return (p // m) * m + (p % m + t) % m


def shift_group(group, t: int, m: int, copies: int) -> tuple[int, ...]:
    return tuple(sorted(shift(p, t, m, copies) for p in group))


def orbit_key(a: int, b: int, m: int, copies: int) -> tuple:
    """Die Differenzenklasse des Paares {a, b}."""
    a, b = min(a, b), max(a, b)
    if b >= copies * m:
        return ("fix", a // m)
    i, x = divmod(a, m)
    j, y = divmod(b, m)
    if i == j:
        d = (y - x) % m
        return ("rein", i, min(d, m - d))
    return ("misch", i, j, (y - x) % m)


def all_keys(m: int, copies: int, center: bool) -> list[tuple]:
    """Alle Differenzenklassen in fester Reihenfolge: Fixpunkt, rein je Kreis, gemischt je Kreispaar."""
    keys = [("fix", i) for i in range(copies)] if center else []
    keys += [("rein", i, d) for i in range(copies) for d in range(1, m // 2 + 1)]
    keys += [("misch", i, j, d) for i, j in combinations(range(copies), 2) for d in range(m)]
    return keys


def orbit(a: int, b: int, m: int, copies: int) -> set[tuple[int, int]]:
    """Die Paare in der Bahn von {a, b} beim Drehen."""
    out = set()
    for t in range(m):
        x, y = shift(a, t, m, copies), shift(b, t, m, copies)
        out.add((min(x, y), max(x, y)))
    return out


def point_name(p: int, m: int, copies: int) -> str:
    """Lesbarer Name: Stelle und Kreisbuchstabe (0a, 3b, …), der Fixpunkt heißt Mitte (∞)."""
    if p >= copies * m:
        return "∞"
    return f"{p % m}{'abc'[p // m]}"
