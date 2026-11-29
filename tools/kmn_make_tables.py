"""Erzeugt kmn_tabellen.json (die vorgerechneten Messreihen der App) und prüft die Datei.

    python tools/kmn_make_tables.py                     # alles neu rechnen (lang); schreibt nach jedem Abschnitt
    python tools/kmn_make_tables.py --only structure    # nur einen Abschnitt neu rechnen (direct, local, atmost, system, structure, pools,
                                                        # symmetry, full)
    python tools/kmn_make_tables.py --check             # jeden gespeicherten Plan prüfen und die schnellen Zeilen neu rechnen
    python tools/kmn_make_tables.py --check --full      # alle Zeilen neu rechnen

Verglichen werden alle Zahlen außer den Sekunden; die hängen am Rechner."""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kmn_check as CH  # noqa: E402
import kmn_constants as C  # noqa: E402
import kmn_measure as M  # noqa: E402
import kmn_structure as S  # noqa: E402

TARGET = ROOT / "kmn_tabellen.json"
SECTIONS = ("direct", "local", "atmost", "system", "structure", "pools", "symmetry", "full")


def without_seconds(value):
    if isinstance(value, dict):
        return {k: without_seconds(v) for k, v in value.items() if not k.startswith("seconds")}
    if isinstance(value, list):
        return [without_seconds(v) for v in value]
    return value


def normal(value):
    return json.loads(json.dumps(value))


def make_section(name: str):
    rows = []
    if name == "direct":
        for v in (9, 15, 21, 27):
            for stage in (0, 1):
                rows.append(M.direct_row(v, stage))
                r = rows[-1]
                print("direct", v, stage, r["fixed"]["status"], r["fixed"]["nodes"], r["fixed"]["seconds"],
                      r.get("restarts", {}).get("status"), [m["status"] for m in r.get("mixed", [])].count("found"), flush=True)
    elif name == "local":
        for v in C.LOCAL_EXACT_ROWS:
            rows.append(M.local_exact_row(v))
            print("local", v, M.local_summary(rows[-1]), [r["seconds"] for r in rows[-1]["runs"]], flush=True)
    elif name == "atmost":
        for v, w in C.LOCAL_ATMOST_ROWS:
            rows.append(M.local_atmost_row(v, w))
            print("atmost", v, w, M.local_summary(rows[-1]), [r["seconds"] for r in rows[-1]["runs"]], flush=True)
    elif name == "system":
        for v, count in C.SYSTEM_ROWS.items():
            rows.append(M.system_row(v, count))
            print("system", rows[-1], flush=True)
    elif name == "structure":
        for v in C.STRUCTURE_TABLE_SIZES:
            for kind in C.KINDS:
                rows.append(M.structure_row(v, kind))
                r = rows[-1]
                if r["defined"]:
                    print("structure", v, kind, r["fixed_order"]["status"], r["fixed_order"]["nodes"], r["fixed_order"]["seconds"],
                          M.structure_summary(r), flush=True)
    elif name == "pools":
        plans = {}
        for v, l in C.POOL_TABLE_ROWS:
            if v not in plans:
                plans[v] = M.kts_for_pools(v)
            kind, plan, attempts = plans[v]
            for row in M.pool_rows(v, l, plan):
                row.update(kind=kind, attempts=attempts)
                rows.append(row)
                print("pools", v, l, row["d"], row["kirkman"], row["formula"], row["compare"], flush=True)
    elif name == "symmetry":
        for stage in (0, 1):
            rows.append(M.symmetry_row(stage))
            print("symmetry", stage, M.symmetry_summary(rows[-1]), rows[-1]["seconds"], flush=True)
        print("symmetry Seed gegen Seed", M.symmetry_paired(*rows), flush=True)
    elif name == "full":
        rows = M.full_matrices()
        for d in C.FULL_MATRIX_D:
            for group in ("benutzt", "zerlegbar", "nicht zerlegbar"):
                print("full", d, group, M.full_summary(rows, group, d), flush=True)
    return rows


