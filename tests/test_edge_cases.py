"""Randfälle: kleinste Größen, unzulässige Größen, d = 0, Budget 0."""

from itertools import combinations

import pytest

import kmn_affine as AF
import kmn_atmost as AM
import kmn_check as CH
import kmn_direct as DR
import kmn_evaluation as ev
import kmn_exact as X
import kmn_local as L
import kmn_pools as P


def test_drei_personen_eine_runde():
    assert CH.is_valid(3, [[(0, 1, 2)]], exact=True)
    r = DR.solve(DR.build(3, False))
    assert r.status == X.FOUND and r.plan == [[(0, 1, 2)]]
    assert AM.max_rounds(3) == 1


def test_groessen_nicht_durch_3_teilbar():
    with pytest.raises(ValueError):
        L.tabu(8, 2, 10, 1)
    with pytest.raises(ValueError):
        AM.search(7, 1)


def test_genau_einmal_bei_6_und_12_durch_zaehlen_ausgeschlossen():
    for v in (6, 12, 18):
        assert not CH.exact_possible_by_counting(v)
        assert "keine ganze Zahl" in ev.bound_text(v)
    assert "Bei 10 Runden" in ev.bound_text(21)


def test_budget_0():
    direct = DR.build(9, False)
    assert DR.solve(direct, budget=0).status == X.OPEN


def test_null_positive_ist_exakt():
    samples = [(0, 1, 2), (3, 4, 5)]
    r = P.evaluate(samples, 6, 0)
    assert (r["exact"], r["false"], r["sets"]) == (1, 0, 1) and P.mean_false_positives(2, 1, 0) == 0


def test_formel_mit_negativem_argument():
    # l = 7, b = 7: 7 - 3·7 + 2 < 0, die Binomialkoeffizienten mit negativem Argument sind null
    for d in (1, 2, 3):
        value = P.mean_false_positives(7, 7, d)
        assert value >= 0


def test_ag1_und_ein_runder_plan():
    assert AF.rounds(1) == [[(0, 1, 2)]]
    assert list(combinations(range(3), 2)) == [(0, 1), (0, 2), (1, 2)]
