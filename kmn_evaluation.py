"""Kennzahlen, Berechnungen der Experimente und die Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text) aus gerechneten Werten; die App ruft
st.<Art>(Text), tests/test_verdicts.py prüft jeden Zweig und jede Zahl im Text an handgesetzten Werten."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import kmn_affine as AF
import kmn_atmost as AM
import kmn_check as CH
import kmn_constants as C
import kmn_direct as DR
import kmn_exact as X
import kmn_local as L
import kmn_measure as M
import kmn_plans as PL
import kmn_pools as P
import kmn_restart as RS
import kmn_structure as S
from kmn_rng import SplitMix64

TABLES = Path(__file__).resolve().parent / "kmn_tabellen.json"
CPSAT = Path(__file__).resolve().parent / "kmn_cpsat.json"


def num(x) -> str:
    """Ganze Zahl mit geschütztem Tausenderabstand; Kommazahlen mit Dezimalkomma."""
    if isinstance(x, float) and not x.is_integer():
        return f"{x:,.1f}".replace(",", " ").replace(".", ",")
    return f"{int(x):,}".replace(",", " ")


def percent(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


def plural(count, one: str, many: str) -> str:
    return one if count == 1 else many


def load_tables() -> dict:
    """Die eigenen Messreihen und der vorgerechnete CP-SAT-Vergleich (Schlüssel "cpsat")."""
    tables = json.loads(TABLES.read_text(encoding="utf-8"))
    tables["cpsat"] = json.loads(CPSAT.read_text(encoding="utf-8"))
    return tables


# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------

def verdict_progress(v: int, day: int, rounds: int, open_pairs: int) -> tuple[str, str]:
    total = v * (v - 1) // 2
    if open_pairs == 0:
        return "success", f"Nach {day} von {rounds} Runden ist jedes der {num(total)} Paare genau einmal erreicht."
    return "info", f"Noch {num(open_pairs)} von {num(total)} Paaren offen (nach {day} von {rounds} Runden)."


# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class AtMostAnswer:
    v: int
    w: int
    answer: str                  # "yes" | "no" | "unknown"
    plan: list | None
    source: str                  # woher der Plan bzw. das Nein stammt
    nodes: int | None
    steps: int | None


def parse_case(case: str) -> tuple[int, int]:
    v, w = case.split("/")
    return int(v), int(w)


def atmost_answer(v: int, w: int, seed: int) -> AtMostAnswer:
    """Die drei Antworten: vollständig für v <= 12; Teilmenge eines fertigen Kirkman-Plans für 15 und 21; sonst Lokalsuche mit Budget."""
    if v <= AM.MAX_V:
        r = AM.search(v, w)
        if r.exists:
            return AtMostAnswer(v, w, "yes", r.plan, "vollständige Suche", r.nodes, None)
        return AtMostAnswer(v, w, "no", None, "vollständige Suche", r.nodes, None)
    if v in PL.SIZES and w <= (v - 1) // 2:
        return AtMostAnswer(v, w, "yes", PL.ready_plan(v)[:w], f"die ersten {w} Runden des fertigen Kirkman-Plans", None, None)
    r = L.tabu(v, w, C.LOCAL_ATMOST_STEPS, seed)
    if r.status == "found":
        return AtMostAnswer(v, w, "yes", r.plan, "Lokalsuche", None, r.steps)
    return AtMostAnswer(v, w, "unknown", None, "Lokalsuche", None, r.steps)


def bound_text(v: int) -> str:
    bound = CH.counting_bound(v)
    head = f"Zählschranke: Jede Person trifft je Runde zwei neue, also höchstens {bound} Runden."
    if CH.exact_possible_by_counting(v):
        return head + f" Bei {bound} Runden träfe sich jedes Paar genau einmal."
    return head + f" „Genau einmal“ schließt schon das Zählen aus: (v − 1)/2 = {num((v - 1) / 2)} ist keine ganze Zahl."


def verdict_atmost(answer: str, v: int, w: int, source: str, nodes, steps) -> tuple[str, str]:
    if answer == "yes":
        extra = f", {num(steps)} Schritte" if steps is not None else ""
        return "success", f"**Gibt es:** {w} {plural(w, 'Runde', 'Runden')} für {v} Personen (unten der Plan; {source}{extra})."
    if answer == "no":
        if nodes == 0:
            why = "keine zweite Runde ist mit der ersten verträglich"
        else:
            why = f"{num(nodes)} gesetzte Runden"
        return "warning", f"**Gibt es nicht:** {w} Runden für {v} Personen (vollständig durchsucht, {why})."
    text = f"**In diesem Lauf nicht gefunden** ({source}, {num(steps)} Schritte): offen für diese Seite."
    if (v, w) == (18, 8):
        text += " Laut Literatur gibt es 8 Runden (Nearly Kirkman; Originalarbeiten nicht gelesen); hier ist keiner gebaut."
    return "info", text


# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------

def budget_for(method: str, v: int, level: int) -> int:
    table = {"exakt0": C.EXACT_BUDGETS, "exakt1": C.EXACT_BUDGETS, "lokal": C.LOCAL_BUDGETS, "system": C.SYSTEM_BUDGETS}[method]
    return table[v][level - 1]


@dataclass(frozen=True)
class OpenResult:
    method: str
    v: int
    budget: int
    status: str             # found / none / open
    count: int              # Knoten, Schritte oder Systeme
    plan: list | None
    best_cost: int | None = None
    resolvable_classes: tuple[int, ...] = ()


def run_open(method: str, v: int, budget: int, seed: int) -> OpenResult:
    if method in ("exakt0", "exakt1"):
        direct = DR.build(v, break_symmetry=method == "exakt1")
        r = DR.solve(direct, budget=budget, order_seed=seed)
        return OpenResult(method, v, budget, r.status, r.nodes, r.plan)
    if method == "lokal":
        r = L.tabu(v, (v - 1) // 2, budget, seed)
        status = X.FOUND if r.status == "found" else X.OPEN
        return OpenResult(method, v, budget, status, r.steps, r.plan, best_cost=r.best_cost)
    if method == "system":
        classes = []
        for i in range(budget):
            r = M.try_system(v, M.system_seed(v, seed * 1000 + i))
            classes.append(r["classes"])
            if r["status"] == X.FOUND:
                return OpenResult(method, v, budget, X.FOUND, i + 1, r["plan"], resolvable_classes=tuple(classes))
        return OpenResult(method, v, budget, X.OPEN, budget, None, resolvable_classes=tuple(classes))
    raise ValueError(method)


UNIT_DATIVE = {"Knoten": ("Knoten", "Knoten"), "Schritte": ("Schritt", "Schritten"), "Systeme": ("System", "Systemen")}


def verdict_open(method: str, status: str, count: int, budget: int, best_cost=None) -> tuple[str, str]:
    one, many = UNIT_DATIVE[C.UNITS[method]]
    if status == X.FOUND:
        if method == "system":
            return "success", f"Plan im {num(count)}. gewürfelten System: Es zerfällt in Runden."
        return "success", f"Plan nach {num(count)} {plural(count, one, many)}."
    if status == X.NONE:
        return "warning", f"Vollständig durchsucht ({num(count)} {many}): In dieser Darstellung gibt es keinen Plan."
    if method == "system":
        return "info", f"In {num(budget)} gewürfelten {plural(budget, one, many)} zerfiel keines in Runden: keine Antwort."
    text = f"Budget von {num(budget)} {plural(budget, one, many)} erreicht: keine Antwort."
    if method == "lokal":
        text += f" Am wenigsten überzählige Begegnungen: {best_cost}."
    return "info", text


def verdict_symmetry(stage0_status: str, stage0_nodes: int, stage1_status: str, stage1_nodes: int) -> tuple[str, str]:
    if stage1_status == X.FOUND and (stage0_status != X.FOUND or stage1_nodes < stage0_nodes):
        other = f"{num(stage0_nodes)} Knoten" if stage0_status == X.FOUND else "keine Antwort im selben Budget"
        return "info", f"Stufe 1 hilft in diesem Lauf: {num(stage1_nodes)} Knoten, Stufe 0: {other}. Das ist ein einzelner Lauf, keine Regel."
    return "info", ("In diesem Lauf bringt Stufe 1 keinen erkennbaren Vorteil (gleiches Budget, gleicher Zufalls-Seed). Das ist ein einzelner Lauf, "
                    "keine Regel.")


def symmetry_table(tables: dict) -> list[dict]:
    """Je Stufe eine Zeile der vorgerechneten Läufe bei 15 Personen."""
    rows = []
    for row in tables["symmetry"]:
        s = M.symmetry_summary(row)
        rows.append({"Stufe": row["stage"], "Läufe mit Plan": f"{s['found']} von {s['runs']}", "Knoten im Median": num(s["median"])})
    return rows


def symmetry_note(tables: dict) -> str:
    stage0, stage1 = tables["symmetry"]
    paired = M.symmetry_paired(stage0, stage1)
    return (f"{C.SYMMETRY_V} Personen, Zufalls-Seeds 1 bis {len(stage0['runs'])} mischen die Reihenfolge, je Lauf höchstens "
            f"{num(stage0['budget'])} Knoten; Läufe ohne Plan zählen im Median mit den Knoten bis zum Budget. Nicht in jedem Fall hilft Stufe 1: "
            f"Seed gegen Seed ist sie in {paired['better']} Fällen besser und in {paired['worse']} schlechter (gleicher Seed heißt nicht gleiche "
            "Reihenfolge, weil die Stufen verschiedene Optionslisten mischen). In der festen Reihenfolge braucht sie mehr Knoten.")


# --- Experiment 4 ------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class StructureRun:
    status: str
    nodes: int
    attempts: tuple[int, ...]
    result: S.StructureResult | None


def run_structure(v: int, kind: str, restarts: str, budget: int, seed: int) -> StructureRun:
    structure = S.build(v, kind)
    if restarts == "ohne":
        res = X.solve(structure.n_items, structure.masks, budget=budget)
        result = S.interpret(structure, res)
        return StructureRun(res.status, res.nodes, (res.nodes,), result)
    attempts = max(1, budget // C.LIVE_PER_ATTEMPT)
    r = RS.run(structure.n_items, structure.masks, min(budget, C.LIVE_PER_ATTEMPT), attempts, seed)
    result = None if r.solution is None else S.interpret(structure, r.solution)
    return StructureRun(r.status, r.nodes, r.attempts, result)


def verdict_structure(status: str, nodes: int, attempts: int, restarts: str, budget: int, kind: str) -> tuple[str, str]:
    name = S.KIND_NAMES[kind]
    if status == X.FOUND:
        return "success", (f"Plan nach {num(nodes)} Knoten in {attempts} {plural(attempts, 'Anlauf', 'Anläufen')}; gesucht wurden nur die "
                           "Basisblöcke, der Rest entsteht durch Drehen.")
    if status == X.NONE:
        return "warning", f"In der Bauart „{name}“ gibt es keinen Plan (vollständig durchsucht). Über andere Bauarten sagt das nichts."
    if restarts == "ohne":
        return "info", f"Budget von {num(budget)} Knoten erreicht: keine Antwort. Gleiches Budget, andere Verteilung: mit Neustarts probieren."
    return "info", f"Budget von {num(budget)} Knoten in {attempts} {plural(attempts, 'Anlauf', 'Anläufen')} erreicht: keine Antwort."


# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------

def trap_case(v: int, kind: str):
    """(Grund des Zählarguments oder None, Ergebnis der vollständigen Suche oder None)."""
    reason = S.definable(v, kind)
    if reason:
        return reason, None
    return None, S.solve(S.build(v, kind))


def verdict_trap(defined: bool, status, nodes) -> tuple[str, str]:
    if not defined:
        return "warning", "**In dieser Bauart gibt es keinen Plan** (Zählargument). Den Plan gibt es trotzdem."
    if status == X.NONE:
        return "warning", f"**In dieser Bauart gibt es keinen Plan** (vollständig durchsucht, {num(nodes)} Knoten). Den Plan gibt es trotzdem."
    if status == X.FOUND:
        return "success", f"Hier passt die Bauart (Plan nach {num(nodes)} Knoten); das sagt nichts über die andere."
    return "info", "Nicht entschieden."


# --- Experiment 6 ------------------------------------------------------------------------------------------------------------------------------

def pool_table_row(tables: dict, matrix: str, d: int) -> dict:
    v, l = C.MATRICES[matrix]
    return next(r for r in tables["pools"] if (r["v"], r["l"], r["d"]) == (v, l, d))


FULL_GROUP_LABELS = {
    "benutzt": "der hier benutzte Rundenplan",
    "zerlegbar": "andere in Runden zerlegbare Systeme der Messreihe",
    "nicht zerlegbar": "nicht in Runden zerlegbare Systeme (die ersten der Messreihe)",
}


def share_range(low: float, high: float) -> str:
    """Ein Anteil oder, wenn die gerundeten Enden verschieden sind, die Spanne."""
    return percent(low) if percent(low) == percent(high) else f"{percent(low)} bis {percent(high)}"


def full_table(tables: dict) -> list[dict]:
    """Volle 15 × 35-Matrizen: je Herkunft die Spanne der exakt erkannten Positivmengen."""
    rows = []
    for group, label in FULL_GROUP_LABELS.items():
        row = {"volle Matrix 15 × 35": label}
        for d in C.FULL_MATRIX_D:
            s = M.full_summary(tables["full"], group, d)
            row["Anzahl"] = s["matrices"]
            row[f"exakt, d = {d}"] = share_range(s["min"], s["max"])
        rows.append(row)
    return rows


def verdict_pools(d: int, exact_share: float, free_share, mean_false: float) -> tuple[str, str]:
    required = " Das ist nicht das RT-PCR-Verfahren des Papiers."
    if d <= 2:
        return "success", ("**Immer exakt** (bewiesen für ja/nein ohne Fehler und genau so viele positive Proben): Zwei andere Proben können "
                           "höchstens zwei der drei Pools einer Probe treffen." + required)
    if free_share is None:
        compare = "Ein Vergleich mit zufälligen Matrizen fehlt hier."
    elif exact_share > free_share:
        compare = (f"Zufällige Matrizen mit nur gleich vollen Pools erreichen im Median {percent(free_share)}: Der hier benutzte Rundenplan ist "
                   "besser.")
    else:
        compare = (f"Zufällige Matrizen mit nur gleich vollen Pools erreichen im Median {percent(free_share)}: kein Vorteil des hier benutzten "
                   "Rundenplans.")
    mean_text = f"{mean_false:.2f}".replace(".", ",")
    return "info", (f"{percent(exact_share)} der Positivmengen exakt erkannt. {compare} Die mittlere Zahl falsch Positiver ({mean_text}) ist in "
                    "jeder Matrix dieser Größe dieselbe, in der jede Probe in drei Pools ist, alle Pools gleich voll sind und je zwei Proben "
                    "höchstens einen Pool teilen." + required)


# --- Kernfrage (vorgerechnet) ------------------------------------------------------------------------------------------------------------------

def direct_found(row: dict) -> tuple[int, int]:
    """(erfolgreiche Läufe, Läufe) einer Zeile der exakten Überdeckung ohne Vorgabe; ein Neustartlauf zählt als ein Lauf."""
    runs = [row["fixed"]] + row.get("mixed", []) + ([row["restarts"]] if "restarts" in row else [])
    return sum(r["status"] == X.FOUND for r in runs), len(runs)


def core_rows(tables: dict) -> list[dict]:
    rows = []
    for v in (9, 15, 21, 27):
        exact = [direct_found(r) for r in tables["direct"] if r["v"] == v]
        local = M.local_summary(next(r for r in tables["local"] if r["v"] == v))
        system = next(r for r in tables["system"] if r["v"] == v)
        cp_runs = [r for row in tables["cpsat"]["runs"] if row["v"] == v for r in row["runs"]]
        if tables["cpsat"]["long"]["v"] == v:
            cp_runs.append(tables["cpsat"]["long"]["run"])
        structure = [M.structure_summary(r) for r in tables["structure"] if r["v"] == v and r["defined"]]
        best = max(structure, key=lambda s: s["found"])
        rows.append({"v": v, "exact_found": sum(f for f, _ in exact), "exact_runs": sum(n for _, n in exact),
                     "local_found": local["found"], "local_runs": local["runs"],
                     "system_found": system["resolvable"], "systems": system["built"],
                     "cp_found": sum(r["status"] == X.FOUND for r in cp_runs) if cp_runs else None, "cp_runs": len(cp_runs) or None,
                     "structure_found": best["found"], "structure_runs": best["runs"]})
    return rows


def structure_coverage(tables: dict) -> tuple[int, int, int, int]:
    """(kleinstes v, größtes v, Größen mit mindestens einer Bauart in allen Läufen gefunden, Größen insgesamt)."""
    sizes = sorted({r["v"] for r in tables["structure"]})
    full = 0
    for v in sizes:
        summaries = [M.structure_summary(r) for r in tables["structure"] if r["v"] == v and r["defined"]]
        full += any(s["found"] == s["runs"] for s in summaries)
    return sizes[0], sizes[-1], full, len(sizes)


def own_without_hint(row: dict) -> int:
    return row["exact_found"] + row["local_found"] + row["system_found"]


def enumeration(values) -> str:
    items = [str(v) for v in values]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " und " + items[-1]


def verdict_core(rows: list[dict], coverage) -> tuple[str, str]:
    by_v = {r["v"]: r for r in rows}
    solved = [v for v, r in by_v.items() if own_without_hint(r) > 0]
    unsolved = [v for v, r in by_v.items() if own_without_hint(r) == 0]
    text = (f"**Ohne Vorgabe** fanden die eigenen Verfahren (exakte Überdeckung, Lokalsuche, „erst das System, dann die Runden“) bei "
            f"{enumeration(solved)} Personen Pläne")
    text += f", bei {enumeration(unsolved)} in keinem gemessenen Lauf." if unsolved else "."
    cp_parts = [f"{v}: {r['cp_found']} von {r['cp_runs']}" for v, r in by_v.items() if r["cp_runs"]]
    if cp_parts:
        text += f" CP-SAT ohne Gruppe (Läufe mit Plan): {'; '.join(cp_parts)}."
    low, high, full, sizes = coverage
    text += (f" **Mit vorgegebener Drehsymmetrie** in passender Bauart fand dieselbe exakte Überdeckung mit Neustarts für {full} von {sizes} "
             f"Größen v ≡ 3 (mod 6) von {low} bis {high} in allen Läufen einen Plan.")
    kind = "success" if full == sizes and unsolved else "info"
    return kind, text


def affine_plan(v: int):
    d = AF.dimension_of(v)
    return AF.rounds(d)


def draw_case(samples, d: int, seed: int) -> tuple[list[int], list[int]]:
    """Ein gezogener Fall: d positive Proben und die Proben, die COMP für positiv hält."""
    positives = P.draw_subset(len(samples), d, SplitMix64(seed))
    return positives, P.comp(samples, positives)
