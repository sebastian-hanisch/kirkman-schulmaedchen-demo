"""Jede Zahl der README: aus dem Rechenkern oder aus den eingefrorenen Dateien, deren Zeilen hier stichprobenweise neu gerechnet werden.

Kein Test hängt an einer Laufzeit."""

import importlib.util
from fractions import Fraction
from pathlib import Path

import pytest

import kmn_atmost as AM
import kmn_constants as C
import kmn_evaluation as ev
import kmn_exact as X
import kmn_measure as M
import kmn_pools as P
import kmn_plans as PL
import kmn_structure as S
import kmn_affine as AF
from kmn_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
T = ev.load_tables()
README = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())


def in_readme(*texts):
    for text in texts:
        assert " ".join(text.split()) in README, text


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(section, **keys):
    return next(r for r in T[section] if all(r[k] == v for k, v in keys.items()))


def test_jeder_gespeicherte_plan_erfuellt_die_definition():
    import kmn_check as CH
    tool = _tool("kmn_make_tables")
    count = 0
    for origin, v, plan, exact in tool.stored_plans(T):
        count += 1
        assert CH.is_valid(v, plan, exact=exact), origin
        if exact:
            assert len(plan) == (v - 1) // 2, origin
    assert count > 100
    assert _tool("kmn_make_cpsat").check() == []


def test_einstellungen_der_messreihen():
    assert (C.DIRECT_LONG_BUDGET, C.DIRECT_RESTARTS, C.DIRECT_27_BUDGET, C.DIRECT_SMALL_BUDGET) == (2_000_000, (100, 20_000), 60_000, 300_000)
    assert C.LOCAL_EXACT_ROWS == {9: (5, 1_000_000), 15: (5, 1_000_000), 21: (2, 200_000), 27: (2, 100_000)}
    assert (C.LOCAL_ATMOST_RUNS, C.LOCAL_ATMOST_BUDGET) == (5, 100_000)
    assert (C.STRUCTURE_FIXED_BUDGET, C.STRUCTURE_RESTARTS, C.STRUCTURE_RUNS, C.STRUCTURE_TABLE_SIZES[-1]) == (400_000, (20, 20_000), 10, 75)
    assert (C.POOL_SAMPLE, C.POOL_COMPARE_SAMPLE, C.POOL_COMPARE_MATRICES, P.ALL_LIMIT) == (40_000, 3_000, 10, 200_000)
    in_readme("je Stufe ein Lauf mit 2 000 000 Knoten und 100 Neustarts zu 20 000", "je 200 000 Schritte", "je 100 000 Schritte",
              "höchstens 100 000 Schritte", "ein Lauf mit 400 000 Knoten", "10 Läufe mit höchstens 20 Anläufen zu 20 000 Knoten",
              "alle bei höchstens 200 000 Mengen, sonst eine Stichprobe von 40 000")


def test_ohne_vorgabe_exakte_ueberdeckung():
    for stage in (0, 1):
        nine = _row("direct", v=9, stage=stage)
        assert [nine["fixed"]["nodes"]] + [m["nodes"] for m in nine["mixed"]] == [12] * 11
    from statistics import median
    fifteen = {stage: _row("direct", v=15, stage=stage) for stage in (0, 1)}
    got = {s: (r["fixed"]["nodes"], sum(m["status"] == "found" for m in r["mixed"]), median(m["nodes"] for m in r["mixed"]),
               max(m["nodes"] for m in r["mixed"])) for s, r in fifteen.items()}
    assert got == {0: (153, 10, 860.5, 10814), 1: (245, 10, 427, 3201)}
    for stage in (0, 1):
        r = _row("direct", v=21, stage=stage)
        assert r["fixed"]["status"] == r["restarts"]["status"] == "open" and r["fixed"]["nodes"] == 2_000_000
        assert (r["restarts"]["nodes"], r["restarts"]["attempts"]) == (2_000_000, 100)
        r = _row("direct", v=27, stage=stage)
        assert r["fixed"]["status"] == "open" and [m["status"] for m in r["mixed"]] == ["open"] * 10 and r["fixed_budget"] == 60_000
    rows = {r["v"]: r for r in ev.core_rows(T)}
    assert [(rows[v]["exact_found"], rows[v]["exact_runs"]) for v in (9, 15, 21, 27)] == [(22, 22), (22, 22), (0, 4), (0, 22)]
    in_readme("Stufe 0: fest 153, gemischt 10 von 10, Median 860,5 (höchstens 10 814) · Stufe 1: fest 245, Median 427 (höchstens 3 201)",
              "0 von 4: je Stufe", "0 von 22: je Stufe")
    for stage in (0, 1):
        for v in (9, 15):
            row = _row("direct", v=v, stage=stage)
            fresh = M.direct_row(v, stage)
            assert [(m["status"], m["nodes"]) for m in fresh["mixed"]] == [(m["status"], m["nodes"]) for m in row["mixed"]]


