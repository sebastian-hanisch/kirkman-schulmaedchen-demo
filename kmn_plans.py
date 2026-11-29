"""Fertige Rundenpläne für 9, 15 und 21 Personen, von Hand nachrechenbar. Nur Standardbibliothek.

9: das 3×3-Gitter (Zeilen, Spalten, die beiden Diagonalrichtungen modulo 3).
15: zwei Kreise zu sieben (a, b) und eine Mitte; die Basisrunde wird Runde für Runde um eine Stelle weitergedreht.
21: drei Kreise zu sieben (a, b, c); eine Basisrunde, siebenmal gedreht, dazu drei feste Runden aus je sieben Drehungen eines Blocks."""

from __future__ import annotations

import kmn_check as CH
import kmn_structure as S

GRID9 = (
    ((0, 1, 2), (3, 4, 5), (6, 7, 8)),
    ((0, 3, 6), (1, 4, 7), (2, 5, 8)),
    ((0, 4, 8), (1, 5, 6), (2, 3, 7)),
    ((0, 5, 7), (1, 3, 8), (2, 4, 6)),
)

# 15 = zwei Kreise (a: 0 bis 6, b: 7 bis 13) und die Mitte (14)
BASE15 = ((0, 7, 14), (1, 2, 4), (3, 11, 13), (5, 9, 10), (6, 8, 12))
# 21 = drei Kreise (a: 0 bis 6, b: 7 bis 13, c: 14 bis 20)
BASE21 = ((0, 1, 3), (2, 8, 9), (4, 7, 12), (10, 13, 14), (11, 18, 20), (5, 16, 17), (6, 15, 19))
FIXED21 = ((0, 11, 14), (0, 9, 15), (0, 12, 17))

# Je Größe: (Bauart, m, Kreise, Basisrunde, feste Blöcke); 9 ist das Gitter ohne Drehen.
ROTATION = {15: (S.TWO, 7, 2, BASE15, ()), 21: (S.THREE, 7, 3, BASE21, FIXED21)}
SIZES = (9, 15, 21)


def ready_plan(v: int) -> list[list[tuple[int, int, int]]]:
    if v == 9:
        plan = [list(r) for r in GRID9]
    else:
        _, m, copies, base, fixed = ROTATION[v]
        plan = [sorted(r) for r in S.develop(m, copies, base, fixed)]
    if len(plan) != (v - 1) // 2 or not CH.is_valid(v, plan, exact=True):
        raise ValueError(f"fertiger Plan für {v} verletzt die Definition")
    return plan
