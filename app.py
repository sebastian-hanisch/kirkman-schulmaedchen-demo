"""Kirkmans Rundenplan: jedes Paar genau einmal - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

v Personen sollen in Runden zu Dreiergruppen sitzen, sodass sich jedes Paar genau einmal trifft. Die Demo zeigt, wie weit man ohne Vorgabe kommt und
was eine vorgegebene Drehsymmetrie ändert, mit der Falle der falschen Bauart und Mischproben als Anwendung. Alle Suchverfahren sind eigene und
nutzen nur die Standardbibliothek.

Lauffähig mit: streamlit run app.py
"""

from fractions import Fraction

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import kmn_affine as AF
import kmn_check as CH
import kmn_constants as C
import kmn_evaluation as ev
import kmn_exact as X
import kmn_measure as M
import kmn_plans as PL
import kmn_pools as P
import kmn_structure as S
import kmn_visualization as V
from kmn_layout import dunkles_design, kopf_css
from kmn_pdf_export import build_pdf
from kmn_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from kmn_rng import SplitMix64

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Kirkmans Rundenplan – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tables():
    return ev.load_tables()


@st.cache_data(show_spinner=False, max_entries=64)
def _atmost(v, w, seed):
    return ev.atmost_answer(v, w, seed)


@st.cache_data(show_spinner=False, max_entries=64)
def _open(method, v, budget, seed):
    return ev.run_open(method, v, budget, seed)


@st.cache_data(show_spinner=False, max_entries=64)
def _structure(v, kind, restarts, budget, seed):
    return ev.run_structure(v, kind, restarts, budget, seed)


@st.cache_data(show_spinner=False, max_entries=16)
def _trap(v, kind):
    return ev.trap_case(v, kind)


@st.cache_data(show_spinner=False, max_entries=8)
def _affine(v):
    return ev.affine_plan(v)


@st.cache_data(show_spinner=False, max_entries=8)
def _pool_plan(v):
    return M.kts_for_pools(v)


@st.cache_data(show_spinner=False, max_entries=64)
def _comparison(v, l, kind, seed):
    rng = SplitMix64(seed)
    return (P.random_linear if kind == "linear" else P.random_free)(v, l, rng)


def chart(fig, key):
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def show_check(v, plan, exact=True):
    """Jeder angezeigte Plan läuft vor der Anzeige durch den Prüfer der Definition."""
    problems = CH.check_rounds(v, plan, exact)
    if problems:
        st.error("Prüfung gegen die Definition fehlgeschlagen: " + " ".join(problems))


def ready_layout(v):
    """Lage und Namen der Personen für die fertigen Pläne (9: Gitter, 15 und 21: Kreise)."""
    if v == 9:
        return V.grid_layout()
    _, m, copies, _, _ = PL.ROTATION[v]
    return V.rotation_layout(m, copies, v)