def test_ohne_vorgabe_lokalsuche():
    summaries = {r["v"]: M.local_summary(r) for r in T["local"]}
    assert summaries[9] == {"found": 5, "runs": 5, "steps_median": 4, "steps_max": 6}
    assert min(r["steps"] for r in _row("local", v=9)["runs"]) == 3
    assert summaries[15] == {"found": 5, "runs": 5, "steps_median": 216, "steps_max": 20555}
    assert summaries[21] == {"found": 0, "runs": 2, "best_cost": 4} and summaries[27] == {"found": 0, "runs": 2, "best_cost": 7}
    fresh = M.local_exact_row(15)
    assert [(r["status"], r["steps"]) for r in fresh["runs"]] == [(r["status"], r["steps"]) for r in _row("local", v=15)["runs"]]
    in_readme("5 von 5 (3 bis 6 Schritte)", "5 von 5 (Median 216, höchstens 20 555 Schritte)",
              "kleinste im Lauf erreichte Zahl überzähliger Begegnungen: 4)", "kleinste erreichte Zahl: 7)")
    for v in (21, 27):
        assert all(r["status"] != "found" for r in _row("local", v=v)["runs"])        # best_cost ist das Minimum im Lauf, nicht der Endzustand


def test_symmetriebrechung_ueber_200_seeds():
    assert (C.SYMMETRY_V, C.SYMMETRY_SEEDS, C.SYMMETRY_BUDGET) == (15, 200, 300_000)
    stage0, stage1 = T["symmetry"]
    assert [(r["stage"], r["v"], r["budget"]) for r in T["symmetry"]] == [(0, 15, 300_000), (1, 15, 300_000)]
    assert [r["seed"] for r in stage0["runs"]] == [r["seed"] for r in stage1["runs"]] == list(range(1, 201))
    assert M.symmetry_summary(stage0) == {"runs": 200, "found": 190, "missing": 10, "median": 1926.5}
    assert M.symmetry_summary(stage1) == {"runs": 200, "found": 200, "missing": 0, "median": 470.5}
    assert M.symmetry_paired(stage0, stage1) == {"better": 139, "worse": 61, "neither": 0}
    assert M.symmetry_row(1)["runs"] == stage1["runs"]                                # Stufe 1 ganz neu gerechnet
    assert M.symmetry_row(0, seeds=range(1, 41))["runs"] == stage0["runs"][:40]       # Stufe 0 als Stichprobe (--check --full: alle)
    # die ersten zehn Seeds sind die gemischten Läufe der Tabelle ohne Gruppe
    for row in T["symmetry"]:
        table = _row("direct", v=15, stage=row["stage"])["mixed"]
        assert [r["nodes"] for r in row["runs"][:10]] == [m["nodes"] for m in table]
    assert ev.symmetry_table(T) == [{"Stufe": 0, "Läufe mit Plan": "190 von 200", "Knoten im Median": "1 926,5"},
                                    {"Stufe": 1, "Läufe mit Plan": "200 von 200", "Knoten im Median": "470,5"}]
    assert "in 139 Fällen besser und in 61 schlechter" in ev.symmetry_note(T)
    in_readme("| Stufe 0 (ohne Vorgabe) | 190 von 200 | 1 926,5 |", "| Stufe 1 (Gruppen von Person 0 fest) | 200 von 200 | 470,5 |",
              "Seed gegen Seed ist Stufe 1 in 139 Fällen besser und in 61 schlechter", "von 860,5 auf 427 Knoten", "(245 statt 153)")
    assert "hilft bei 15 nicht erkennbar" not in README


FULL_EXPECTED = {("benutzt", 3): (1, "44,9 %"), ("zerlegbar", 3): (7, "33,5 % bis 33,9 %"), ("nicht zerlegbar", 3): (30, "32,3 % bis 35,4 %"),
                 ("benutzt", 4): (1, "5,2 %"), ("zerlegbar", 4): (7, "5,7 %"), ("nicht zerlegbar", 4): (30, "5,6 % bis 5,7 %")}


