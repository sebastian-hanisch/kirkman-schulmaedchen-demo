"""Lokalsuche ohne Vorgabe (eigene Fassung, Gegner für „höchstens einmal“ und „genau einmal“); nur Standardbibliothek, Zufall: SplitMix64.

Zustand: w Runden, jede eine Einteilung in v/3 Gruppen. Kosten: Zahl überzähliger Begegnungen (jedes Treffen eines Paares nach dem ersten).
Ein Zug tauscht in einer Runde zwei Personen aus verschiedenen Gruppen; nur Züge mit mindestens einer Person aus einem Konflikt. Tabu: Eine getauschte
Person darf in dieser Runde einige Schritte lang nicht wieder bewegt werden, außer der Zug erreicht eine neue beste Zahl. Nach `RESTART_AFTER` Schritten
ohne Verbesserung wird neu gewürfelt. Zähleinheit: **Schritte** (ausgeführte Tausche). Verfahren aus der Literatur sind nicht nachgebaut."""

from __future__ import annotations

from dataclasses import dataclass
import kmn_check as CH
from kmn_rng import SplitMix64

RESTART_AFTER = 20_000


def random_rounds(v: int, w: int, rng) -> list[list[list[int]]]:
    plan = []
    for _ in range(w):
        people = list(range(v))
        rng.shuffle(people)
        plan.append([people[3 * i:3 * i + 3] for i in range(v // 3)])
    return plan


def meeting_table(v: int, plan) -> list[list[int]]:
    return CH.meetings(v, plan)


def conflicts(table) -> int:
    """Überzählige Begegnungen: Summe über alle Paare von max(0, Treffen - 1)."""
    v = len(table)
    return sum(max(0, table[a][b] - 1) for a in range(v) for b in range(a + 1, v))


def others(group, x: int) -> tuple[int, int]:
    """Die beiden anderen Personen einer Dreiergruppe."""
    first, second, third = group
    if x == first:
        return second, third
    if x == second:
        return first, third
    return first, second


def swap_delta(table, group_i, group_j, p: int, q: int) -> int:
    """Änderung der Kosten, wenn in einer Runde p (aus Gruppe i) und q (aus Gruppe j) die Plätze tauschen, i != j."""
    row_p, row_q = table[p], table[q]
    a, b = others(group_j, q)
    c, e = others(group_i, p)
    gained = (row_p[a] > 0) + (row_p[b] > 0) + (row_q[c] > 0) + (row_q[e] > 0)
    lost = (row_p[c] > 1) + (row_p[e] > 1) + (row_q[a] > 1) + (row_q[b] > 1)
    return gained - lost


def apply_swap(table, rnd, i: int, j: int, p: int, q: int) -> None:
    """Führt den Tausch aus und hält die Treffentabelle aktuell."""
    for x, source, target, other in ((p, i, j, q), (q, j, i, p)):
        for y in rnd[source]:
            if y != x:
                table[x][y] -= 1
                table[y][x] -= 1
        for y in rnd[target]:
            if y != other:
                table[x][y] += 1
                table[y][x] += 1
    rnd[i][rnd[i].index(p)] = q
    rnd[j][rnd[j].index(q)] = p


def conflict_people(table, rnd) -> list[int]:
    """Personen einer Runde, die in ihrer Gruppe jemanden treffen, den sie auch anderswo treffen (aufsteigend)."""
    out = []
    for a, b, c in rnd:
        ab, ac, bc = table[a][b] > 1, table[a][c] > 1, table[b][c] > 1
        if ab or ac:
            out.append(a)
        if ab or bc:
            out.append(b)
        if ac or bc:
            out.append(c)
    out.sort()
    return out


@dataclass(frozen=True)
class LocalResult:
    status: str            # found / open
    steps: int
    best_cost: int         # kleinste erreichte Zahl überzähliger Begegnungen
    restarts: int
    plan: list | None


def tabu(v: int, w: int, max_steps: int, seed: int) -> LocalResult:
    """v durch 3 teilbar, w Runden ohne doppeltes Paar gesucht. Bei w = (v-1)/2 und v ≡ 3 (mod 6) ist das „genau einmal“."""
    if v % 3:
        raise ValueError("v muss durch 3 teilbar sein")
    rng = SplitMix64(seed)
    g = v // 3

    def start():
        plan = random_rounds(v, w, rng)
        table = meeting_table(v, plan)
        where = []
        for rnd in plan:
            seat = [0] * v
            for i, group in enumerate(rnd):
                for x in group:
                    seat[x] = i
            where.append(seat)
        return plan, table, where, conflicts(table)

    plan, table, where, cost = start()
    best = best_global = cost
    blocked: dict[tuple[int, int], int] = {}
    stale = restarts = 0
    for step in range(1, max_steps + 1):
        if cost == 0:
            break
        value, candidates = None, []
        for d in range(w):
            rnd, seat = plan[d], where[d]
            hot = conflict_people(table, rnd)
            hot_set = set(hot)
            for p in hot:
                i = seat[p]
                for j in range(g):
                    if j == i:
                        continue
                    for q in rnd[j]:
                        if q in hot_set and q < p:
                            continue
                        new = cost + swap_delta(table, rnd[i], rnd[j], p, q)
                        if (blocked.get((d, p), 0) > step or blocked.get((d, q), 0) > step) and new >= best:
                            continue
                        if value is None or new < value:
                            value, candidates = new, [(d, i, p, j, q)]
                        elif new == value:
                            candidates.append((d, i, p, j, q))
        if candidates:
            d, i, p, j, q = candidates[rng.below(len(candidates))]
            apply_swap(table, plan[d], i, j, p, q)
            where[d][p], where[d][q] = j, i
            cost = value
            tenure = 4 + rng.below(max(4, v // 2))
            blocked[d, p] = step + tenure
            blocked[d, q] = step + tenure
        if cost < best:
            best, stale = cost, 0
            best_global = min(best_global, best)
        else:
            stale += 1
        if stale > RESTART_AFTER:
            plan, table, where, cost = start()
            best, stale = cost, 0
            restarts += 1
            blocked.clear()
    else:
        step = max_steps + 1
    if cost == 0:
        solved = [sorted(tuple(sorted(gr)) for gr in rnd) for rnd in plan]
        if not CH.is_valid(v, solved, exact=(w == (v - 1) // 2 and v % 2 == 1)):
            raise ValueError("Plan der Lokalsuche verletzt die Definition")
        return LocalResult("found", step - 1, 0, restarts, solved)
    return LocalResult("open", max_steps, min(best_global, cost), restarts, None)
