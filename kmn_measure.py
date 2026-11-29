"""Die eingefrorenen Messreihen: je eine Funktion je Tabellenzeile. Das Erzeugerskript tools/kmn_make_tables.py ruft sie auf, `--check` und die Tests
rechnen einzelne Zeilen damit neu. Alle Zahlen sind mit den festen Seeds wiederholbar, Sekunden nicht. Nur Standardbibliothek."""

from __future__ import annotations

import time
from statistics import median

import kmn_check as CH
import kmn_constants as C
import kmn_direct as DR
import kmn_exact as X
import kmn_local as L
import kmn_pools as P
import kmn_restart as RS
import kmn_structure as S
import kmn_sts as STS
from kmn_rng import SplitMix64


def _timed(f):
    started = time.perf_counter()
    result = f()
    return result, round(time.perf_counter() - started, 2)


# --- ohne Vorgabe: exakte Überdeckung -------------------------------------------------------------------------------------------------------------

def direct_fixed(direct, budget: int) -> dict:
    r, seconds = _timed(lambda: DR.solve(direct, budget=budget))
    return {"status": r.status, "nodes": r.nodes, "plan": r.plan, "seconds": seconds}


def direct_mixed(direct, budget: int, seeds) -> list[dict]:
    out = []
    for seed in seeds:
        r, seconds = _timed(lambda: DR.solve(direct, budget=budget, order_seed=seed))
        out.append({"seed": seed, "status": r.status, "nodes": r.nodes, "plan": r.plan, "seconds": seconds})
    return out


def direct_restarts(direct, attempts: int, per_attempt: int, base_seed: int) -> dict:
    r, seconds = _timed(lambda: RS.run(direct.n_items, direct.masks, per_attempt, attempts, base_seed))
    plan = None if r.solution is None else DR.plan_from(direct, r.solution.solutions[0]) if r.status == X.FOUND else None
    if plan is not None and not CH.is_valid(direct.v, plan, exact=True):
        raise ValueError("Plan verletzt die Definition")
    return {"status": r.status, "nodes": r.nodes, "attempts": len(r.attempts), "plan": plan, "seconds": seconds}


def direct_row(v: int, stage: int) -> dict:
    direct = DR.build(v, break_symmetry=bool(stage))
    row = {"v": v, "stage": stage, "options": len(direct.masks)}
    if v == 21:
        row["fixed"] = direct_fixed(direct, C.DIRECT_LONG_BUDGET)
        row["fixed_budget"] = C.DIRECT_LONG_BUDGET
        row["restarts"] = direct_restarts(direct, *C.DIRECT_RESTARTS, base_seed=2690)
        row["restart_plan"] = list(C.DIRECT_RESTARTS)
    else:
        budget = C.DIRECT_27_BUDGET if v == 27 else C.DIRECT_SMALL_BUDGET
        row["fixed"] = direct_fixed(direct, budget)
        row["fixed_budget"] = budget
        row["mixed"] = direct_mixed(direct, budget, range(1, 11))
    return row


# --- Symmetriebrechung bei 15 Personen: viele Seeds -------------------------------------------------------------------------------------------------

def symmetry_run(direct, seed: int, budget: int) -> dict:
    """Ein Lauf der exakten Überdeckung mit gemischter Reihenfolge."""
    r = DR.solve(direct, budget=budget, order_seed=seed)
    return {"seed": seed, "status": r.status, "nodes": r.nodes}


def symmetry_row(stage: int, seeds=range(1, C.SYMMETRY_SEEDS + 1), budget: int = C.SYMMETRY_BUDGET, v: int = C.SYMMETRY_V) -> dict:
    """Eine Stufe (0 ohne, 1 mit Symmetriebrechung) über feste Zufalls-Seeds, Budget je Lauf in Knoten."""
    direct = DR.build(v, break_symmetry=bool(stage))
    runs, seconds = _timed(lambda: [symmetry_run(direct, seed, budget) for seed in seeds])
    return {"v": v, "stage": stage, "budget": budget, "runs": runs, "seconds": seconds}


