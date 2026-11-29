"""Orakel: jeder Kern gegen einen unabhängigen Rechenweg, ohne die Module, die er prüft, wo es geht."""

from fractions import Fraction
from itertools import combinations, product

import kmn_atmost as AM
import kmn_check as CH
import kmn_direct as DR
import kmn_evaluation as ev
import kmn_exact as X
import kmn_local as L
import kmn_plans as PL
import kmn_pools as P
import kmn_structure as S
from kmn_rng import SplitMix64


def pair_counts_by_incidence(v, plan):
    """N·Nᵀ der Inzidenzmatrix Personen × Gruppen, ohne die Prüfer der Demo."""
    groups = [g for rnd in plan for g in rnd]
    n = [[1 if p in g else 0 for g in groups] for p in range(v)]
    return [[sum(a * b for a, b in zip(n[x], n[y])) for y in range(v)] for x in range(v)]


def test_pruefer_gegen_inzidenzmatrix():
    rng = SplitMix64(3)
    plans = [PL.ready_plan(15), PL.ready_plan(21)] + [L.random_rounds(12, 4, rng) for _ in range(30)]
    for plan in plans:
        v = sum(len(g) for g in plan[0])
        counts = pair_counts_by_incidence(v, plan)
        off = [counts[a][b] for a, b in combinations(range(v), 2)]
        assert CH.is_valid(v, plan, exact=True) == (set(off) == {1})
        assert CH.is_valid(v, plan, exact=False) == (max(off) <= 1)
        assert CH.open_pairs(v, plan) == off.count(0)


def all_partitions(rest):
    if not rest:
        yield []
        return
    a = rest[0]
    for b, c in combinations(rest[1:], 2):
        for tail in all_partitions([x for x in rest if x not in (a, b, c)]):
            yield [(a, b, c)] + tail


def test_exakte_ueberdeckung_bei_9_gegen_aufzaehlung_aller_runden():
    rounds = [frozenset(frozenset(g) for g in r) for r in all_partitions(list(range(9)))]
    pairs = [frozenset(frozenset(p) for g in r for p in combinations(g, 2)) for r in rounds]
    compatible = [{j for j in range(len(rounds)) if j > i and not pairs[i] & pairs[j]} for i in range(len(rounds))]
    systems = set()
    for i in range(len(rounds)):
        for j in compatible[i]:
            for k in compatible[i] & compatible[j]:
                for m in compatible[i] & compatible[j] & compatible[k]:
                    systems.add(frozenset((rounds[i], rounds[j], rounds[k], rounds[m])))
    direct = DR.build(9, False)
    res = X.solve(direct.n_items, direct.masks, max_solutions=None)
    found = {frozenset(frozenset(frozenset(g) for g in r) for r in DR.plan_from(direct, s)) for s in res.solutions}
    assert res.complete and found == systems
    assert len(res.solutions) == len(systems) * 24                # die vier Runden in jeder Reihenfolge


def test_hoechstens_einmal_bei_6_zweiter_weg():
    rounds = list(all_partitions(list(range(6))))
    assert len(rounds) == 10
    pairs = [{frozenset(p) for g in r for p in combinations(g, 2)} for r in rounds]
    assert all(pairs[a] & pairs[b] for a, b in combinations(range(10), 2))


def full_search_12(w):
    """Zweiter Weg: Runde 1 fest {0,1,2},{3,4,5},{6,7,8},{9,10,11}; Person 0 trifft 11 nie (bei w = 5 trifft sie 10 der 11 anderen); die Runden werden
    nach dem kleinsten noch nicht getroffenen Partner von 0 geordnet; Gruppe für Gruppe statt Runde für Runde."""
    used = set()
    plan = []

    def free(g):
        return not any(pq in used for pq in combinations(g, 2))

    def fill(rest, r):
        if not rest:
            plan.append(r)
            if len(plan) == w or fill(list(range(12)), []):
                return True
            plan.pop()
            return False
        a = rest[0]
        if a == 0:
            low = min(x for x in range(1, 11) if (0, x) not in used)
            options = [(0, low, c) for c in rest[1:] if low in rest and c > low and c != 11]
        else:
            options = [(a, b, c) for b, c in combinations(rest[1:], 2)]
        for g in options:
            if free(g):
                used.update(combinations(g, 2))
                if fill([x for x in rest if x not in g], r + [g]):
                    return True
                used.difference_update(combinations(g, 2))
        return False

    first = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11)]
    for g in first:
        used.update(combinations(g, 2))
    plan.append(first)
    return (plan if fill(list(range(12)), []) else None)


