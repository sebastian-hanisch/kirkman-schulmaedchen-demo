"""Mischproben aus einem Rundenplan: nur ja/nein, fehlerfrei, eine feste Zahl d positiver Proben. Nur Standardbibliothek, Zufall: SplitMix64.

Pools = Personen des Plans, Proben = Dreiergruppen der ersten l Runden. Jede Probe kommt in ihre drei Pools; jeder Pool enthält l Proben; zwei Proben teilen
höchstens einen Pool. COMP (Combinatorial Orthogonal Matching Pursuit): Jede Probe, die in einem negativen Pool ist, ist negativ; alle übrigen gelten als
positiv. COMP übersieht nie eine positive Probe; es kann negative Proben fälschlich als positiv melden. Das ist nicht das RT-PCR-Verfahren aus der
Literatur (keine Mengen, kein Messrauschen, kein Compressed Sensing)."""

from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from math import comb

ALL_LIMIT = 200_000           # bis zu so vielen Positivmengen wird vollständig gezählt


def samples_from_plan(plan, l: int) -> list[tuple[int, ...]]:
    """Die Dreiergruppen der ersten l Runden als Proben; jede Probe = Tupel ihrer drei Pools."""
    return [tuple(sorted(g)) for rnd in plan[:l] for g in rnd]


def pool_mask(sample) -> int:
    return sum(1 << p for p in sample)


def is_linear(samples) -> bool:
    """Zwei Proben teilen höchstens einen Pool."""
    return all((pool_mask(a) & pool_mask(b)).bit_count() <= 1 for a, b in combinations(samples, 2))


def pool_sizes(samples, n_pools: int) -> list[int]:
    return [sum(p in s for s in samples) for p in range(n_pools)]


def comp(samples, positives) -> list[int]:
    """Nummern der Proben, die COMP für positiv hält."""
    positive_pools = 0
    for i in positives:
        positive_pools |= pool_mask(samples[i])
    return [i for i, s in enumerate(samples) if not pool_mask(s) & ~positive_pools]


class Decoder:
    """COMP für viele Positivmengen derselben Matrix: je Pool die Bitmaske seiner Proben."""

    def __init__(self, samples, n_pools: int):
        self.b = len(samples)
        self.sample_pools = [pool_mask(s) for s in samples]
        self.pool_samples = [0] * n_pools
        for i, s in enumerate(samples):
            for p in s:
                self.pool_samples[p] |= 1 << i
        self.everything = (1 << self.b) - 1

    def false_positives(self, positives) -> int:
        positive_pools = 0
        for i in positives:
            positive_pools |= self.sample_pools[i]
        negative = 0
        for p, members in enumerate(self.pool_samples):
            if not positive_pools >> p & 1:
                negative |= members
        return (self.everything & ~negative).bit_count() - len(positives)


def draw_subset(b: int, d: int, rng) -> list[int]:
    chosen: set[int] = set()
    while len(chosen) < d:
        chosen.add(rng.below(b))
    return sorted(chosen)


def evaluate(samples, n_pools: int, d: int, sample_size=None, rng=None) -> dict:
    """Anteil der Positivmengen, die COMP exakt erkennt, und mittlere Zahl falsch Positiver; alle Mengen oder eine Stichprobe."""
    decoder = Decoder(samples, n_pools)
    if sample_size is None:
        sets = combinations(range(len(samples)), d)
    else:
        sets = (draw_subset(len(samples), d, rng) for _ in range(sample_size))
    count = exact = total_false = 0
    for positives in sets:
        false = decoder.false_positives(positives)
        count += 1
        exact += false == 0
        total_false += false
    return {"exact": exact, "false": total_false, "sets": count, "all": sample_size is None}


def number_of_sets(b: int, d: int) -> int:
    return comb(b, d)


def mean_false_positives(b: int, l: int, d: int) -> Fraction:
    """Satz (hier hergeleitet): In jeder Matrix, in der jede Probe in 3 Pools ist, jeder Pool l Proben hat und zwei Proben höchstens einen Pool teilen,
    ist die mittlere Zahl falsch Positiver bei d zufällig gewählten positiven Proben (jede d-Menge gleich wahrscheinlich) gleich
    b·[C(b−1,d) − 3·C(b−l,d) + 3·C(b−2l+1,d) − C(b−3l+2,d)] / C(b,d). Begründung: Für eine feste negative Probe j zählt Ein- und Ausschluss die
    d-Mengen ohne j, die jeden der drei Pools von j treffen; die je l − 1 anderen Proben der drei Pools sind verschieden, weil zwei Proben höchstens
    einen Pool teilen."""
    def c(n: int) -> int:
        return comb(n, d) if n >= 0 else 0
    count = c(b - 1) - 3 * c(b - l) + 3 * c(b - 2 * l + 1) - c(b - 3 * l + 2)
    return Fraction(b * count, comb(b, d))


def random_free(v: int, l: int, rng) -> list[tuple[int, ...]]:
    """l zufällige Einteilungen der v Pools in Dreiergruppen: jeder Pool genau l Proben, sonst keine Bedingung."""
    samples = []
    for _ in range(l):
        pools = list(range(v))
        rng.shuffle(pools)
        samples += [tuple(sorted(pools[3 * i:3 * i + 3])) for i in range(v // 3)]
    return samples


def _greedy_round(v: int, used: set, rng):
    """Eine Einteilung in Dreiergruppen ohne schon benutzte Poolpaare, gierig Gruppe für Gruppe, oder None."""
    free = list(range(v))
    rng.shuffle(free)
    rnd = []
    while free:
        a = free.pop()
        options = [(b, c) for b, c in combinations(free, 2)
                   if not {frozenset((a, b)), frozenset((a, c)), frozenset((b, c))} & used]
        if not options:
            return None
        b, c = options[rng.below(len(options))]
        free.remove(b)
        free.remove(c)
        rnd.append(tuple(sorted((a, b, c))))
    return rnd


def random_linear(v: int, l: int, rng, round_tries: int = 200, restarts: int = 1000):
    """l Runden zufällig und gierig, zwei Proben höchstens ein gemeinsamer Pool; None, wenn es nicht gelingt."""
    for _ in range(restarts):
        used: set = set()
        samples = []
        for _round in range(l):
            for _try in range(round_tries):
                rnd = _greedy_round(v, used, rng)
                if rnd is not None:
                    break
            else:
                break
            for g in rnd:
                used |= {frozenset(pq) for pq in combinations(g, 2)}
            samples += rnd
        else:
            return samples
    return None


def linear_buildable(v: int, l: int) -> bool:
    """Die rundenweise gierige Bauweise (`random_linear`) wird nur eingesetzt, wenn l deutlich unter der vollen Rundenzahl liegt: Bei voller
    Rundenzahl müsste sie selbst ein Kirkman-System bauen. Das ist eine Grenze dieser Bauweise. Eine volle Matrix mit höchstens einem gemeinsamen
    Pool ist ein Steiner-Tripelsystem und muss nicht in Runden zerfallen."""
    return l <= (v - 1) // 2 - 3
