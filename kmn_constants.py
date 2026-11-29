"""Konstanten: Regler-Grenzen, Auswahllisten, Budgets, feste Annahmen der Messreihen, Farben und Presets.

Live-Budgets: so gewählt, dass eine Rechnung je Eingabe etwa höchstens 2 Sekunden dauert (einmal mit dem Laufzeit-venv gemessen). Wo die Rechnung je
Knoten oder Schritt teurer wird (größere v), sind die Stufen kleiner."""

DEFAULT_SEED, SEED_MAX = 35, 999999

# Experiment 1
READY_SIZES = (9, 15, 21)

# Experiment 2: (Personen, Runden)
CASES_ATMOST = ("6/1", "6/2", "12/4", "12/5", "15/6", "15/7", "18/7", "18/8", "21/9", "21/10")
LOCAL_ATMOST_STEPS = 3_000              # Schritte der Lokalsuche für 18 Personen live

# Experiment 3
OPEN_SIZES = (9, 15, 21, 27)
METHODS = ("exakt0", "exakt1", "lokal", "system")
METHOD_LABELS = {
    "exakt0": "exakte Überdeckung, Stufe 0 (ohne Vorgabe)",
    "exakt1": "exakte Überdeckung, Stufe 1 (Gruppen von Person 0 fest)",
    "lokal": "Lokalsuche (Tausche)",
    "system": "erst ein System, dann die Runden",
}
LEVELS = (1, 2, 3)
# je Verfahren und Größe die drei Budgetstufen
EXACT_BUDGETS = {9: (100, 1_000, 10_000), 15: (1_000, 5_000, 15_000), 21: (1_000, 5_000, 15_000), 27: (500, 1_000, 3_000)}
LOCAL_BUDGETS = {9: (500, 2_000, 5_000), 15: (500, 2_000, 5_000), 21: (300, 1_000, 2_000), 27: (200, 500, 1_000)}
SYSTEM_BUDGETS = {9: (10, 50, 200), 15: (10, 50, 200), 21: (10, 50, 200), 27: (1, 3, 8)}
UNITS = {"exakt0": "Knoten", "exakt1": "Knoten", "lokal": "Schritte", "system": "Systeme"}

# Experiment 4
STRUCTURE_SIZES = tuple(range(9, 64, 6))           # 9, 15, …, 63
KINDS = ("drei", "zwei")
RESTART_CHOICES = ("mit", "ohne")
RESTART_LABELS = {"mit": "mit Neustarts", "ohne": "ohne Neustarts (feste Reihenfolge)"}
STRUCTURE_BUDGETS = (2_000, 10_000, 20_000)
LIVE_PER_ATTEMPT = 2_000                           # Knoten je Anlauf in der App
AFFINE_SIZES = (9, 27, 81)

# Experiment 6
MATRICES = {"15x20": (15, 4), "15x35": (15, 7), "21x49": (21, 7), "45x105": (45, 7)}
MATRIX_LABELS = {"15x20": "15 Pools × 20 Proben", "15x35": "15 Pools × 35 Proben (voller Plan)", "21x49": "21 Pools × 49 Proben",
                 "45x105": "45 Pools × 105 Proben"}
D_MIN, D_MAX = 1, 4
COMPARE_CHOICES = ("linear", "frei")
COMPARE_LABELS = {"linear": "zufällig, je zwei Proben höchstens ein gemeinsamer Pool", "frei": "zufällig, nur gleich volle Pools"}

