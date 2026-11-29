"""Die vorgegebene Drehsymmetrie (Stufe 2 der Leiter) in zwei Bauarten, als exakte Überdeckung; nur Standardbibliothek.

* **Drei Kreise** (v = 3m mit m ungerade, also v ≡ 3 mod 6): Punkte auf drei Kreisen zu je m. Gesucht werden eine Basisrunde (m Gruppen), die m-mal um
  je eine Stelle weitergedreht wird, und (m-1)/2 feste Runden. Eine feste Runde besteht aus den m Drehungen eines Blocks mit je einem Punkt auf jedem
  Kreis (er enthält den Punkt 0 des ersten Kreises).
* **Zwei Kreise und Mitte** (v = 2m + 1 mit m ungerade; weil 3 die Zahl v teilen muss, ist v ≡ 3 mod 12): zwei Kreise zu je m Punkten und ein Fixpunkt in der Mitte; eine Basisrunde,
  m-mal gedreht.

Bedingung jeweils: Die Basisrunde enthält jeden Punkt genau einmal, und jede Differenzenklasse (siehe kmn_orbits) kommt in genau einem Basisblock
genau einmal vor. Dann trifft sich in den entstehenden Runden jedes Paar genau einmal. Findet die Suche nichts, heißt das nur: **in dieser Bauart**
gibt es keinen Plan. Es sagt nichts darüber, ob es den Plan überhaupt gibt."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import kmn_check as CH
import kmn_exact as X
import kmn_orbits as O

THREE = "drei"
TWO = "zwei"
KIND_NAMES = {THREE: "drei Kreise", TWO: "zwei Kreise und Mitte"}


@dataclass(frozen=True)
class Structure:
    v: int
    kind: str
    m: int
    copies: int
    n_items: int
    masks: tuple[int, ...]
    options: tuple[tuple[str, tuple[int, int, int]], ...]     # ("basis" | "fest", Block)


def definable(v: int, kind: str):
    """None, wenn die Bauart für v definiert ist, sonst der Grund in Worten."""
    if kind == THREE:
        if v % 3 or (v // 3) % 2 == 0:
            return "„Drei Kreise“ braucht v = 3·m mit ungeradem m."
        return None
    if v % 2 == 0 or ((v - 1) // 2) % 2 == 0:
        m = (v - 1) // 2
        return (f"„Zwei Kreise und Mitte“ braucht ungerades m = (v − 1)/2; hier ist m = {m}. Zählargument: Der Block mit der reinen Differenz m/2 "
                f"trifft beim Drehen jedes Paar mit diesem Abstand zweimal.")
    return None


def build(v: int, kind: str) -> Structure:
    """Alle möglichen Basisblöcke mit ihren Items; ValueError, wenn die Bauart für v nicht definiert ist."""
    reason = definable(v, kind)
    if reason:
        raise ValueError(reason)
    copies = 3 if kind == THREE else 2
    m = v // 3 if kind == THREE else (v - 1) // 2
    items = {("p", p): p for p in range(v)}
    for key in O.all_keys(m, copies, center=kind == TWO):
        items[key] = len(items)
    masks, options = [], []
    for block in combinations(range(v), 3):
        keys = [O.orbit_key(a, b, m, copies) for a, b in combinations(block, 2)]
        if len(set(keys)) < 3:
            continue
        mask = 0
        for p in block:
            mask |= 1 << items["p", p]
        for key in keys:
            mask |= 1 << items[key]
        masks.append(mask)
        options.append(("basis", block))
    if kind == THREE:
        for x in range(m):
            for y in range(m):
                block = (0, m + x, 2 * m + y)
                mask = 0
                for a, b in combinations(block, 2):
                    mask |= 1 << items[O.orbit_key(a, b, m, copies)]
                masks.append(mask)
                options.append(("fest", block))
    return Structure(v, kind, m, copies, len(items), tuple(masks), tuple(options))


def develop(m: int, copies: int, base_round, fixed_blocks=()) -> list[list[tuple[int, ...]]]:
    """Aus Basisrunde und festen Blöcken die Runden: m Drehungen der Basisrunde, dann je fester Block eine Runde aus seinen m Drehungen."""
    plan = [[O.shift_group(g, t, m, copies) for g in base_round] for t in range(m)]
    plan += [[O.shift_group(g, t, m, copies) for t in range(m)] for g in fixed_blocks]
    return plan


@dataclass(frozen=True)
class StructureResult:
    status: str                                        # found / none / open
    nodes: int
    base_round: tuple[tuple[int, int, int], ...] | None
    fixed_blocks: tuple[tuple[int, int, int], ...] | None
    plan: list | None


def interpret(s: Structure, res: X.ExactResult) -> StructureResult:
    """Aus dem Ergebnis der exakten Überdeckung den entwickelten und geprüften Plan."""
    if res.status != X.FOUND:
        return StructureResult(res.status, res.nodes, None, None, None)
    chosen = [s.options[i] for i in res.solutions[0]]
    base = tuple(sorted(block for kind, block in chosen if kind == "basis"))
    fixed = tuple(sorted(block for kind, block in chosen if kind == "fest"))
    plan = develop(s.m, s.copies, base, fixed)
    if len(plan) != (s.v - 1) // 2 or not CH.is_valid(s.v, plan, exact=True):
        raise ValueError("entwickelter Plan verletzt die Definition")
    return StructureResult(X.FOUND, res.nodes, base, fixed, plan)


def solve(s: Structure, budget=None, order_seed=None) -> StructureResult:
    return interpret(s, X.solve(s.n_items, s.masks, budget=budget, max_solutions=1, order_seed=order_seed))


def block_text(block, s_m: int, copies: int) -> str:
    return "{" + ", ".join(O.point_name(p, s_m, copies) for p in block) + "}"