def test_volle_matrizen_neu_gerechnet_und_wie_in_der_readme():
    import json
    assert (C.FULL_MATRIX_V, C.FULL_MATRIX_UNRESOLVABLE, C.FULL_MATRIX_D) == (15, 30, (3, 4))
    assert json.loads(json.dumps(M.full_matrices())) == T["full"]
    for (group, d), (count, text) in FULL_EXPECTED.items():
        s = M.full_summary(T["full"], group, d)
        assert (s["matrices"], ev.share_range(s["min"], s["max"])) == (count, text), (group, d)
    # der Wert des benutzten Plans ist derselbe wie in der Pool-Tabelle; bei d = 4 liegt er unter allen anderen
    assert _row("pools", v=15, l=7, d=3)["kirkman"]["exact"] == T["full"][0]["results"]["3"]["exact"]
    assert M.full_summary(T["full"], "benutzt", 4)["max"] < min(M.full_summary(T["full"], g, 4)["min"] for g in ("zerlegbar", "nicht zerlegbar"))
    # Satz: die Summe der falsch Positiver ist in allen 38 Matrizen dieselbe
    assert len(T["full"]) == 38
    for d, total, sets in ((3, 7560, 6545), (4, 177660, 52360)):
        assert {(e["results"][str(d)]["false"], e["results"][str(d)]["sets"]) for e in T["full"]} == {(total, sets)}
        assert Fraction(total, sets) == P.mean_false_positives(35, 7, d)
    assert [r["Anzahl"] for r in ev.full_table(T)] == [1, 7, 30]
    in_readme("| der hier benutzte Rundenplan (zwei Kreise und Mitte) | 1 | 44,9 % | 5,2 % |",
              "| andere in Runden zerlegbare Systeme der Messreihe „erst System, dann Runden“ | 7 | 33,5 % bis 33,9 % | 5,7 % |",
              "| nicht in Runden zerlegbare Systeme (die ersten 30 der Messreihe) | 30 | 32,3 % bis 35,4 % | 5,6 % bis 5,7 % |",
              "in allen 38 Matrizen gleich (d = 3: 7 560 über 6 545 Mengen)")
    assert _row("pools", v=15, l=7, d=3)["kind"] == S.TWO


def test_naehe_zu_den_gierigen_matrizen_nur_unterhalb_des_vollen_plans():
    cells = [r for r in T["pools"] if r["compare"]["linear"] is not None]
    assert len(cells) == 15 and {(r["v"], r["l"]) for r in cells} == {(15, 4), (21, 7), (45, 7)}
    gap = max(abs(r["kirkman"]["exact"] / r["kirkman"]["sets"] - r["compare"]["linear"]["exact_median"]) for r in cells)
    assert 0.016 < gap < 0.0163
    in_readme("lag der benutzte Rundenplan höchstens 1,63 Prozentpunkte")        # Obergrenze aufgerundet, gemessen 1,623
    assert all(r["kirkman"]["exact"] / r["kirkman"]["sets"] == r["compare"]["linear"]["exact_median"] for r in cells if r["d"] <= 2)
    assert "irgendeiner Matrix" not in README and "gemessen lag er nahe beieinander" not in README


def test_ohne_vorgabe_cpsat():
    meta = T["cpsat"]["meta"]
    assert (meta["ortools"], meta["workers"], meta["time_limit_s"], meta["long_limit_s"]) == ("9.15.6755", 8, 60.0, 300.0)
    rows = {r["v"]: (r["cp_found"], r["cp_runs"]) for r in ev.core_rows(T)}
    assert rows == {9: (None, None), 15: (9, 9), 21: (0, 10), 27: (0, 9)}
    assert {(r["v"], r["model"], r["symmetry"]) for r in T["cpsat"]["runs"]} == {
        (v, m, s) for v in (15, 21, 27) for m, s in (("gruppe", True), ("besetzung", False), ("besetzung", True))}
    assert T["cpsat"]["long"]["v"] == 21 and T["cpsat"]["long"]["run"]["status"] == "open"
    in_readme("| 9 von 9 Läufen |", "| 0 von 10 |", "| 0 von 9 |", "OR-Tools 9.15.6755, 8 Worker")


def test_erst_system_dann_runden():
    expected = {9: (2000, 4, 4, 4, 2000), 15: (2000, 0, 2, 17, 7), 21: (300, 14, 28, 52, 0), 27: (300, 482, 542, 612, 0)}
    for v, values in expected.items():
        r = _row("system", v=v)
        assert (r["systems"], r["classes_min"], r["classes_median"], r["classes_max"], r["resolvable"]) == values
        assert r["built"] == r["systems"] and r["undecided"] == 0
    for v in (9, 15, 21):
        fresh = M.system_row(v, expected[v][0])
        assert (fresh["classes_median"], fresh["resolvable"]) == (expected[v][2], expected[v][4])
    in_readme("| 15 | 2 000 | 0 / 2 / 17 | 7 |", "| 27 | 300 | 482 / 542 / 612 | 0 |")