def symmetry_summary(row: dict) -> dict:
    """Läufe ohne Plan zählen im Median mit den Knoten bis zum Budget."""
    found = sum(r["status"] == X.FOUND for r in row["runs"])
    return {"runs": len(row["runs"]), "found": found, "missing": len(row["runs"]) - found, "median": median(r["nodes"] for r in row["runs"])}


def run_is_better(a: dict, b: dict) -> bool:
    """Lauf a ist besser als Lauf b: a hat einen Plan, und b hat keinen oder braucht mehr Knoten."""
    return a["status"] == X.FOUND and (b["status"] != X.FOUND or a["nodes"] < b["nodes"])


def symmetry_paired(stage0: dict, stage1: dict) -> dict:
    """Seed gegen Seed: in wie vielen Fällen ist Stufe 1 besser, schlechter oder keins von beiden. Gleicher Seed heißt nicht gleiche Reihenfolge,
    weil die zwei Stufen verschiedene Optionslisten mischen."""
    pairs = list(zip(stage0["runs"], stage1["runs"], strict=True))
    if any(a["seed"] != b["seed"] for a, b in pairs):
        raise ValueError("die Zeilen haben verschiedene Seeds")
    better = sum(run_is_better(b, a) for a, b in pairs)
    worse = sum(run_is_better(a, b) for a, b in pairs)
    return {"better": better, "worse": worse, "neither": len(pairs) - better - worse}


# --- ohne Vorgabe: Lokalsuche ---------------------------------------------------------------------------------------------------------------------

def local_runs(v: int, w: int, runs: int, steps: int, base_seed: int) -> list[dict]:
    out = []
    for i in range(1, runs + 1):
        r, seconds = _timed(lambda: L.tabu(v, w, steps, base_seed + i))
        out.append({"seed": base_seed + i, "status": r.status, "steps": r.steps, "best_cost": r.best_cost, "restarts": r.restarts,
                    "plan": r.plan, "seconds": seconds})
    return out


