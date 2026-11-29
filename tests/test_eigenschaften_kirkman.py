"""Eigenschaftstests (metamorph): Veränderungen der Eingabe mit bekannter Wirkung."""

from itertools import combinations

import kmn_check as CH
import kmn_exact as X
import kmn_plans as PL
import kmn_pools as P
import kmn_structure as S
from kmn_rng import SplitMix64


def test_umbenennen_der_personen_erhaelt_die_gueltigkeit():
    rng = SplitMix64(1)
    for v in PL.SIZES:
        for _ in range(10):
            names = list(range(v))
            rng.shuffle(names)
            plan = [[tuple(names[p] for p in g) for g in rnd] for rnd in PL.ready_plan(v)]
            assert CH.is_valid(v, plan, exact=True)


def test_jede_teilmenge_von_runden_gilt_hoechstens_einmal_mit_gleich_vollen_pools():
    plan = PL.ready_plan(15)
    for w in range(1, 8):
        for subset in combinations(range(7), w):
            part = [plan[i] for i in subset]
            assert CH.is_valid(15, part, exact=False)
            assert P.pool_sizes(P.samples_from_plan(part, w), 15) == [w] * 15


def test_bis_zwei_positive_immer_exakt_in_linearen_matrizen():
    matrices = [(P.samples_from_plan(PL.ready_plan(15), l), 15) for l in (3, 4, 7)]
    matrices += [(P.random_linear(21, 5, SplitMix64(s)), 21) for s in range(5)]
    for samples, _ in matrices:
        for d in (1, 2):
            assert all(P.comp(samples, s) == list(s) for s in combinations(range(len(samples)), d))


def test_comp_uebersieht_keine_positive_probe():
    rng = SplitMix64(7)
    free = P.random_free(15, 5, rng)
    for _ in range(200):
        positives = P.draw_subset(len(free), 1 + rng.below(6), rng)
        assert set(positives) <= set(P.comp(free, positives))


def test_gemischte_folge_aendert_leer_nicht():
    for seed in range(1, 6):
        structure = S.build(15, S.THREE)
        assert X.solve(structure.n_items, structure.masks, order_seed=seed).status == X.NONE


def test_mehr_budget_verschlechtert_nicht():
    structure = S.build(27, S.THREE)
    full = S.solve(structure)
    for budget in (full.nodes - 1, full.nodes, full.nodes + 100):
        assert (S.solve(structure, budget=budget).status == X.FOUND) == (budget >= full.nodes)
