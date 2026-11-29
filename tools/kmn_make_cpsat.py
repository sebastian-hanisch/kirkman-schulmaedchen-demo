"""Vergleich ohne jede Gruppenvorgabe mit einem starken allgemeinen Löser, nur als vorgerechnete Zahlen: CP-SAT (OR-Tools) in zwei Darstellungen.
Die App und die Tests brauchen kein OR-Tools; dieses Skript ist der einzige Ort, der es benutzt.

* "gruppe": Variable x[Runde][Gruppe][Person] (Social-Golfer-Darstellung), je Person und Runde eine Gruppe, je Gruppe drei, jedes Paar höchstens einmal.
* "besetzung": Variable y[Runde][Dreiergruppe] (exakte Überdeckung wie in kmn_direct), je Runde und Person und je Paar genau eine.
Beide mit und ohne Symmetriebrechung (Runde 1 fest; die übrigen Runden nach dem kleinsten Partner von Person 0 geordnet), die ohne Lösungsverlust ist.
Zusätzlich ein langer Lauf der stärksten Variante bei v = 21. Jede Lösung wird gegen die Definition geprüft und gespeichert.

    python tools/kmn_make_cpsat.py          # misst neu (bis etwa 25 Minuten) und schreibt kmn_cpsat.json
    python tools/kmn_make_cpsat.py --check  # prüft jeden gespeicherten Plan (ohne OR-Tools)"""

from __future__ import annotations

import json
import sys
import time
from datetime import date
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kmn_check as CH  # noqa: E402

TARGET = ROOT / "kmn_cpsat.json"
SEEDS = (1, 2, 3)
LIMIT = 60.0
LONG_LIMIT = 300.0
WORKERS = 8
SIZES = (15, 21, 27)
MODELS = (("gruppe", True), ("besetzung", False), ("besetzung", True))