# Feste Annahmen der eingefrorenen Messreihen (tools/kmn_make_tables.py)
DIRECT_LONG_BUDGET = 2_000_000          # v = 21: ein Lauf in fester Reihenfolge, je Stufe
DIRECT_RESTARTS = (100, 20_000)         # v = 21: Anläufe × Knoten je Anlauf, je Stufe
DIRECT_27_BUDGET = 60_000               # v = 27: fest und 10 gemischte Läufe je Stufe
DIRECT_SMALL_BUDGET = 300_000           # v = 9, 15: fest und 10 gemischte Läufe je Stufe
LOCAL_EXACT_ROWS = {9: (5, 1_000_000), 15: (5, 1_000_000), 21: (2, 200_000), 27: (2, 100_000)}   # Läufe, Schritte
LOCAL_EXACT_BASE = 2_650_000
LOCAL_ATMOST_ROWS = ((15, 6), (15, 7), (18, 6), (18, 7), (18, 8), (21, 7), (21, 8), (21, 9))
LOCAL_ATMOST_RUNS, LOCAL_ATMOST_BUDGET = 5, 100_000
LOCAL_ATMOST_BASE = 2_651_000
SYSTEM_ROWS = {9: 2000, 15: 2000, 21: 300, 27: 300}
SYSTEM_BASE = 2_660_000
STRUCTURE_TABLE_SIZES = tuple(range(9, 76, 6))     # 9 bis 75
STRUCTURE_FIXED_BUDGET = 400_000
STRUCTURE_RESTARTS = (20, 20_000)                  # Anläufe × Knoten je Anlauf
STRUCTURE_RUNS = 10
POOL_KTS_BASE = 2_670_000
POOL_SAMPLE_BASE = 2_671_000
POOL_COMPARE_BASE = 2_672_000
POOL_COMPARE_SAMPLE_BASE = 2_673_000
POOL_SAMPLE = 40_000                  # Stichprobe, wenn es mehr als 200 000 Positivmengen gibt
POOL_COMPARE_SAMPLE = 3_000           # Stichprobe je Vergleichsmatrix, wenn es mehr als 3 000 Mengen gibt
POOL_COMPARE_MATRICES = 10
POOL_TABLE_ROWS = ((15, 4), (15, 7), (21, 7), (21, 10), (45, 7))
POOL_TABLE_D = (1, 2, 3, 4, 5)
SYMMETRY_V, SYMMETRY_SEEDS = 15, 200  # Stufe 0 gegen Stufe 1: Zufalls-Seeds 1 bis 200
SYMMETRY_BUDGET = 300_000             # Knoten je Lauf
FULL_MATRIX_V = 15                    # volle Matrizen 15 × 35: der benutzte Rundenplan gegen andere Systeme der Messreihe
FULL_MATRIX_UNRESOLVABLE = 30         # so viele nicht in Runden zerlegbare Systeme (die ersten der Messreihe)
FULL_MATRIX_D = (3, 4)                # alle Positivmengen gezählt

# Farben
COLOR_GROUPS = ("#a6cee3", "#fdbf6f", "#b2df8a", "#fb9a99", "#cab2d6", "#ffff99", "#8dd3c7", "#fccde5", "#d9d9d9")
COLOR_POINT = "#1f1f1f"
COLOR_POSITIVE = "#d95f02"
COLOR_FALSE = "#7570b3"

DEFAULTS = {
    "ex1_v": 9, "atmost": "6/2", "open_v": 9, "method": "exakt0", "level": 2, "struct_v": 21, "kind": "drei", "restarts": "mit",
    "struct_budget": 10_000, "affine_v": 9, "trap_v": 9, "trap_kind": "drei", "matrix": "15x20", "d": 3, "compare": "linear",
    "seed": DEFAULT_SEED,
}

PRESETS = {
    "Neun im Gitter": {},
    "Zwölf: vier statt fünf": {"atmost": "12/5"},
    "21 ohne Vorgabe": {"open_v": 21, "method": "exakt0", "level": 3},
    "21 mit drei Kreisen": {"ex1_v": 21, "struct_v": 21, "kind": "drei"},
    "15: falsche Bauart": {"trap_v": 15, "trap_kind": "drei"},
    "105 Proben, 45 Pools": {"matrix": "45x105"},
}
PRESET_HELP = {
    "Neun im Gitter": "Die Ausgangseinstellung: neun Personen als 3×3-Gitter, vier Runden (Experiment 1).",
    "Zwölf: vier statt fünf": "Experiment 2: zwölf Personen und fünf Runden, vollständig durchsucht.",
    "21 ohne Vorgabe": "Experiment 3: 21 Personen, exakte Überdeckung ohne Vorgabe mit dem größten Budget.",
    "21 mit drei Kreisen": "Experimente 1 und 4: 21 Personen mit Drehsymmetrie auf drei Kreisen.",
    "15: falsche Bauart": "Experiment 5: für 15 Personen enthält die Bauart mit drei Kreisen keinen Plan.",
    "105 Proben, 45 Pools": "Experiment 6: Mischproben nach einem Rundenplan für 45 Pools.",
}