def write(data: dict) -> None:
    TARGET.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def make(only=None) -> None:
    data = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else {}
    data["meta"] = {"python": platform.python_version(), "generator": "tools/kmn_make_tables.py",
                    "note": "Zahlen mit festen Seeds wiederholbar, Sekunden nicht."}
    for name in SECTIONS:
        if only and name != only:
            continue
        data[name] = make_section(name)
        write(data)
        print("Abschnitt geschrieben:", name, flush=True)


def stored_plans(data: dict):
    """Jeder gespeicherte Plan als (Herkunft, v, Plan, genau)."""
    for row in data["direct"]:
        for run in [row["fixed"], row.get("restarts", {})] + row.get("mixed", []):
            if run.get("plan") is not None:
                yield f"direct v={row['v']} Stufe {row['stage']}", row["v"], run["plan"], True
    for section in ("local", "atmost"):
        for row in data[section]:
            for run in row["runs"]:
                if run["plan"] is not None:
                    yield f"{section} v={row['v']} w={row['w']}", row["v"], run["plan"], row["w"] == (row["v"] - 1) // 2 and row["v"] % 2 == 1
    for row in data["structure"]:
        if not row["defined"]:
            continue
        m = row["v"] // 3 if row["kind"] == S.THREE else (row["v"] - 1) // 2
        copies = 3 if row["kind"] == S.THREE else 2
        for run in [row["fixed_order"]] + row["restarts"]:
            if run["base"] is not None:
                plan = S.develop(m, copies, [tuple(b) for b in run["base"]], [tuple(b) for b in run["fixed"]])
                yield f"structure v={row['v']} {row['kind']}", row["v"], plan, True


def check(full: bool = False) -> list[str]:
    data = json.loads(TARGET.read_text(encoding="utf-8"))
    problems, plans = [], 0
    for origin, v, plan, exact in stored_plans(data):
        plans += 1
        if (exact and len(plan) != (v - 1) // 2) or not CH.is_valid(v, plan, exact=exact):
            problems.append(f"Plan verletzt die Definition: {origin}")

    def compare(name, stored, fresh):
        if without_seconds(stored) != without_seconds(normal(fresh)):
            problems.append(f"abweichend: {name}")

    for row in data["direct"]:
        if full or row["v"] <= 15:
            compare(f"direct v={row['v']} {row['stage']}", row, M.direct_row(row["v"], row["stage"]))
    for row in data["local"]:
        if full or row["v"] <= 15:
            compare(f"local v={row['v']}", row, M.local_exact_row(row["v"]))
    for row in data["atmost"]:
        if full or (row["v"], row["w"]) in ((15, 7), (18, 7), (21, 8)):
            compare(f"atmost {row['v']}/{row['w']}", row, M.local_atmost_row(row["v"], row["w"]))
    for row in data["system"]:
        if full or row["v"] <= 21:
            compare(f"system v={row['v']}", row, M.system_row(row["v"], row["systems"]))
    for row in data["structure"]:
        if full or row["v"] <= 27:
            compare(f"structure v={row['v']} {row['kind']}", row, M.structure_row(row["v"], row["kind"]))
    plans_cache = {}
    for v, l in C.POOL_TABLE_ROWS:
        if not full and (v, l) not in ((15, 4), (21, 7)):
            continue
        if v not in plans_cache:
            plans_cache[v] = M.kts_for_pools(v)
        kind, plan, attempts = plans_cache[v]
        stored = [r for r in data["pools"] if (r["v"], r["l"]) == (v, l)]
        ds = tuple(r["d"] for r in stored if full or r["d"] <= 3)
        fresh = [dict(r, kind=kind, attempts=attempts) for r in M.pool_rows(v, l, plan, ds)]
        compare(f"pools {v}/{l}", [r for r in stored if r["d"] in ds], fresh)
    for row in data["symmetry"]:
        compare(f"symmetry Stufe {row['stage']}", row, M.symmetry_row(row["stage"]))
    compare("full", data["full"], M.full_matrices())
    print(f"GEPRÜFT: {plans} gespeicherte Pläne, schnelle Zeilen{' (alle)' if full else ''} neu gerechnet, {len(problems)} Fehler")
    return problems


if __name__ == "__main__":
    if "--check" in sys.argv:
        found = check(full="--full" in sys.argv)
        for p in found:
            print(p)
        sys.exit(1 if found else 0)
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    make(only)
    print("geschrieben:", TARGET)