def group_model(v: int, sym: bool):
    from ortools.sat.python import cp_model
    w, g = (v - 1) // 2, v // 3
    model = cp_model.CpModel()
    x = [[[model.new_bool_var(f"x{r}_{i}_{p}") for p in range(v)] for i in range(g)] for r in range(w)]
    for r in range(w):
        for p in range(v):
            model.add_exactly_one(x[r][i][p] for i in range(g))
        for i in range(g):
            model.add(sum(x[r][i]) == 3)
    seen = {pq: [] for pq in combinations(range(v), 2)}
    for r in range(w):
        for i in range(g):
            for p, q in seen:
                z = model.new_bool_var("")
                model.add_bool_or([x[r][i][p].Not(), x[r][i][q].Not(), z])
                model.add_implication(z, x[r][i][p])
                model.add_implication(z, x[r][i][q])
                seen[p, q].append(z)
    for lst in seen.values():
        model.add_exactly_one(lst)
    if sym:
        for p in range(v):
            model.add(x[0][p // 3][p] == 1)                 # Runde 1 fest: {0,1,2}, {3,4,5}, …
        partners = []
        for r in range(1, w):
            model.add(x[r][0][0] == 1)                       # Person 0 sitzt in Gruppe 0
            lowest = model.new_int_var(3, v - 1, f"m{r}")
            chosen = [model.new_bool_var(f"min{r}_{q}") for q in range(3, v)]
            model.add_exactly_one(chosen)
            for j, q in enumerate(range(3, v)):
                model.add_implication(chosen[j], x[r][0][q])
                model.add(lowest == q).only_enforce_if(chosen[j])
                model.add(lowest < q).only_enforce_if([x[r][0][q], chosen[j].Not()])
            partners.append(lowest)
        for a, b in zip(partners, partners[1:]):
            model.add(a < b)

    def read(solver):
        return [[[p for p in range(v) if solver.value(x[r][i][p])] for i in range(g)] for r in range(w)]

    return model, read


def assignment_model(v: int, sym: bool):
    from ortools.sat.python import cp_model
    w = (v - 1) // 2
    triples = list(combinations(range(v), 3))
    model = cp_model.CpModel()
    y = {}
    for r in range(w):
        for t, triple in enumerate(triples):
            if sym and r == 0 and triple != (3 * (triple[0] // 3), 3 * (triple[0] // 3) + 1, 3 * (triple[0] // 3) + 2):
                continue
            y[r, t] = model.new_bool_var("")
    by_point = {(r, p): [] for r in range(w) for p in range(v)}
    by_pair = {pq: [] for pq in combinations(range(v), 2)}
    for (r, t), var in y.items():
        for p in triples[t]:
            by_point[r, p].append(var)
        for pq in combinations(triples[t], 2):
            by_pair[pq].append(var)
    for lst in list(by_point.values()) + list(by_pair.values()):
        model.add_exactly_one(lst)
    if sym:
        partners = []
        for r in range(1, w):
            lowest = model.new_int_var(3, v - 1, f"m{r}")
            model.add(lowest == sum(triples[t][1] * var for (rr, t), var in y.items() if rr == r and triples[t][0] == 0))
            partners.append(lowest)
        for a, b in zip(partners, partners[1:]):
            model.add(a < b)

    def read(solver):
        return [[list(triples[t]) for (rr, t), var in y.items() if rr == r and solver.value(var)] for r in range(w)]

    return model, read


def run(v: int, kind: str, sym: bool, seed: int, limit: float) -> dict:
    from ortools.sat.python import cp_model
    model, read = (group_model if kind == "gruppe" else assignment_model)(v, sym)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = limit
    solver.parameters.num_workers = WORKERS
    solver.parameters.random_seed = seed
    started = time.perf_counter()
    status = solver.solve(model)
    seconds = round(time.perf_counter() - started, 2)
    name = {cp_model.OPTIMAL: "found", cp_model.FEASIBLE: "found", cp_model.INFEASIBLE: "infeasible"}.get(status, "open")
    plan = None
    if name == "found":
        plan = read(solver)
        assert CH.is_valid(v, plan, exact=True) and len(plan) == (v - 1) // 2
    return {"seed": seed, "status": name, "seconds": seconds, "plan": plan}


def make() -> dict:
    import ortools
    data = {"meta": {"ortools": ortools.__version__, "date": date.today().isoformat(), "workers": WORKERS, "time_limit_s": LIMIT,
                     "long_limit_s": LONG_LIMIT, "note": "Mit 8 Workern nicht deterministisch; Zeiten hängen am Rechner (parallele Läufe)."},
            "runs": []}
    for v in SIZES:
        for kind, sym in MODELS:
            runs = [run(v, kind, sym, s, LIMIT) for s in SEEDS]
            data["runs"].append({"v": v, "model": kind, "symmetry": sym, "runs": runs})
            print(v, kind, "sym" if sym else "frei", [(r["status"], r["seconds"]) for r in runs], flush=True)
    data["long"] = {"v": 21, "model": "besetzung", "symmetry": True, "run": run(21, "besetzung", True, 4, LONG_LIMIT)}
    print("lang", data["long"]["run"]["status"], data["long"]["run"]["seconds"], flush=True)
    return data


def check() -> list[str]:
    data = json.loads(TARGET.read_text(encoding="utf-8"))
    problems, checked = [], 0
    rows = data["runs"] + [{**data["long"], "runs": [data["long"]["run"]]}]
    for row in rows:
        for r in row["runs"]:
            if r["plan"] is not None:
                checked += 1
                if len(r["plan"]) != (row["v"] - 1) // 2 or not CH.is_valid(row["v"], r["plan"], exact=True):
                    problems.append(f"Plan verletzt die Definition: v={row['v']} {row['model']} Seed {r['seed']}")
            elif r["status"] == "found":
                problems.append(f"gefunden ohne Plan: v={row['v']} {row['model']} Seed {r['seed']}")
    print(f"GEPRÜFT: {checked} gespeicherte Pläne, {len(problems)} Fehler")
    return problems


if __name__ == "__main__":
    if "--check" in sys.argv:
        found = check()
        for p in found:
            print(p)
        sys.exit(1 if found else 0)
    TARGET.write_text(json.dumps(make(), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", TARGET)
