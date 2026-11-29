"""AppTest über die Experimente: jede Auswahl läuft, jedes Preset zeigt die erwarteten Verdikte."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kmn_constants as C
import kmn_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _verdicts(at) -> str:
    return "\n".join(m.value for kind in ("success", "info", "warning", "error") for m in getattr(at, kind))


# Je Preset die Sätze, die auf der Seite stehen müssen (beim Standard-Zufalls-Seed).
EXPECTED = {
    "Neun im Gitter": ("Nach 4 von 4 Runden ist jedes der 36 Paare", "**Gibt es nicht:** 2 Runden für 6 Personen",
                       "AG(2, 3): 4 Runden für 9 Personen"),
    "Zwölf: vier statt fünf": ("**Gibt es nicht:** 5 Runden für 12 Personen (vollständig durchsucht, 43 773 gesetzte Runden)",),
    "21 ohne Vorgabe": ("Budget von 15 000 Knoten erreicht: keine Antwort.",),
    "21 mit drei Kreisen": ("Nach 10 von 10 Runden ist jedes der 210 Paare", "gesucht wurden nur die Basisblöcke"),
    "15: falsche Bauart": ("vollständig durchsucht, 5 025 Knoten", "Hier passt die Bauart (Plan nach 9 Knoten)"),
    "105 Proben, 45 Pools": ("88,5 % der Positivmengen exakt erkannt",),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_verdikte(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    text = _verdicts(at)
    for expected in EXPECTED[name]:
        assert expected in text, (name, expected, text)
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("key", [k for k, s in P.SETTING_SPECS.items() if s.choices is not None])
def test_jede_auswahl_laeuft(key):
    for value in P.SETTING_SPECS[key].choices:
        at = _app(**{key: value})
        assert not at.error, (key, value, [e.value for e in at.error])


@pytest.mark.parametrize("method", C.METHODS)
def test_ohne_vorgabe_jede_groesse(method):
    for v in C.OPEN_SIZES:
        at = _app(method_select=method, open_v_select=v, level_select=1)
        assert not at.error


def _texts(at, kind) -> str:
    return "\n".join(m.value for m in getattr(at, kind))


def test_tabellen_zu_symmetrie_und_vollen_matrizen():
    at = _app()
    symmetry = next(d.value for d in at.dataframe if "Knoten im Median" in d.value.columns and "Stufe" in d.value.columns)
    assert list(symmetry["Läufe mit Plan"]) == ["190 von 200", "200 von 200"] and list(symmetry["Knoten im Median"]) == ["1 926,5", "470,5"]
    full = next(d.value for d in at.dataframe if "volle Matrix 15 × 35" in d.value.columns)
    assert list(full["Anzahl"]) == [1, 7, 30] and list(full["exakt, d = 3"]) == ["44,9 %", "33,5 % bis 33,9 %", "32,3 % bis 35,4 %"]
    assert "in 139 Fällen besser und in 61 schlechter" in _texts(at, "caption")
    assert "keine Eigenschaft von Rundenplänen" in _texts(at, "caption")


def test_hinweis_am_vollen_plan_nennt_die_grenze_der_bauweise():
    at = _app(matrix_select="15x35", compare_select="linear", d_slider=3)
    info = _texts(at, "info")
    assert "Die rundenweise gierige Zufallsbauweise wird so nah am vollen Plan nicht eingesetzt" in info
    assert "wäre sie selbst ein Rundenplan" not in info and "in jeder Matrix dieser Größe dieselbe" in info


def test_drehsymmetrie_undefinierte_bauart_meldet_den_grund():
    at = _app(kind_select="zwei", struct_v_select=21)
    assert any("Für 21 Personen ist diese Bauart nicht möglich" in w.value for w in at.warning)


def test_drehsymmetrie_ohne_neustarts_am_budget():
    at = _app(struct_v_select=63, restart_select="ohne", struct_budget_select=2000)
    assert "mit Neustarts probieren" in _verdicts(at)


def test_runden_regler_am_rand():
    at = _app(ex1_v_select=21)
    for key in [s.key for s in at.slider if s.key.startswith(("day_", "turn_", "affine_day_"))]:
        for edge in ("min", "max"):
            slider = at.slider(key=key)
            slider.set_value(getattr(slider, edge)).run()
            assert not at.exception, (key, edge)


def test_pdf_wird_auf_klick_erzeugt():
    at = _app(ex1_v_select=15)
    at.button(key="pdf_button").click().run()
    assert not at.exception and at.session_state["pdf"][1][:4] == b"%PDF"


def test_permalink_aus_der_adresszeile():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["fall"] = "12/5"
    at.query_params["positive"] = "9"
    at.query_params["matrix"] = "7x7"
    at.run()
    assert not at.exception
    assert at.selectbox(key="atmost_select").value == "12/5"
    assert at.slider(key="d_slider").value == C.D_MAX
    assert at.selectbox(key="matrix_select").value == C.DEFAULTS["matrix"]
