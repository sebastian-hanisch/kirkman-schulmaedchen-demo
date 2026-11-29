"""Jede Einheit an einer von Hand nachgerechneten Mini-Instanz."""

from fractions import Fraction
from itertools import combinations

import pytest

import kmn_affine as AF
import kmn_atmost as AM
import kmn_check as CH
import kmn_direct as DR
import kmn_evaluation as ev
import kmn_exact as X
import kmn_local as L
import kmn_measure as M
import kmn_orbits as O
import kmn_plans as PL
import kmn_pools as P
import kmn_restart as RS
import kmn_structure as S
import kmn_sts as STS
from kmn_rng import SplitMix64

from conftest import COLS, DIAG1, DIAG2, KTS9


# --- kmn_check ----------------------------------------------------------------------------------------------------------------------------------

def test_gitter_ist_ein_rundenplan(grid):
    assert CH.is_valid(9, grid, exact=True)
    assert CH.open_pairs(9, grid) == 0 and CH.open_pairs(9, grid[:1]) == 36 - 9


def test_drei_runden_hoechstens_ja_genau_nein(grid):
    three = grid[1:]
    assert CH.is_valid(9, three, exact=False)
    assert CH.check_rounds(9, three, exact=True) == ["9 Paare treffen sich nie."]


def test_zwei_vertauschte_personen_fallen_auf(grid):
    broken = [list(r) for r in grid]
    broken[1] = [(1, 3, 6), (0, 4, 7), (2, 5, 8)]          # in der Spaltenrunde 0 und 1 vertauscht
    problems = CH.check_rounds(9, broken, exact=True)
    assert problems and "mehr als einmal" in problems[0]


def test_unvollstaendige_runde_und_zweiergruppe():
    assert CH.check_rounds(6, [[(0, 1, 2), (3, 4, 4)]], exact=False) == ["Runde 1: nicht jede Person genau einmal."]
    assert "nicht drei Personen" in CH.check_rounds(6, [[(0, 1), (2, 3), (4, 5)]], exact=False)[0]


def test_zaehlschranke():
    assert [CH.counting_bound(3 * g) for g in (2, 4, 5, 6, 7)] == [2, 5, 7, 8, 10]
    assert [v for v in range(3, 100) if v % 3 == 0 and (v - 1) % 2 == 0] == [v for v in range(3, 100) if CH.exact_possible_by_counting(v)]


# --- kmn_orbits ---------------------------------------------------------------------------------------------------------------------------------

def test_differenzenklassen_bei_21():
    keys = O.all_keys(7, 3, center=False)
    assert len(keys) == 30
    seen = {}
    for a, b in combinations(range(21), 2):
        seen.setdefault(O.orbit_key(a, b, 7, 3), set()).add((a, b))
    assert set(seen) == set(keys) and all(len(v) == 7 for v in seen.values())
    assert all(O.orbit(*next(iter(v)), 7, 3) == v for v in seen.values())


def test_drehen_und_namen():
    assert O.shift(6, 1, 7, 2) == 0 and O.shift(13, 1, 7, 2) == 7 and O.shift(14, 3, 7, 2) == 14
    assert O.point_name(0, 7, 2) == "0a" and O.point_name(10, 7, 2) == "3b" and O.point_name(14, 7, 2) == "∞"
    assert O.orbit_key(0, 14, 7, 2) == ("fix", 0) and O.orbit_key(2, 5, 7, 2) == ("rein", 0, 3) and O.orbit_key(1, 8, 7, 2) == ("misch", 0, 1, 0)


# --- kmn_exact, kmn_direct ----------------------------------------------------------------------------------------------------------------------

def test_optionen_ohne_vorgabe_bei_9():
    assert len(DR.build(9, False).masks) == 336 and len(DR.build(9, True).masks) == 84
    assert len(DR.build(15, False).masks) == 3185 and DR.build(9, False).n_items == 4 * 9 + 36


def test_knoten_bei_9_und_budget():
    direct = DR.build(9, False)
    r = DR.solve(direct)
    assert (r.status, r.nodes) == (X.FOUND, 12) and CH.is_valid(9, r.plan, exact=True)
    assert DR.solve(direct, budget=11).status == X.OPEN


def test_stufe_1_legt_die_gruppen_von_person_0_fest():
    direct = DR.build(15, True)
    for d, group in direct.options:
        assert (group == (0, 2 * d + 1, 2 * d + 2)) == (group[0] == 0)
    plan = DR.solve(direct).plan
    assert all((0, 2 * d + 1, 2 * d + 2) in plan[d] for d in range(7))