def test_zwoelf_vier_ja_fuenf_nein_zweiter_weg():
    four = full_search_12(4)
    assert four is not None and len(four) == 4 and CH.is_valid(12, four, exact=False)
    assert full_search_12(5) is None
    assert not AM.search(12, 5).exists and AM.search(12, 4).exists


def test_15_drei_kreise_leer_zweiter_weg():
    """Aufzählung aller Basisrunden mit verschiedenen Differenzen, dann zwei feste Blöcke {0a, x b, y c}; ohne kmn_orbits."""
    def klass(p, q):
        (i, x), (j, y) = divmod(p, 5), divmod(q, 5)
        if i == j:
            return (i, i, min((y - x) % 5, (x - y) % 5))
        return (i, j, (y - x) % 5)

    everything = {(i, i, d) for i in range(3) for d in (1, 2)} | {(i, j, d) for i, j in ((0, 1), (0, 2), (1, 2)) for d in range(5)}
    fixed = [{klass(0, 5 + x), klass(0, 10 + y), klass(5 + x, 10 + y)} for x in range(5) for y in range(5)]
    leaves = hits = 0

    def rec(rest, taken):
        nonlocal leaves, hits
        if not rest:
            leaves += 1
            open_classes = everything - taken
            hits += any(a | b == open_classes and not a & b for a, b in combinations(fixed, 2))
            return
        a = rest[0]
        for b, c in combinations(rest[1:], 2):
            k = [klass(a, b), klass(a, c), klass(b, c)]
            if len(set(k)) == 3 and not taken.intersection(k):
                rec([x for x in rest if x not in (a, b, c)], taken | set(k))

    rec(list(range(15)), set())
    assert leaves == 3150 and hits == 0
    assert S.solve(S.build(15, S.THREE)).status == X.NONE


def test_entwickelte_plaene_haben_jede_differenz_einmal():
    for v, kind in ((15, S.TWO), (21, S.THREE), (27, S.THREE), (27, S.TWO), (33, S.THREE)):
        r = S.solve(S.build(v, kind), budget=400_000)
        assert r.status == X.FOUND
        counts = pair_counts_by_incidence(v, r.plan)
        assert all(counts[a][b] == 1 for a, b in combinations(range(v), 2)) and len(r.plan) == (v - 1) // 2


def comp_by_definition(samples, positives):
    pools = set().union(*(samples[i] for i in positives)) if positives else set()
    return [i for i, s in enumerate(samples) if set(s) <= pools]


def test_comp_gegen_definition():
    samples = P.samples_from_plan(PL.ready_plan(15), 4)
    decoder = P.Decoder(samples, 15)
    for d in range(0, 5):
        for positives in combinations(range(20), d):
            expected = comp_by_definition(samples, positives)
            assert P.comp(samples, positives) == expected and decoder.false_positives(positives) == len(expected) - d


def test_formel_gegen_aufzaehlung_in_mehreren_linearen_matrizen():
    matrices = [(P.samples_from_plan(PL.ready_plan(15), 4), 15, 4), (P.random_linear(15, 4, SplitMix64(9)), 15, 4),
                (P.random_linear(21, 5, SplitMix64(4)), 21, 5), (P.samples_from_plan(PL.ready_plan(21), 3), 21, 3),
                (P.samples_from_plan(PL.ready_plan(15), 7), 15, 7)]
    for samples, v, l in matrices:
        assert P.is_linear(samples) and P.pool_sizes(samples, v) == [l] * v
        for d in (1, 2, 3):
            total = sum(len(comp_by_definition(samples, s)) - d for s in combinations(range(len(samples)), d))
            count = sum(1 for _ in combinations(range(len(samples)), d))
            assert P.mean_false_positives(len(samples), l, d) == Fraction(total, count), (v, l, d)