def test_hoechstens_einmal():
    six, twelve = AM.search(6, 2), AM.search(12, 5)
    assert not six.exists and six.n_rounds == 10 and not twelve.exists
    assert (twelve.nodes, twelve.n_rounds, twelve.compatible_first) == (43773, 15400, 1296)
    in_readme("43 773 gesetzte Runden aus 15 400 Runden, 1 296 mit der ersten verträglich", "je zwei der 10 möglichen Runden")
    expected = {(15, 6): (5, 93), (15, 7): (5, 78), (18, 6): (5, 14), (18, 7): (5, 60), (18, 8): (0, None), (21, 7): (5, 19),
                (21, 8): (5, 29), (21, 9): (5, 21959)}
    for (v, w), (found, med) in expected.items():
        s = M.local_summary(_row("atmost", v=v, w=w))
        assert (s["found"], s["runs"], s.get("steps_median")) == (found, 5, med)
    assert M.local_summary(_row("atmost", v=18, w=8))["best_cost"] == 1
    in_readme("| 15 | 6 (7) | 5 von 5 | 93 |", "| 18 | 8 (8) | 0 von 5 (kleinste erreichte Zahl überzähliger Begegnungen: 1) | – |",
              "| 21 | 9 (10) | 5 von 5 | 21 959 |")
    fresh = M.local_atmost_row(21, 8)
    assert [(r["status"], r["steps"]) for r in fresh["runs"]] == [(r["status"], r["steps"]) for r in _row("atmost", v=21, w=8)["runs"]]


STRUCTURE_EXPECTED = {
    (9, "drei"): ("found", 4, (10, 4)), (15, "drei"): ("none", 5025, None), (15, "zwei"): ("found", 9, (10, 17)),
    (21, "drei"): ("found", 2863, (10, 77.5)), (27, "drei"): ("found", 399, (10, 242.5)), (27, "zwei"): ("found", 1088, (10, 287)),
    (33, "drei"): ("found", 117168, (10, 407.5)), (39, "drei"): ("open", 400000, (10, 799.5)), (39, "zwei"): ("found", 573, (10, 2531.5)),
    (45, "drei"): ("open", 400000, (10, 662)), (51, "drei"): ("open", 400000, (10, 887.5)), (51, "zwei"): ("open", 400000, (10, 2907.5)),
    (57, "drei"): ("open", 400000, (10, 10531.5)), (63, "drei"): ("open", 400000, (10, 4764)), (63, "zwei"): ("found", 29288, (10, 1969)),
    (69, "drei"): ("open", 400000, (10, 9770.5)), (75, "drei"): ("open", 400000, (10, 1678.5)), (75, "zwei"): ("open", 400000, (10, 5261.5)),
}


def test_drehsymmetrie_tabelle():
    defined = {(r["v"], r["kind"]) for r in T["structure"] if r["defined"]}
    assert defined == set(STRUCTURE_EXPECTED)
    for (v, kind), (status, nodes, restarts) in STRUCTURE_EXPECTED.items():
        r = _row("structure", v=v, kind=kind)
        assert (r["fixed_order"]["status"], r["fixed_order"]["nodes"]) == (status, nodes), (v, kind)
        s = M.structure_summary(r)
        if restarts is None:
            assert s["empty"] == s["runs"] == 10
        else:
            assert (s["found"], s["median"]) == restarts and s["runs"] == 10, (v, kind)
    assert ev.structure_coverage(T) == (9, 75, 12, 12)
    three_max = max(M.structure_summary(r)["max"] for r in T["structure"] if r["defined"] and r["kind"] == "drei" and r["v"] >= 39)
    assert three_max == 65624
    assert all(_row("structure", v=v, kind="drei")["fixed_order"]["status"] == "open" for v in range(39, 76, 6))
    in_readme("| 39 | Budget | 10 von 10, 799,5 | 573 | 10 von 10, 2 531,5 |", "| 63 | Budget | 10 von 10, 4 764 | 29 288 | 10 von 10, 1 969 |",
              "| 75 | Budget | 10 von 10, 1 678,5 | Budget | 10 von 10, 5 261,5 |", "| 15 | **leer (vollständig, 5 025)** | 10 von 10 Läufen leer | 9 | 10 von 10, 17 |",
              "höchstens 65 624 Knoten", "von 9 bis 75 (12 Größen)", "bei 27 braucht die feste Reihenfolge hier 1 088 Knoten")