def test_genau_einmal_nur_fuer_3_mod_6():
    with pytest.raises(ValueError):
        DR.build(12, False)


# --- kmn_structure, kmn_restart -----------------------------------------------------------------------------------------------------------------

BASE15 = ((0, 7, 14), (1, 2, 4), (3, 11, 13), (5, 9, 10), (6, 8, 12))


def test_basisrunde_fuer_15_von_hand():
    plan = S.develop(7, 2, BASE15)
    assert len(plan) == 7 and CH.is_valid(15, plan, exact=True)
    assert len({g for rnd in plan for g in rnd}) == 35


def test_fertige_plaene():
    for v in PL.SIZES:
        assert CH.is_valid(v, PL.ready_plan(v), exact=True)
    assert PL.ready_plan(9) == [list(r) for r in KTS9]


def test_21_jede_differenz_genau_einmal():
    keys = [O.orbit_key(a, b, 7, 3) for block in PL.BASE21 + PL.FIXED21 for a, b in combinations(block, 2)]
    assert sorted(keys) == sorted(O.all_keys(7, 3, center=False))
    assert sorted(p for block in PL.BASE21 for p in block) == list(range(21))


def test_definierbarkeit_der_bauarten():
    assert S.definable(15, S.THREE) is None and S.definable(15, S.TWO) is None
    assert S.definable(9, S.TWO) and "m = 4" in S.definable(9, S.TWO) and "Zählargument" in S.definable(9, S.TWO)
    assert [v for v in range(9, 64, 6) if S.definable(v, S.TWO) is None] == [v for v in range(9, 64, 6) if v % 12 == 3]
    assert all(S.definable(v, S.THREE) is None for v in range(9, 76, 6))
    with pytest.raises(ValueError):
        S.build(21, S.TWO)