def test_formel_braucht_die_voraussetzung_hoechstens_ein_gemeinsamer_pool():
    """Gegenprobe: In einer Matrix, in der Proben zwei Pools teilen, gilt der Wert im Allgemeinen nicht."""
    free = P.random_free(15, 4, SplitMix64(1))
    assert not P.is_linear(free)
    total = sum(len(comp_by_definition(free, s)) - 3 for s in combinations(range(20), 3))
    assert Fraction(total, 1140) != P.mean_false_positives(20, 4, 3)


def exact_cover_brute(n_items, masks):
    out = set()
    for k in range(len(masks) + 1):
        for subset in combinations(range(len(masks)), k):
            cells = [sum(masks[i] >> item & 1 for i in subset) for item in range(n_items)]
            if all(c == 1 for c in cells):
                out.add(frozenset(subset))
    return out


def test_exakte_ueberdeckung_gegen_alle_teilmengen():
    rng = SplitMix64(5)
    for case in range(200):
        n_items = 2 + rng.below(5)
        masks = [1 + rng.below((1 << n_items) - 1) for _ in range(1 + rng.below(9))]
        res = X.solve(n_items, masks, max_solutions=None, order_seed=None if case % 2 else case)
        assert res.complete and {frozenset(s) for s in res.solutions} == exact_cover_brute(n_items, masks), case


def splits_into_rounds(v, blocks):
    """Eigene Suche: lassen sich die Gruppen restlos in Runden (jede Person einmal) aufteilen? Eine Runde wird immer um die erste noch unbenutzte
    Gruppe herum aufgebaut."""
    masks = [sum(1 << p for p in b) for b in blocks]
    everyone = (1 << v) - 1

    def rounds_from(free):
        if not free:
            return True
        first = min(free)

        def fill(people, used):
            if people == everyone:
                return rounds_from(free - used)
            person = next(p for p in range(v) if not people >> p & 1)
            return any(fill(people | masks[i], used | {i}) for i in free if masks[i] >> person & 1 and not masks[i] & people)

        return fill(masks[first], frozenset([first]))

    return rounds_from(frozenset(range(len(blocks))))


def exact_sets_by_definition(blocks, d):
    """COMP nach Definition: exakt, wenn jede andere Probe mindestens einen Pool hat, den keine positive Probe trifft."""
    exact = 0
    for positives in combinations(range(len(blocks)), d):
        hit = {p for i in positives for p in blocks[i]}
        exact += all(not set(b) <= hit for i, b in enumerate(blocks) if i not in positives)
    return exact


def test_volle_matrizen_gegen_definition_und_zweiten_weg():
    import kmn_measure as M
    yes, no = M.series_systems(15, 2000, 30)
    assert len(yes) == 7 and len(no) == 30
    assert all(splits_into_rounds(15, blocks) for _, blocks in yes)
    assert not any(splits_into_rounds(15, blocks) for _, blocks in no)
    stored = ev.load_tables()["full"]
    used = P.samples_from_plan(M.kts_for_pools(15)[1], 7)
    for group, blocks in (("benutzt", used), ("zerlegbar", yes[0][1]), ("nicht zerlegbar", no[0][1])):
        assert all(sum(1 for b in blocks if a in b and c in b) == 1 for a, c in combinations(range(15), 2)), group
        entry = next(e for e in stored if e["group"] == group)
        assert exact_sets_by_definition(blocks, 3) == entry["results"]["3"]["exact"], group


def test_affine_geraden_je_zwei_punkte_genau_eine():
    import kmn_affine as AF
    for d in (2, 3):
        plan = AF.rounds(d)
        counts = pair_counts_by_incidence(3 ** d, plan)
        assert all(counts[a][b] == 1 for a, b in combinations(range(3 ** d), 2))
        assert len({tuple(g) for rnd in plan for g in rnd}) == 3 ** d * (3 ** d - 1) // 6
    assert list(product(range(3), repeat=1)) == [(0,), (1,), (2,)] and AF.rounds(1) == [[(0, 1, 2)]]
