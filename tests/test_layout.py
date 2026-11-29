"""Layout: fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Regler der Experimente stehen beim Experiment, die Presets in der Seitenleiste. Die Hervorhebung vergleicht jeden Regler aus SETTING_SPECS mit
dem Preset; die Regler zum bloßen Durchblättern (Runde, Drehung) sind keine Einstellungen."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kmn_constants as C
import kmn_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
ANSICHT = ("day_", "turn_", "affine_day_")     # Regler zum Durchblättern


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} fehlt")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_erste_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_einstellungsregler_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at, art) if w.key and not w.key.startswith(ANSICHT)}
    fehlt = schluessel - set(P.SETTING_SPECS)
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS: ihre Änderung hebt das aktive Preset nicht auf"
    assert set(P.SETTING_SPECS) <= {w.key for art in REGLER_ARTEN for w in getattr(at, art)}


def _anderer_wert(regler, spec):
    if spec.choices is not None:
        return next(c for c in spec.choices if c != regler.value)
    return spec.hi if regler.value != spec.hi else spec.lo


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    wert = _anderer_wert(regler, spec)
    regler.set_value(wert).run()
    assert not at.exception, [str(e) for e in at.exception]
    name = next(iter(C.PRESETS))
    assert _typen(at)[name] != "primary"
    # markiert ist höchstens ein Preset, und nur dann, wenn alle Einstellungen genau seine sind
    markiert = [n for n, typ in _typen(at).items() if typ == "primary"]
    assert all(at.session_state[k] == v for n in markiert for k, v in P.preset_state(n).items())
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"