def structure_layout(v, kind):
    m, copies = (v // 3, 3) if kind == S.THREE else ((v - 1) // 2, 2)
    return V.rotation_layout(m, copies, v)


def rounds_table(plan, names, key):
    st.dataframe([{"Runde": i + 1, **{f"Gruppe {j + 1}": ", ".join(names[p] for p in g) for j, g in enumerate(rnd)}}
                  for i, rnd in enumerate(plan)], hide_index=True, width="stretch", height=min(430, 38 * (len(plan) + 1)), key=key)


def day_slider(label, count, key):
    """Wählt eine Runde 1 bis count; bei nur einer Runde ohne Regler."""
    if count <= 1:
        return count
    return st.slider(label, 1, count, count, key=key)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in kmn_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Kirkmans Rundenplan: jedes Paar genau einmal")
st.markdown(
    """
**Kirkmans Schulmädchenproblem** von 1850: 15 Personen gehen sieben Tage lang in Dreiergruppen spazieren, und je zwei sollen **genau einmal** in
derselben Gruppe sein. Allgemein heißt ein solcher Plan für v Personen ein **Kirkman-Tripelsystem**; es gibt ihn genau dann, wenn v bei Division durch
6 den Rest 3 lässt. Die Existenz ist also geklärt. Die Demo fragt, **wie viel man vorgeben muss, um den Plan zu finden**: gar nichts, oder eine
**Drehsymmetrie**, und welche.

Weiter unten: die Experimente **1 bis 6**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kirkman-rundenplan-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Personen sollen in **Runden** zu Dreiergruppen zusammenkommen, sodass sich **jedes Paar genau einmal** trifft. Wer eine Gruppe nach der anderen bildet, kann in eine Sackgasse geraten; gibt es den Plan, muss man dann frühere Gruppen auflösen oder neu beginnen. Für passende Personenzahlen ist bewiesen, dass es den Plan gibt. Das sagt nicht, dass ein bestimmtes Suchverfahren ihn mit begrenztem Aufwand findet.

Eine **Drehvorgabe** verlangt zusätzlich ein Muster auf Kreisen: Eine Runde wird immer weitergedreht. Bei drei Kreisen kommen feste Runden hinzu, jede aus den Drehungen einer einzigen Gruppe. Dann ist viel weniger zu suchen. Eine unpassende Anordnung der Kreise kann aber **gar keinen Plan** enthalten, obwohl eine andere für dieselbe Personenzahl einen enthält. „Nicht gefunden“ gilt nur für das benutzte Verfahren und seinen begrenzten Aufwand.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/kirkman-rundenplan-erklaert.html)
        """
    )
# erklaerseite:einfach:end


with st.expander("So funktioniert ein Drehplan", expanded=True):
    st.markdown(
        """
1. Die Personen stehen auf **zwei oder drei Kreisen** zu je m Punkten (bei zwei Kreisen gibt es dazu eine **Mitte**).
2. Gesucht wird nur eine **Basisrunde** (jede Person genau einmal). Sie wird m-mal um eine Stelle **weitergedreht**; das sind m Runden.
3. Beim Drehen ändert sich die **Differenz** zweier Punkte auf ihren Kreisen nicht. Bei drei Kreisen kommen (m − 1)/2 **feste Runden** dazu, jede
   aus den Drehungen eines einzigen Blocks. Treffen die gesuchten **Basisblöcke** (die Basisrunde, bei drei Kreisen zusammen mit je einem Block
   jeder festen Runde) jede Differenzenklasse genau einmal, trifft sich jedes Paar genau einmal.

**Leiter der Vorgaben:** Stufe 0 keine Vorgabe · 1 Symmetriebrechung (ohne Lösungsverlust) · 2 vorgegebene Automorphismengruppe
(kann Lösungen verlieren) · 3 zusätzlich Multiplikator · 4 Formel oder Konstruktion
(nur eine Familie). Die Drehsymmetrie ist Stufe 2. Hier kommen die Stufen 0, 1, 2 und 4 vor; Stufe 3 ist hier nicht gemessen. Die Leiter ordnet
nach **Vorgabe, nicht nach Erfolg**.
        """
    )
    st.markdown(
        """
| Verfahren | Was es tut | Vorgabe (Stufe) |
|---|---|---|
| **Exakte Überdeckung** | Algorithmus X (Knuth): jede Runde enthält jede Person und jedes Paar kommt genau einmal vor; Knoten = gesetzte Gruppen | keine (0) oder die Gruppen von Person 0 fest (1) |
| **Lokalsuche** | zufällige Runden, dann Tausche zweier Personen einer Runde mit Tabu-Regel, bis kein Paar doppelt ist; Schritte = Tausche | keine (0) |
| **Erst ein System, dann die Runden** | ein Tripelsystem mit Stinsons Hill-Climbing würfeln, alle Parallelklassen aufzählen, in Runden zerlegen | keine (0) |
| **Vollständige Suche** | alle Runden ausschreiben und verträgliche Runden suchen (bis 12 Personen) | erste Runde fest (1) |
| **Drehsymmetrie** | nur Basisblöcke suchen (exakte Überdeckung), mit oder ohne **Neustarts** mit gemischter Reihenfolge | eine Gruppe (2) |
| **Formel** | für v = 3^d: die Geraden des affinen Raums AG(d, 3) | nur eine Familie (4) |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    seed = int(st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                               help="Für die Suchen in den Experimenten 2, 3 und 4 und den gezogenen Fall in Experiment 6."))
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

# --- Experiment 1 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 1: Jedes Paar genau einmal")
ex1_v = st.selectbox("Personen", C.READY_SIZES, key="ex1_v_select")
plan = PL.ready_plan(ex1_v)
positions, names = ready_layout(ex1_v)
show_check(ex1_v, plan)
day = day_slider("Runde (alle Runden bis hierher zählen)", len(plan), f"day_{ex1_v}")
kind, progress_text = ev.verdict_progress(ex1_v, day, len(plan), CH.open_pairs(ex1_v, plan[:day]))
getattr(st, kind)(progress_text)
c1, c2 = st.columns(2)
with c1:
    chart(V.round_figure(plan[day - 1], positions, names, title=f"Runde {day}"), "e1_round")
with c2:
    chart(V.meetings_figure(CH.meetings(ex1_v, plan[:day]), names, title="Wer wen schon getroffen hat"), "e1_meetings")
st.caption("Grün: genau einmal getroffen, grau: noch nicht, rot: mehr als einmal (kommt in diesen Plänen nicht vor).")
rounds_table(plan, names, "e1_table")
if ex1_v == 9:
    st.markdown(
        "Das 3×3-Gitter: Runden sind die Zeilen, die Spalten und die zwei Diagonalrichtungen. Ohne die Zeilenrunde treffen sich nie zwei aus "
        "derselben Zeile; mit den Zeilen als Abteilungen ist das ein Fall aus der "
        "[Tischrotations-Demo](https://github.com/sebastian-hanisch/tischrotation-demo)."
    )
else:
    kind_name = S.KIND_NAMES[PL.ROTATION[ex1_v][0]]
    base_count = PL.ROTATION[ex1_v][1]
    st.markdown(f"Bauart **{kind_name}**: Die ersten {base_count} Runden entstehen durch Drehen einer Basisrunde"
                + (", die übrigen sind die festen Runden." if len(plan) > base_count else "."))
if st.button("PDF mit diesem Plan erstellen", key="pdf_button"):
    note = f"Fertiger Plan für {ex1_v} Personen, gegen die Definition geprüft (jede Runde alle Personen, jedes Paar genau einmal)."
    st.session_state["pdf"] = (ex1_v, build_pdf("Kirkmans Rundenplan", f"{ex1_v} Personen, {len(plan)} Runden", plan, names, progress_text, note))
if st.session_state.get("pdf", (None, None))[0] == ex1_v:
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name=f"rundenplan-{ex1_v}.pdf", mime="application/pdf",
                       key="pdf_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel muss man vorgeben, um den Plan zu finden?")
tables = _tables()
core = ev.core_rows(tables)
coverage = ev.structure_coverage(tables)
kind, core_text = ev.verdict_core(core, coverage)
getattr(st, kind)(core_text)
st.dataframe(
    [{"Personen": r["v"],
      "exakte Überdeckung ohne Gruppe: Läufe mit Plan": f"{r['exact_found']} von {r['exact_runs']}",
      "Lokalsuche: Läufe mit Plan": f"{r['local_found']} von {r['local_runs']}",
      "System, dann Runden: Systeme mit Plan": f"{ev.num(r['system_found'])} von {ev.num(r['systems'])}",
      "CP-SAT ohne Gruppe: Läufe mit Plan": f"{r['cp_found']} von {r['cp_runs']}" if r["cp_runs"] else "nicht gerechnet",
      "mit Drehsymmetrie (beste Bauart)": f"{r['structure_found']} von {r['structure_runs']}"} for r in core],
    hide_index=True, width="stretch", key="core_table")
cp_meta = tables["cpsat"]["meta"]
st.caption(
    "Vorgerechnet (tools/kmn_make_tables.py, tools/kmn_make_cpsat.py). Die Budgets stehen in den Experimenten 3 und 4 und in der README. "
    f"CP-SAT: OR-Tools {cp_meta['ortools']}, {cp_meta['workers']} Worker, zwei Modelle mit und ohne Symmetriebrechung, {ev.num(cp_meta['time_limit_s'])} s "
    f"je Lauf, bei 21 zusätzlich ein Lauf mit {ev.num(cp_meta['long_limit_s'])} s; gemessen am {cp_meta['date']}. Die App selbst benutzt OR-Tools "
    "nicht. „Nicht gefunden“ gilt nur für diese Verfahren und Budgets: Den Plan gibt es für jede dieser Größen."
)

st.markdown("---")

# --- Experiment 2 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Genau einmal oder höchstens einmal?")
st.markdown(
    "Bei 6, 12 oder 18 Personen geht „genau einmal“ nicht. Dann fragt man, wie viele Runden ohne **doppelte** Begegnung möglich sind. Die Antwort "
    "hat drei Ausgänge: **gibt es**, **gibt es nicht**, **offen** (hier nicht gefunden)."
)
case = st.selectbox("Personen / Runden", C.CASES_ATMOST, format_func=lambda s: f"{s.split('/')[0]} Personen, {s.split('/')[1]} Runden",
                    key="atmost_select")
case_v, case_w = ev.parse_case(case)
st.markdown(ev.bound_text(case_v))
with st.spinner("Suchen (unter 2 s) …"):
    answer = _atmost(case_v, case_w, seed)
kind, text = ev.verdict_atmost(answer.answer, case_v, case_w, answer.source, answer.nodes, answer.steps)
getattr(st, kind)(text)
if answer.plan is not None:
    show_check(case_v, answer.plan, exact=False)
    rounds_table(answer.plan, [str(p) for p in range(case_v)], f"e2_table_{case}")
st.markdown("**Lokalsuche unterhalb der Schranke** (vorgerechnet):")
st.dataframe(
    [{"Personen": r["v"], "Runden (Schranke)": f"{r['w']} ({CH.counting_bound(r['v'])})",
      "Läufe mit Plan": f"{M.local_summary(r)['found']} von {M.local_summary(r)['runs']}",
      "Schritte im Median (mit Plan)": ev.num(M.local_summary(r)["steps_median"]) if M.local_summary(r)["found"] else "–"}
     for r in tables["atmost"]], hide_index=True, width="stretch", key="atmost_table")
st.caption(f"Je Lauf höchstens {ev.num(C.LOCAL_ATMOST_BUDGET)} Schritte. Mit Zweiergruppen ist „jedes Paar genau einmal“ der "
           "[Spielplan eines Rundenturniers](https://github.com/sebastian-hanisch/round-robin-demo).")

st.markdown("---")

# --- Experiment 3 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Ohne Vorgabe")
c1, c2, c3 = st.columns([1, 2, 1])
with c1:
    open_v = st.selectbox("Personen", C.OPEN_SIZES, key="open_v_select")
with c2:
    method = st.selectbox("Verfahren", C.METHODS, format_func=C.METHOD_LABELS.get, key="method_select")
with c3:
    level = st.selectbox("Budgetstufe", C.LEVELS, format_func=lambda k: ["klein", "mittel", "groß"][k - 1], key="level_select")
budget = ev.budget_for(method, open_v, level)
st.caption(f"Budget dieser Stufe: {ev.num(budget)} {C.UNITS[method]}. Der Zufalls-Seed mischt die Reihenfolge bzw. würfelt.")
with st.spinner("Ohne Vorgabe suchen (bis etwa 2 s) …"):
    result = _open(method, open_v, budget, seed)
    stage0 = _open("exakt0", open_v, budget, seed) if method == "exakt1" else None
kind, text = ev.verdict_open(method, result.status, result.count, budget, result.best_cost)
getattr(st, kind)(text)
if stage0 is not None:
    kind, text = ev.verdict_symmetry(stage0.status, stage0.count, result.status, result.count)
    getattr(st, kind)(text)
if result.resolvable_classes:
    st.caption(f"Parallelklassen je gewürfeltem System (nötig sind {(open_v - 1) // 2} ohne gemeinsame Gruppe): "
               + ", ".join(map(str, result.resolvable_classes[:20])) + (" …" if len(result.resolvable_classes) > 20 else ""))
if result.plan is not None:
    show_check(open_v, result.plan)
    rounds_table(result.plan, [str(p) for p in range(open_v)], f"e3_table_{method}_{open_v}")
st.markdown(f"**Symmetriebrechung bei {C.SYMMETRY_V} Personen, {C.SYMMETRY_SEEDS} Läufe je Stufe** (exakte Überdeckung, vorgerechnet):")
st.dataframe(ev.symmetry_table(tables), hide_index=True, width="stretch", key="symmetry_table")
st.caption(ev.symmetry_note(tables))
st.markdown("**Erst ein System, dann die Runden** (vorgerechnet): Wie oft zerfällt ein gewürfeltes Tripelsystem in Runden?")
st.dataframe(
    [{"Personen": r["v"], "Systeme": ev.num(r["systems"]),
      "Parallelklassen (kleinste / Median / größte)": f"{r['classes_min']} / {ev.num(r['classes_median'])} / {r['classes_max']}",
      "in Runden zerlegbar": ev.num(r["resolvable"])} for r in tables["system"]], hide_index=True, width="stretch", key="system_table")
st.caption(
    "Stinsons Verfahren würfelt nicht gleichverteilt; die Zahlen sind Anteile dieses Erzeugers. In der "
    "[Demo zu orthogonalen lateinischen Quadraten](https://github.com/sebastian-hanisch/orthogonale-quadrate-demo) hat derselbe Zweischritt "
    "(erst das Objekt, dann in disjunkte Teile zerlegen) bei Ordnung 10 meist Erfolg, hier bei 15, 21 und 27 Personen selten oder in keinem der gewürfelten "
    "Systeme. Zur Existenz und zum Bau von Tripelsystemen: [Steinersche Tripelsysteme](https://github.com/sebastian-hanisch/steiner-tripel-demo)."
)

st.markdown("---")

# --- Experiment 4 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Mit Drehsymmetrie")
c1, c2, c3, c4 = st.columns([1, 2, 2, 1])
with c1:
    struct_v = st.selectbox("Personen", C.STRUCTURE_SIZES, key="struct_v_select")
with c2:
    struct_kind = st.selectbox("Bauart", C.KINDS, format_func=S.KIND_NAMES.get, key="kind_select")
with c3:
    restarts = st.selectbox("Neustarts", C.RESTART_CHOICES, format_func=C.RESTART_LABELS.get, key="restart_select")
with c4:
    struct_budget = st.selectbox("Knotenbudget", C.STRUCTURE_BUDGETS, format_func=ev.num, key="struct_budget_select")
reason = S.definable(struct_v, struct_kind)
if reason:
    st.warning(f"Für {struct_v} Personen ist diese Bauart nicht möglich. {reason}")
else:
    st.caption(f"Mit Neustarts: je Anlauf höchstens {ev.num(C.LIVE_PER_ATTEMPT)} Knoten mit neu gemischter Reihenfolge.")
    with st.spinner("Basisblöcke suchen (bis etwa 2,5 s) …"):
        run = _structure(struct_v, struct_kind, restarts, struct_budget, seed)
    kind, text = ev.verdict_structure(run.status, run.nodes, len(run.attempts), restarts, struct_budget, struct_kind)
    getattr(st, kind)(text)
    if len(run.attempts) > 1:
        chart(V.attempts_figure(run.attempts), "e4_attempts")
    if run.result is not None and run.result.status == X.FOUND:
        found = run.result
        show_check(struct_v, found.plan)
        positions, names = structure_layout(struct_v, struct_kind)
        m, copies = (struct_v // 3, 3) if struct_kind == S.THREE else ((struct_v - 1) // 2, 2)
        st.markdown("**Basisrunde:** " + " ".join(S.block_text(b, m, copies) for b in found.base_round))
        if found.fixed_blocks:
            st.markdown("**Feste Runden aus den Drehungen von:** " + " ".join(S.block_text(b, m, copies) for b in found.fixed_blocks))
        step = day_slider("Runde (ab Runde 1 wird die Basisrunde weitergedreht)", len(found.plan), f"turn_{struct_v}_{struct_kind}")
        c1, c2 = st.columns(2)
        with c1:
            chart(V.round_figure(found.plan[step - 1], positions, names, title=f"Runde {step} von {len(found.plan)}"), "e4_round")
        with c2:
            chart(V.meetings_figure(CH.meetings(struct_v, found.plan[:step]), names, title="Begegnungen bis hier"), "e4_meetings")

st.markdown("**Gleiche Größen mit großem Budget** (vorgerechnet; „drei“ = drei Kreise, „zwei“ = zwei Kreise und Mitte):")
st.dataframe(
    [{"Personen": r["v"], "Bauart": S.KIND_NAMES[r["kind"]],
      "feste Reihenfolge": {"found": f"Plan, {ev.num(r['fixed_order']['nodes'])} Knoten", "none": f"leer (vollständig), {ev.num(r['fixed_order']['nodes'])}",
                            "open": "Budget erreicht"}[r["fixed_order"]["status"]],
      "mit Neustarts: Läufe mit Plan": f"{M.structure_summary(r)['found']} von {M.structure_summary(r)['runs']}"
      + (" (leer)" if M.structure_summary(r)["empty"] else ""),
      "Knoten im Median": ev.num(M.structure_summary(r)["median"]) if M.structure_summary(r)["found"] else "–"}
     for r in tables["structure"] if r["defined"]], hide_index=True, width="stretch", height=320, key="structure_table")
st.caption(
    f"Feste Reihenfolge: ein Lauf mit {ev.num(C.STRUCTURE_FIXED_BUDGET)} Knoten. Neustarts: {C.STRUCTURE_RUNS} Läufe mit je höchstens "
    f"{C.STRUCTURE_RESTARTS[0]} Anläufen zu {ev.num(C.STRUCTURE_RESTARTS[1])} Knoten, zusammen also dasselbe Budget. Gerechnet sind die Größen bis "
    f"{C.STRUCTURE_TABLE_SIZES[-1]}; ob es danach so weitergeht, ist hier nicht gemessen. Die allgemeine Methode, eine Gruppe vorzugeben, zeigt die "
    "[Demo zur Kramer-Mesner-Methode](https://github.com/sebastian-hanisch/kramer-mesner-demo)."
)

st.markdown("**Formel für v = 3^d:** die Geraden des affinen Raums AG(d, 3), je Richtung eine Runde (ohne Suche).")
affine_v = st.selectbox("Personen (Formel)", C.AFFINE_SIZES, key="affine_select")
affine = _affine(affine_v)
show_check(affine_v, affine)
st.success(f"AG({AF.dimension_of(affine_v)}, 3): {len(affine)} Runden für {affine_v} Personen, gegen die Definition geprüft.")
affine_day = day_slider("Runde der Formel", len(affine), f"affine_day_{affine_v}")
positions, names = V.circle_layout(affine_v)
left, _ = st.columns([2, 1])
with left:
    chart(V.round_figure(affine[affine_day - 1], positions, names, title=f"Richtung {affine_day}"), "e4_affine")

st.markdown("---")

# --- Experiment 5 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Die falsche Bauart")
c1, c2 = st.columns(2)
with c1:
    trap_v = st.selectbox("Personen", C.READY_SIZES, key="trap_v_select")
with c2:
    trap_kind = st.selectbox("Bauart", C.KINDS, format_func=S.KIND_NAMES.get, key="trap_kind_select")
other_kind = S.TWO if trap_kind == S.THREE else S.THREE
with st.spinner("Vollständig suchen (unter 1 s) …"):
    own_reason, own = _trap(trap_v, trap_kind)
    other_reason, other = _trap(trap_v, other_kind)
c1, c2 = st.columns(2)
for column, kind_key, why, res, label in ((c1, trap_kind, own_reason, own, "Gewählt"), (c2, other_kind, other_reason, other, "Die andere")):
    with column:
        st.markdown(f"**{label}: {S.KIND_NAMES[kind_key]}**")
        kind, text = ev.verdict_trap(why is None, None if res is None else res.status, None if res is None else res.nodes)
        getattr(st, kind)(text)
        if why is not None:
            st.markdown(why)
        if res is not None and res.status == X.FOUND:
            show_check(trap_v, res.plan)
            positions, names = structure_layout(trap_v, kind_key)
            chart(V.round_figure(res.plan[0], positions, names, title="Basisrunde", height=340), f"e5_{label}")
st.caption(
    "**Ehrlicher Negativbefund:** Eine Vorgabe kann mehr wegschneiden als gewollt. Dass in ihr nichts liegt, sieht man der Suche nur an, wenn sie "
    "vollständig zu Ende läuft (oder wenn ein Argument es ohne Suche zeigt)."
)

st.markdown("---")

# --- Experiment 6 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Mischproben nach einem Rundenplan")
st.markdown(
    "Personen werden zu **Pools**, Gruppen zu **Proben**: Jede Probe kommt in ihre drei Pools, und aus l Runden entstehen l Proben je Pool. Gemessen "
    "wird hier nur **ja oder nein** je Pool, **ohne Fehler**, mit **genau d** positiven Proben. Ausgewertet wird mit **COMP**: Wer in einem "
    "negativen Pool ist, ist negativ; alle anderen gelten als positiv. Adaptive Verfahren und Messungen je Probe zeigt die "
    "[Gruppentest-Demo](https://github.com/sebastian-hanisch/gruppentest-demo); die Zahlen beider Demos sind nicht vergleichbar."
)
c1, c2, c3 = st.columns([2, 1, 2])
with c1:
    matrix = st.selectbox("Matrix aus dem Rundenplan", tuple(C.MATRICES), format_func=C.MATRIX_LABELS.get, key="matrix_select")
with c2:
    d = st.slider("Positive Proben d", *bounds("d_slider"), key="d_slider")
with c3:
    compare = st.selectbox("Vergleichsmatrix für den gezogenen Fall", C.COMPARE_CHOICES, format_func=C.COMPARE_LABELS.get, key="compare_select")
pool_v, pool_l = C.MATRICES[matrix]
with st.spinner("Rundenplan und Vergleichsmatrix bauen (unter 2 s) …"):
    pool_kind, pool_plan, _ = _pool_plan(pool_v)
    samples = P.samples_from_plan(pool_plan, pool_l)
    row = ev.pool_table_row(tables, matrix, d)
    free = row["compare"]["frei"]
    compare_samples = (_comparison(pool_v, pool_l, compare, seed)
                       if compare == "frei" or P.linear_buildable(pool_v, pool_l) else None)
own_exact = row["kirkman"]["exact"] / row["kirkman"]["sets"]
mean_false = row["kirkman"]["false"] / row["kirkman"]["sets"]
kind, text = ev.verdict_pools(d, own_exact, None if free is None else free["exact_median"], float(Fraction(row["formula"])))
getattr(st, kind)(text)
positives, flagged = ev.draw_case(samples, d, seed)
false = [i for i in flagged if i not in positives]
st.markdown(f"**Gezogener Fall:** positiv sind die Proben {', '.join(map(str, positives))}; COMP meldet {len(flagged)} Proben als positiv, davon "
            f"fälschlich: {', '.join(map(str, false)) if false else 'keine'}.")
chart(V.pools_figure(samples, pool_v, positives, flagged, title="Rundenplan"), "e6_pools")
if compare_samples is None:
    st.info("Die rundenweise gierige Zufallsbauweise wird so nah am vollen Plan nicht eingesetzt (bei voller Rundenzahl müsste sie selbst einen "
            "Rundenplan bauen). Für den gezogenen Fall gibt es als Vergleich die Matrix mit nur gleich vollen Pools. Andere volle Matrizen mit "
            "höchstens einem gemeinsamen Pool, mit und ohne Runden, zeigt die Tabelle zum vollen Plan weiter unten.")
else:
    other_positives, other_flagged = ev.draw_case(compare_samples, d, seed)
    other_false = len(other_flagged) - len(other_positives)
    st.markdown(f"**Vergleichsmatrix** ({C.COMPARE_LABELS[compare]}), gleiche Nummern positiv: COMP meldet fälschlich {other_false} Proben.")
    chart(V.pools_figure(compare_samples, pool_v, other_positives, other_flagged, title="Vergleichsmatrix"), "e6_compare")
st.caption("Blau: Probe im Pool; orange: positive Probe; violett: fälschlich als positiv gemeldet; grau: negative Pools.")
st.markdown("**Anteil exakt erkannter Positivmengen** (vorgerechnet):")


def cell(entry, key):
    return "nicht gebaut" if entry is None else ev.percent(entry[key]) if key == "exact_median" else f"{entry[key]:.2f}".replace(".", ",")


pool_rows = [r for r in tables["pools"] if (r["v"], r["l"]) == (pool_v, pool_l) and r["d"] <= C.D_MAX]
st.dataframe(
    [{"d": r["d"], "Positivmengen": ev.num(r["kirkman"]["sets"]) + ("" if r["kirkman"]["all"] else " (Stichprobe)"),
      "benutzter Rundenplan": ev.percent(r["kirkman"]["exact"] / r["kirkman"]["sets"]),
      "zufällig, höchstens ein gemeinsamer Pool (Median)": cell(r["compare"]["linear"], "exact_median"),
      "zufällig, nur gleich volle Pools (Median)": cell(r["compare"]["frei"], "exact_median"),
      "falsch Positive im Mittel: Rundenplan / nur gleich volle Pools": f"{r['kirkman']['false'] / r['kirkman']['sets']:.2f} / ".replace(".", ",")
      + cell(r["compare"]["frei"], "false_median")} for r in pool_rows], hide_index=True, width="stretch", key="pools_table")
st.caption(
    f"Vergleichsmatrizen je {C.POOL_COMPARE_MATRICES}; mehr als 200 000 Positivmengen: Stichprobe von {ev.num(C.POOL_SAMPLE)} (Vergleich: bei mehr "
    f"als {ev.num(C.POOL_COMPARE_SAMPLE)} Mengen Stichprobe von {ev.num(C.POOL_COMPARE_SAMPLE)}). Je Größe ein Rundenplan aus der Drehsymmetrie "
    f"„{S.KIND_NAMES[pool_kind]}“ (nicht die Matrix aus einem Paper); die Anteile gelten für diesen Plan, nicht für Rundenpläne allgemein."
)
st.markdown("**Voller Plan 15 × 35: Wie sehr hängt der Anteil an der Matrix?** (vorgerechnet, alle Positivmengen gezählt)")
st.dataframe(ev.full_table(tables), hide_index=True, width="stretch", key="full_table")
st.caption(
    f"Jede dieser Matrizen hat 35 Proben, jeder Pool 7, und zwei Proben teilen höchstens einen Pool. Die {C.FULL_MATRIX_UNRESOLVABLE} nicht "
    "zerlegbaren und die zerlegbaren Systeme stammen aus der Messreihe „erst ein System, dann die Runden“ (Stinsons Verfahren, nicht "
    "gleichverteilt). Die mittlere Zahl falsch Positiver ist in allen diesen Matrizen dieselbe (Satz), der Anteil exakter Ergebnisse nicht: Der "
    "Wert des benutzten Plans ist keine Eigenschaft von Rundenplänen. Für 21 Pools sind keine anderen vollen Matrizen gemessen."
)
st.markdown(
    """
**Zur Einordnung in die Literatur.** Das Verfahren **Tapestry** (Ghosh und andere, arXiv:2005.07895) schlägt Kirkman-Matrizen für gepoolte
PCR-Tests vor und zeigt, dass sie bei bis zu zwei positiven Proben exakt auswerten; seine Prävalenzzahlen beruhen auf Simulationen mit
eigenem Rauschmodell. Die Laborversuche mit künstlich zugesetzter RNA nutzen laut Text für die Matrizen 16 × 40 und 24 × 60 Matrizen aus
Simulated Annealing, nicht aus Kirkman-Systemen; nur die Matrix 30 × 120 heißt dort Kirkman-Matrix. Nach der eigenen Bedingung des Papiers
(Zeilenzahl 6t + 3) kann es mit 30 Zeilen kein solches System sein. Das Papier schreibt auch, ganze oder teilweise Kirkman-Matrizen ließen sich mit
gierigen Suchverfahren für das Social-Golfer-Problem bauen; wie die 30 × 120 erzeugt wurde, habe ich im Papier nicht gefunden.
"""
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Nicht gefunden ist nicht „gibt es nicht“** | Für jede Größe v ≡ 3 (mod 6) gibt es den Plan; die Ergebnisse ohne Vorgabe gelten nur für die genannten Verfahren und Budgets. SAT-Löser und Social-Golfer-Verfahren aus der Literatur sind nicht gemessen. | [Steinersche Tripelsysteme](https://github.com/sebastian-hanisch/steiner-tripel-demo) |
| **Die Drehsymmetrie ist eine Wahl** | Eine unpassende Bauart enthält keinen Plan (Experiment 5). Bei 15 Personen und „drei Kreise“ zeigt das erst die vollständige Suche. | [Kramer-Mesner-Methode](https://github.com/sebastian-hanisch/kramer-mesner-demo) |
| **Gemessen bis 75 Personen** | Dass die Suche mit Drehsymmetrie danach weiter gelingt, ist hier nicht gemessen. | – |
| **Keine Wünsche** | Sperrpaare, feste Gruppen oder Abteilungen ändern das Problem. | [Tischrotation](https://github.com/sebastian-hanisch/tischrotation-demo) |
| **Dreiergruppen** | Andere Gruppengrößen sind andere Probleme (Zweiergruppen: Spielplan). | [Rundenturnier](https://github.com/sebastian-hanisch/round-robin-demo) |
| **Pools: ja/nein, fehlerfrei, feste Zahl positiver** | Mengen, Messfehler und Verdünnung sind nicht modelliert; die Anteile gelten für COMP. | [Gruppentest](https://github.com/sebastian-hanisch/gruppentest-demo) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kirkman-rundenplan-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist eine Zahl $v$ von Personen. Gesucht sind Runden aus Dreiergruppen, jede mit jeder Person genau einmal, sodass jedes Paar genau einmal zusammenkommt; bei „höchstens einmal“ darf nur kein Paar zweimal vorkommen. Bei den Mischproben werden die Personen zu Pools und die Gruppen zu Proben. Achtung: $d$ steht in der Formel $v = 3^d$ für die Dimension, bei den Pools für die Zahl der positiven Proben.

| Symbol | Bedeutung |
|---|---|
| $v$ | Zahl der Personen (bei den Mischproben: der Pools) |
| $b$ | Zahl der Blöcke, also aller Dreiergruppen (bei den Mischproben: der Proben) |
| $r,\ w$ | Zahl der Runden bei „genau einmal“ bzw. gesuchte Zahl der Runden bei „höchstens einmal“ |
| $m$ | Zahl der Punkte je Kreis |
| $x_k$ | Punkt an Stelle $x$ auf dem Kreis $k$ (a, b oder c); Drehen erhöht $x$ um eins, modulo $m$ |
| $l$ | Zahl der benutzten Runden bei den Mischproben, also der Proben je Pool |
| $d$ | Dimension in $v = 3^d$; bei den Mischproben die Zahl der positiven Proben |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/kirkman-rundenplan-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Kirkman-Tripelsystem** KTS($v$): eine Menge von Dreiergruppen (Blöcken) über $v$ Personen, die in Runden (**Parallelklassen**, jede enthält jede
Person genau einmal) zerfällt, sodass jedes Paar in genau einem Block liegt. Dann gibt es

$$b = \frac{v(v-1)}{6} \text{ Blöcke in } r = \frac{v-1}{2} \text{ Runden.}$$

Ganze Zahlen $r$ und $v/3$ verlangen $v \equiv 3 \pmod 6$. **Satz** (bewiesen 1971 von Ray-Chaudhuri und Wilson; so wiedergegeben bei Rees und
Stinson): Dann gibt es ein KTS($v$).

**Höchstens einmal:** Gesucht sind $w$ Runden ohne doppeltes Paar. Jede Person trifft je Runde zwei neue, also

$$w \le \left\lfloor \frac{v-1}{2} \right\rfloor .$$

**Exakte Überdeckung ohne Vorgabe:** Optionen sind (Runde, Block); Items sind (Runde, Person) und die Paare, jedes genau einmal.

**Drehsymmetrie, drei Kreise** ($v = 3m$, $m$ ungerade): Punkte $x_k$ mit $x \in \mathbb{Z}_m$, $k \in \{a, b, c\}$. Die Differenzen
$\pm(x - y)$ zweier Punkte eines Kreises und $y - x$ zweier Punkte verschiedener Kreise bleiben beim Drehen $x \mapsto x + 1$ gleich. Die Basisrunde
muss jede Person einmal enthalten, und Basisrunde und feste Blöcke zusammen jede Differenzenklasse genau einmal. Es gibt

$$3 \cdot \frac{m-1}{2} + 3m = \frac{9m - 3}{2} \text{ Klassen, je } m \text{ Paare, zusammen } \frac{v(v-1)}{2}.$$

**Zwei Kreise und Mitte** ($v = 2m + 1$, $m$ ungerade): zusätzlich die Klassen „Mitte mit Kreis“. Für gerades $m$ trifft ein Block mit der reinen
Differenz $m/2$ beim Drehen jedes Paar dieses Abstands zweimal.

**Formel** $v = 3^d$: Punkte $\mathbb{F}_3^d$; Blöcke sind die Geraden $\{p, p + r, p + 2r\}$; die Geraden einer Richtung $r$ bilden eine Runde.

**Pools:** $b = l v / 3$ Proben, jede in 3 Pools, jeder Pool mit $l$ Proben, zwei Proben höchstens ein gemeinsamer Pool. Bei $d$ zufälligen
positiven Proben (jede Menge gleich wahrscheinlich) ist die mittlere Zahl falsch Positiver in **jeder** solchen Matrix mit denselben $b$ und $l$
dieselbe, nämlich

$$\frac{b}{\binom{b}{d}} \left[ \binom{b-1}{d} - 3\binom{b-l}{d} + 3\binom{b-2l+1}{d} - \binom{b-3l+2}{d} \right],$$

wobei $\binom{n}{d} = 0$ für $n < 0$ (Ein- und Ausschluss über die drei Pools einer negativen Probe; die je $l-1$ anderen Proben dieser Pools sind
verschieden). Für $d \le 2$ treffen zwei andere Proben höchstens zwei der drei Pools: COMP ist exakt.

**Literatur.** Zu Kirkmans Problem von 1850: [Biografie im MacTutor-Archiv](https://mathshistory.st-andrews.ac.uk/Biographies/Kirkman/).
R. Rees, D. R. Stinson, [Kirkman triple systems with maximum subsystems](https://cs.uwaterloo.ca/~dstinson/papers/J82.pdf), Ars Combinatoria 25
(1988), 125–132 (Einleitung mit dem Satz von Ray-Chaudhuri und Wilson); dieselben,
[On resolvable group-divisible designs with block size 3](https://cs.uwaterloo.ca/~dstinson/papers/J69.pdf), Ars Combinatoria 23 (1987), 107–120
(Einleitung: Nearly-Kirkman-Tripelsysteme).
S. Ghosh u. a., A Compressed Sensing Approach to Pooled RT-PCR Testing for COVID-19 Detection, arXiv:2005.07895.
        """
    )

sync_query_params({
    "ex1_v_select": ex1_v, "atmost_select": case, "open_v_select": open_v, "method_select": method, "level_select": level,
    "struct_v_select": struct_v, "kind_select": struct_kind, "restart_select": restarts, "struct_budget_select": struct_budget,
    "affine_select": affine_v, "trap_v_select": trap_v, "trap_kind_select": trap_kind, "matrix_select": matrix, "d_slider": int(d),
    "compare_select": compare, "seed_input": seed,
})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
