"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird: neun Personen als 3×3-Gitter."""

import sys
from itertools import product
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

POINTS = list(product(range(3), repeat=2))                      # (Zeile, Spalte); Person = 3·Zeile + Spalte
ROWS = [tuple(3 * r + c for c in range(3)) for r in range(3)]
COLS = [tuple(3 * r + c for r in range(3)) for c in range(3)]
DIAG1 = [tuple(3 * r + c for r, c in POINTS if (c - r) % 3 == k) for k in range(3)]
DIAG2 = [tuple(3 * r + c for r, c in POINTS if (c + r) % 3 == k) for k in range(3)]
KTS9 = [ROWS, COLS, DIAG1, DIAG2]


@pytest.fixture
def grid():
    return [list(r) for r in KTS9]