def test_gerades_m_trifft_antipoden_zweimal():
    for m in (4, 10, 16):
        pairs = [frozenset(((0 + t) % m, (m // 2 + t) % m)) for t in range(m)]
        assert len(set(pairs)) == m // 2 and all(pairs.count(p) == 2 for p in set(pairs))


def test_struktur_21_drei_kreise():
    structure = S.build(21, S.THREE)
    assert (len(structure.masks), structure.n_items) == (1316, 51)
    r = S.solve(structure)
    assert (r.status, r.nodes) == (X.FOUND, 2863)
    assert len(r.base_round) == 7 and len(r.fixed_blocks) == 3 and CH.is_valid(21, r.plan, exact=True)


def test_struktur_leer_bei_15_drei_kreise():
    r = S.solve(S.build(15, S.THREE))
    assert (r.status, r.nodes, r.plan) == (X.NONE, 5025, None)


def test_neustarts_summieren_knoten_und_sind_wiederholbar():
    structure = S.build(27, S.THREE)
    a = RS.run(structure.n_items, structure.masks, 100, 50, 7)
    b = RS.run(structure.n_items, structure.masks, 100, 50, 7)
    assert a.status == X.FOUND and a.attempts == b.attempts and a.nodes == sum(a.attempts)
    assert all(n == 100 for n in a.attempts[:-1])
    empty = S.build(15, S.THREE)
    assert RS.run(empty.n_items, empty.masks, 10_000, 5, 1).status == X.NONE
    assert RS.run(structure.n_items, structure.masks, 1, 3, 1).status == X.OPEN
    assert RS.attempt_seed(3, 4) == 3004


# --- kmn_local ----------------------------------------------------------------------------------------------------------------------------------

def test_delta_stimmt_mit_voller_neuzaehlung():
    rng = SplitMix64(11)
    plan = L.random_rounds(15, 7, rng)
    table = L.meeting_table(15, plan)
    for _ in range(200):
        d = rng.below(7)
        i = rng.below(5)
        j = (i + 1 + rng.below(4)) % 5
        p, q = plan[d][i][rng.below(3)], plan[d][j][rng.below(3)]
        before = L.conflicts(table)
        delta = L.swap_delta(table, plan[d][i], plan[d][j], p, q)
        L.apply_swap(table, plan[d], i, j, p, q)
        assert table == L.meeting_table(15, plan)
        assert L.conflicts(table) - before == delta


def test_andere_und_konfliktpersonen():
    assert L.others([4, 7, 9], 4) == (7, 9) and L.others([4, 7, 9], 9) == (4, 7) and L.others([4, 7, 9], 7) == (4, 9)
    plan = [[[0, 1, 2], [3, 4, 5]], [[0, 1, 3], [2, 4, 5]]]
    table = L.meeting_table(6, plan)
    assert L.conflict_people(table, plan[0]) == [0, 1, 4, 5] and L.conflicts(table) == 2


def test_lokalsuche_findet_neun_und_meldet_offen():
    r = L.tabu(9, 4, 2_000, 3)
    assert r.status == "found" and r.best_cost == 0 and CH.is_valid(9, r.plan, exact=True)
    short = L.tabu(21, 10, 5, 3)
    assert short.status == "open" and short.steps == 5 and short.best_cost > 0 and short.plan is None
    assert L.tabu(9, 4, 2_000, 3) == r                     # wiederholbar
    with pytest.raises(ValueError):
        L.tabu(10, 3, 5, 1)


# --- kmn_sts ------------------------------------------------------------------------------------------------------------------------------------

def test_sts9_hat_vier_parallelklassen_und_zerfaellt():
    blocks = STS.stinson(9, SplitMix64(1))
    assert len(blocks) == 12
    classes = STS.parallel_classes(9, blocks)
    assert len(classes) == 4
    status, plan = STS.resolve(9, blocks, classes)
    assert status == X.FOUND and CH.is_valid(9, plan, exact=True)


def test_sts_schrittgrenze_und_ungueltiges_v():
    assert STS.stinson(15, SplitMix64(1), step_limit=3) is None
    with pytest.raises(ValueError):
        STS.stinson(11, SplitMix64(1))
    assert STS.resolve(9, [], []) == (X.NONE, None)


# --- kmn_atmost, kmn_affine ---------------------------------------------------------------------------------------------------------------------

def test_hoechstens_einmal_bei_6_9_12():
    assert [AM.max_rounds(v) for v in (6, 9, 12)] == [1, 4, 4]
    assert len(AM.all_rounds(6)) == 10 and len(AM.all_rounds(9)) == 280 and len(AM.all_rounds(12)) == 15400
    six = AM.search(6, 2)
    assert not six.exists and six.nodes == 0 and six.compatible_first == 0
    twelve = AM.search(12, 5)
    assert not twelve.exists and (twelve.nodes, twelve.compatible_first) == (43773, 1296)
    assert AM.search(12, 4).exists and CH.is_valid(12, AM.search(12, 4).plan, exact=False)
    assert AM.search(9, 1).plan == [list(AM.all_rounds(9)[0])]
    with pytest.raises(ValueError):
        AM.search(15, 2)


def test_formel_ag2_ist_das_gitter_bis_auf_reihenfolge():
    plan = AF.rounds(2)
    assert len(plan) == 4 and CH.is_valid(9, plan, exact=True)
    assert {frozenset(rnd) for rnd in plan} == {frozenset(tuple(sorted(g)) for g in rnd) for rnd in (KTS9[0], COLS, DIAG1, DIAG2)}
    assert len(AF.directions(3)) == 13 and AF.dimension_of(27) == 3 and AF.dimension_of(15) is None
    assert AF.line((1, 2), (1, 1)) == [(1, 2), (2, 0), (0, 1)]


# --- kmn_pools ----------------------------------------------------------------------------------------------------------------------------------

def test_pools_aus_vier_runden_bei_15():
    samples = P.samples_from_plan(PL.ready_plan(15), 4)
    assert len(samples) == 20 and P.pool_sizes(samples, 15) == [4] * 15 and P.is_linear(samples)
    for d in (1, 2):
        assert all(P.comp(samples, s) == list(s) for s in combinations(range(20), d))
    r = P.evaluate(samples, 15, 3)
    assert (r["exact"], r["false"], r["sets"], r["all"]) == (684, 540, 1140, True)
    assert P.mean_false_positives(20, 4, 3) == Fraction(9, 19) == Fraction(540, 1140)


def test_decoder_gleich_comp():
    samples = P.samples_from_plan(PL.ready_plan(15), 4)
    decoder = P.Decoder(samples, 15)
    for s in combinations(range(20), 3):
        assert decoder.false_positives(s) == len(P.comp(samples, s)) - 3


def test_zufallsmatrizen():
    free = P.random_free(15, 4, SplitMix64(5))
    assert len(free) == 20 and P.pool_sizes(free, 15) == [4] * 15
    linear = P.random_linear(15, 4, SplitMix64(5))
    assert len(linear) == 20 and P.is_linear(linear) and P.pool_sizes(linear, 15) == [4] * 15
    assert P.linear_buildable(15, 4) and not P.linear_buildable(15, 7)
    assert not P.is_linear([(0, 1, 2), (0, 1, 3)])


def test_stichprobe_und_ziehung():
    rng = SplitMix64(2)
    drawn = P.draw_subset(20, 3, rng)
    assert len(set(drawn)) == 3 and drawn == sorted(drawn)
    samples = P.samples_from_plan(PL.ready_plan(15), 4)
    r = P.evaluate(samples, 15, 3, sample_size=50, rng=SplitMix64(1))
    assert r["sets"] == 50 and not r["all"]


# --- kmn_measure: Symmetriebrechung über viele Seeds und volle Matrizen --------------------------------------------------------------------------------

def test_symmetrielauf_und_zeile_am_gitter_fall():
    direct = DR.build(9, break_symmetry=False)
    assert M.symmetry_run(direct, 3, 1000) == {"seed": 3, "status": X.FOUND, "nodes": 12}       # vier Runden zu drei Gruppen
    assert M.symmetry_run(direct, 3, 11) == {"seed": 3, "status": X.OPEN, "nodes": 11}
    row = M.symmetry_row(1, seeds=range(1, 4), budget=1000, v=9)
    assert (row["stage"], row["v"], row["budget"]) == (1, 9, 1000) and [r["seed"] for r in row["runs"]] == [1, 2, 3]
    assert [r["nodes"] for r in row["runs"]] == [12, 12, 12]


def _runs(*pairs):
    return {"runs": [{"seed": i + 1, "status": s, "nodes": k} for i, (s, k) in enumerate(pairs)]}


def test_zusammenfassung_zaehlt_laeufe_ohne_plan_mit_im_median():
    row = _runs((X.FOUND, 5), (X.OPEN, 100), (X.FOUND, 7))
    assert M.symmetry_summary(row) == {"runs": 3, "found": 2, "missing": 1, "median": 7}


def test_seed_gegen_seed():
    assert M.run_is_better({"status": X.FOUND, "nodes": 4}, {"status": X.FOUND, "nodes": 5})
    assert M.run_is_better({"status": X.FOUND, "nodes": 9}, {"status": X.OPEN, "nodes": 5})
    assert not M.run_is_better({"status": X.OPEN, "nodes": 1}, {"status": X.OPEN, "nodes": 5})
    assert not M.run_is_better({"status": X.FOUND, "nodes": 5}, {"status": X.FOUND, "nodes": 5})
    stage0 = _runs((X.FOUND, 10), (X.FOUND, 10), (X.OPEN, 99), (X.OPEN, 99))
    stage1 = _runs((X.FOUND, 5), (X.FOUND, 20), (X.FOUND, 98), (X.OPEN, 99))
    assert M.symmetry_paired(stage0, stage1) == {"better": 2, "worse": 1, "neither": 1}
    with pytest.raises(ValueError):
        M.symmetry_paired(stage0, {"runs": [dict(r, seed=r["seed"] + 1) for r in stage1["runs"]]})


def test_volle_matrix_am_gitter_fall(grid):
    samples = P.samples_from_plan(grid, 4)                                    # 12 Proben, jeder Pool 4
    assert M.is_full_matrix(samples, 9)
    assert not M.is_full_matrix(samples[:-1], 9)                              # eine Probe fehlt
    assert not M.is_full_matrix(samples[:-1] + samples[:1], 9)                # eine Probe doppelt
    entry = M.full_matrix_entry("a", 7, samples, 9, ds=(3,))
    r = entry["results"]["3"]
    assert (entry["group"], entry["index"], r["sets"]) == ("a", 7, 220)       # C(12, 3)
    assert Fraction(r["false"], r["sets"]) == P.mean_false_positives(12, 4, 3)
    with pytest.raises(ValueError):
        M.full_matrix_entry("a", 7, samples[:-1], 9, ds=(3,))


def test_systeme_der_messreihe_nach_zerlegbarkeit_getrennt():
    yes, no = M.series_systems(9, 5, 3)                                       # das STS(9) ist immer in Runden zerlegbar
    assert [i for i, _ in yes] == [0, 1, 2, 3, 4] and no == []
    assert all(M.is_full_matrix(blocks, 9) for _, blocks in yes)


def test_zusammenfassung_und_spanne_der_vollen_matrizen():
    entries = [{"group": g, "results": {"3": {"exact": e, "false": 5, "sets": 4}}} for g, e in (("a", 1), ("b", 2), ("a", 3))]
    assert M.full_summary(entries, "a", 3) == {"matrices": 2, "min": 0.25, "max": 0.75, "false": [5], "sets": 4}
    assert ev.share_range(0.05655, 0.05741) == "5,7 %" and ev.share_range(0.3228, 0.354) == "32,3 % bis 35,4 %"