@pytest.mark.parametrize("v,kind", [(9, "drei"), (15, "drei"), (15, "zwei"), (21, "drei"), (27, "drei"), (27, "zwei"), (39, "zwei")])
def test_drehsymmetrie_zeile_neu_gerechnet(v, kind):
    stored = _row("structure", v=v, kind=kind)
    fresh = M.structure_row(v, kind)
    strip = lambda row: [(r["status"], r["nodes"], r["base"]) for r in [row["fixed_order"], *row["restarts"]]]
    assert strip(fresh) == strip(stored)


def test_falsche_bauart_und_formel():
    r = S.solve(S.build(15, S.THREE))
    assert (r.status, r.nodes) == (X.NONE, 5025)
    assert (S.solve(S.build(15, S.TWO)).nodes, S.solve(S.build(21, S.THREE)).nodes) == (9, 2863)
    for d in (2, 3, 4):
        assert len(AF.rounds(d)) == (3 ** d - 1) // 2
    in_readme("3 150 Basisrunden mit passenden Differenzen", "ist er nach 9 Knoten da", "findet die eigene Suche den Plan für 21 nach 2 863 Knoten")


POOL_TABLE = [("15 × 20 (4)", 15, 4, 2, "100 %", "100 %", "68,2 %"), ("15 × 20 (4)", 15, 4, 3, "60,0 %", "61,6 %", "30,2 %"),
              ("15 × 35 (7, voller Plan)", 15, 7, 3, "44,9 %", "nicht gebaut", "9,3 %"), ("21 × 49 (7)", 21, 7, 3, "56,7 %", "56,1 %", "24,9 %"),
              ("21 × 70 (10, voller Plan)", 21, 10, 3, "40,0 %", "nicht gebaut", "11,4 %"), ("45 × 105 (7)", 45, 7, 3, "88,5 %", "88,6 %", "69,4 %"),
              ("45 × 105 (7)", 45, 7, 5, "35,4 %", "35,6 %", "19,9 %")]


def _pct(x):
    return "100 %" if x == 1 else ev.percent(x)


@pytest.mark.parametrize("label,v,l,d,own,linear,free", POOL_TABLE)
def test_pool_tabelle(label, v, l, d, own, linear, free):
    r = _row("pools", v=v, l=l, d=d)
    assert _pct(r["kirkman"]["exact"] / r["kirkman"]["sets"]) == own
    assert (("nicht gebaut" if r["compare"]["linear"] is None else _pct(r["compare"]["linear"]["exact_median"]))) == linear
    assert _pct(r["compare"]["frei"]["exact_median"]) == free
    in_readme(f"| {label} | {d} | {own} | {linear} | {free} |")


def test_pool_zeilen_neu_gerechnet():
    kind, plan, _ = M.kts_for_pools(15)
    stored = [r for r in T["pools"] if (r["v"], r["l"]) == (15, 4) and r["d"] <= 3]
    fresh = M.pool_rows(15, 4, plan, (1, 2, 3))
    for a, b in zip(stored, fresh):
        assert a["kirkman"] == b["kirkman"] and a["formula"] == b["formula"]
        assert a["compare"]["frei"] == b["compare"]["frei"] and a["compare"]["linear"] == b["compare"]["linear"]


def test_satz_und_zahlen_der_pools():
    assert P.mean_false_positives(20, 4, 3) == Fraction(9, 19)
    assert Fraction(_row("pools", v=15, l=4, d=3)["formula"]) == Fraction(9, 19)
    assert round(_row("pools", v=15, l=4, d=3)["compare"]["frei"]["false_median"], 2) == 1.17
    samples = P.samples_from_plan(PL.ready_plan(15), 4)
    assert P.evaluate(samples, 15, 3)["exact"] == 684                     # der fertige Plan, nicht der aus der Messreihe
    for r in T["pools"]:
        if r["d"] <= 2:
            assert r["kirkman"]["exact"] == r["kirkman"]["sets"]
        if r["kirkman"]["all"]:
            assert Fraction(r["formula"]) == Fraction(r["kirkman"]["false"], r["kirkman"]["sets"])
    in_readme("genau 9/19", "etwa 1,17")
    rng = SplitMix64(1)
    assert P.random_linear(21, 5, rng) is not None


def test_kernfrage_aus_den_tabellen():
    kind, text = ev.verdict_core(ev.core_rows(T), ev.structure_coverage(T))
    assert kind == "success" and "bei 9 und 15 Personen Pläne, bei 21 und 27 in keinem gemessenen Lauf" in text
    assert "12 von 12 Größen" in text