def local_exact_row(v: int) -> dict:
    runs, steps = C.LOCAL_EXACT_ROWS[v]
    return {"v": v, "w": (v - 1) // 2, "budget": steps, "runs": local_runs(v, (v - 1) // 2, runs, steps, C.LOCAL_EXACT_BASE)}


def local_atmost_row(v: int, w: int) -> dict:
    return {"v": v, "w": w, "budget": C.LOCAL_ATMOST_BUDGET,
            "runs": local_runs(v, w, C.LOCAL_ATMOST_RUNS, C.LOCAL_ATMOST_BUDGET, C.LOCAL_ATMOST_BASE)}


def local_summary(row: dict) -> dict:
    hits = [r for r in row["runs"] if r["status"] == "found"]
    misses = [r for r in row["runs"] if r["status"] != "found"]
    out = {"found": len(hits), "runs": len(row["runs"])}
    if hits:
        out["steps_median"] = median(r["steps"] for r in hits)
        out["steps_max"] = max(r["steps"] for r in hits)
    if misses:
        out["best_cost"] = min(r["best_cost"] for r in misses)
    return out


# --- erst das System, dann die Runden --------------------------------------------------------------------------------------------------------------

def system_seed(v: int, index: int) -> int:
    return C.SYSTEM_BASE + v * 10_000 + index


def try_system(v: int, seed: int) -> dict:
    """Ein gewürfeltes System: Zahl der Parallelklassen und ob es in Runden zerfällt."""
    blocks = STS.stinson(v, SplitMix64(seed))
    if blocks is None:
        return {"built": False, "classes": 0, "status": "open", "plan": None}
    classes = STS.parallel_classes(v, blocks)
    status, plan = STS.resolve(v, blocks, classes)
    return {"built": True, "classes": len(classes), "status": status, "plan": plan}


def system_row(v: int, count: int) -> dict:
    numbers, resolvable, built, open_count = [], 0, 0, 0
    started = time.perf_counter()
    for i in range(count):
        r = try_system(v, system_seed(v, i))
        if not r["built"]:
            continue
        built += 1
        numbers.append(r["classes"])
        resolvable += r["status"] == X.FOUND
        open_count += r["status"] == X.OPEN
    return {"v": v, "systems": count, "built": built, "classes_min": min(numbers), "classes_median": median(numbers),
            "classes_max": max(numbers), "resolvable": resolvable, "undecided": open_count,
            "seconds": round(time.perf_counter() - started, 1)}


# --- mit Drehsymmetrie ------------------------------------------------------------------------------------------------------------------------------

def structure_run(structure, base_seed: int) -> dict:
    attempts, per_attempt = C.STRUCTURE_RESTARTS
    r, seconds = _timed(lambda: RS.run(structure.n_items, structure.masks, per_attempt, attempts, base_seed))
    result = S.interpret(structure, r.solution) if r.status == X.FOUND else None
    return {"seed": base_seed, "status": r.status, "nodes": r.nodes, "attempts": len(r.attempts),
            "base": None if result is None else [list(b) for b in result.base_round],
            "fixed": None if result is None else [list(b) for b in result.fixed_blocks], "seconds": seconds}


def structure_fixed(structure) -> dict:
    result, seconds = _timed(lambda: S.solve(structure, budget=C.STRUCTURE_FIXED_BUDGET))
    return {"status": result.status, "nodes": result.nodes,
            "base": None if result.base_round is None else [list(b) for b in result.base_round],
            "fixed": None if result.fixed_blocks is None else [list(b) for b in result.fixed_blocks], "seconds": seconds}


def structure_row(v: int, kind: str, runs: int = C.STRUCTURE_RUNS) -> dict:
    reason = S.definable(v, kind)
    if reason:
        return {"v": v, "kind": kind, "defined": False}
    structure = S.build(v, kind)
    row = {"v": v, "kind": kind, "defined": True, "options": len(structure.masks), "items": structure.n_items,
           "fixed_order": structure_fixed(structure), "restarts": []}
    for run in range(1, runs + 1):
        row["restarts"].append(structure_run(structure, run))
        if row["restarts"][-1]["status"] == X.NONE:
            row["restarts"] += [dict(row["restarts"][-1], seed=s) for s in range(run + 1, runs + 1)]    # leer bleibt leer
            break
    return row


def structure_summary(row: dict) -> dict:
    hits = [r for r in row["restarts"] if r["status"] == X.FOUND]
    out = {"found": len(hits), "runs": len(row["restarts"]), "empty": sum(r["status"] == X.NONE for r in row["restarts"])}
    if hits:
        out.update(median=median(r["nodes"] for r in hits), max=max(r["nodes"] for r in hits),
                   seconds_median=median(r["seconds"] for r in hits))
    return out


# --- Mischproben ------------------------------------------------------------------------------------------------------------------------------------

def kts_for_pools(v: int):
    """Ein Rundenplan für v Pools aus einer Drehsymmetrie (Bauart, Plan, Zahl der Anläufe), mit festen Seeds."""
    for kind in (S.THREE, S.TWO):
        if S.definable(v, kind):
            continue
        structure = S.build(v, kind)
        for attempt in range(400):
            result = S.solve(structure, budget=20_000, order_seed=C.POOL_KTS_BASE + attempt)
            if result.status == X.FOUND:
                return kind, result.plan, attempt + 1
            if result.status == X.NONE:
                break
    raise ValueError(f"kein Plan für {v}")


def pool_row(v: int, l: int, plan, d: int) -> dict:
    """Für d positive Proben: der Rundenplan gegen Vergleichsmatrizen gleicher Größe."""
    samples = P.samples_from_plan(plan, l)
    b = len(samples)
    total = P.number_of_sets(b, d)
    sample = None if total <= P.ALL_LIMIT else C.POOL_SAMPLE
    own = P.evaluate(samples, v, d, sample, SplitMix64(C.POOL_SAMPLE_BASE + d))
    row = {"v": v, "l": l, "d": d, "samples": b, "kirkman": own, "formula": str(P.mean_false_positives(b, l, d)), "compare": {}}
    for kind in C.COMPARE_CHOICES:
        if kind == "linear" and not P.linear_buildable(v, l):
            row["compare"][kind] = None
            continue
        results = []
        for s in range(C.POOL_COMPARE_MATRICES):
            rng = SplitMix64(C.POOL_COMPARE_BASE + 100 * v + 10 * l + s)
            matrix = (P.random_linear if kind == "linear" else P.random_free)(v, l, rng)
            if matrix is None:
                continue
            compare_sample = None if total <= C.POOL_COMPARE_SAMPLE else C.POOL_COMPARE_SAMPLE
            results.append(P.evaluate(matrix, v, d, compare_sample, SplitMix64(C.POOL_COMPARE_SAMPLE_BASE + s)))
        if not results:
            row["compare"][kind] = None
            continue
        row["compare"][kind] = {"matrices": len(results), "sets": results[0]["sets"], "all": results[0]["all"],
                                "exact_median": median(r["exact"] / r["sets"] for r in results),
                                "false_median": median(r["false"] / r["sets"] for r in results)}
    return row


def pool_rows(v: int, l: int, plan=None, ds=C.POOL_TABLE_D) -> list[dict]:
    plan = kts_for_pools(v)[1] if plan is None else plan
    return [pool_row(v, l, plan, d) for d in ds]


# --- Mischproben: volle Matrizen verschiedener Herkunft ----------------------------------------------------------------------------------------------

def series_systems(v: int, count: int, unresolvable: int):
    """Aus den gewürfelten Systemen der Messreihe „erst System, dann Runden“ (Seeds system_seed(v, i), i < count): alle in Runden zerlegbaren und
    die ersten `unresolvable` nicht zerlegbaren, je als (Nummer, Gruppen). Ein nicht gebautes oder unentschiedenes System zählt zu keinem."""
    yes, no = [], []
    for i in range(count):
        blocks = STS.stinson(v, SplitMix64(system_seed(v, i)))
        if blocks is None:
            continue
        status, _plan = STS.resolve(v, blocks, STS.parallel_classes(v, blocks))
        if status == X.FOUND:
            yes.append((i, blocks))
        elif status == X.NONE and len(no) < unresolvable:
            no.append((i, blocks))
    return yes, no


def is_full_matrix(samples, v: int) -> bool:
    """Voll: v(v−1)/6 Proben aus je drei Pools, jeder Pool in (v−1)/2 Proben, zwei Proben höchstens ein gemeinsamer Pool."""
    return (len(samples) == v * (v - 1) // 6 and all(len(set(s)) == 3 for s in samples)
            and P.pool_sizes(samples, v) == [(v - 1) // 2] * v and P.is_linear(samples))


def full_matrix_entry(group: str, index, samples, v: int, ds=C.FULL_MATRIX_D) -> dict:
    """Eine volle Matrix: für jedes d werden alle Positivmengen gezählt."""
    if not is_full_matrix(samples, v):
        raise ValueError("keine volle Matrix mit höchstens einem gemeinsamen Pool")
    results = {str(d): P.evaluate(samples, v, d) for d in ds}
    return {"group": group, "index": index, "results": {d: {k: r[k] for k in ("exact", "false", "sets")} for d, r in results.items()}}


def full_matrices(v: int = C.FULL_MATRIX_V) -> list[dict]:
    """Der benutzte Rundenplan, die anderen in Runden zerlegbaren und nicht zerlegbare Systeme der Messreihe, alle als volle Matrix."""
    plan = kts_for_pools(v)[1]
    entries = [full_matrix_entry("benutzt", None, P.samples_from_plan(plan, (v - 1) // 2), v)]
    yes, no = series_systems(v, C.SYSTEM_ROWS[v], C.FULL_MATRIX_UNRESOLVABLE)
    entries += [full_matrix_entry("zerlegbar", i, blocks, v) for i, blocks in yes]
    entries += [full_matrix_entry("nicht zerlegbar", i, blocks, v) for i, blocks in no]
    return entries


def full_summary(entries: list[dict], group: str, d: int) -> dict:
    """Je Gruppe: Zahl der Matrizen, kleinster und größter Anteil exakter Positivmengen und die vorkommenden Summen falsch Positiver."""
    rows = [e["results"][str(d)] for e in entries if e["group"] == group]
    shares = [r["exact"] / r["sets"] for r in rows]
    return {"matrices": len(rows), "min": min(shares), "max": max(shares), "false": sorted({r["false"] for r in rows}), "sets": rows[0]["sets"]}
