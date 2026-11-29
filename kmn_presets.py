"""Permalink (Begrenzen, Auswahllisten prüfen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import kmn_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _spec(url_param, caster, key, lo=None, hi=None, choices=None):
    return SettingSpec(url_param, caster, C.DEFAULTS[key], lo, hi, choices)


SETTING_SPECS = {
    "ex1_v_select": _spec("plan_v", int, "ex1_v", choices=C.READY_SIZES),
    "atmost_select": _spec("fall", str, "atmost", choices=C.CASES_ATMOST),
    "open_v_select": _spec("frei_v", int, "open_v", choices=C.OPEN_SIZES),
    "method_select": _spec("verfahren", str, "method", choices=C.METHODS),
    "level_select": _spec("stufe_budget", int, "level", choices=C.LEVELS),
    "struct_v_select": _spec("dreh_v", int, "struct_v", choices=C.STRUCTURE_SIZES),
    "kind_select": _spec("bauart", str, "kind", choices=C.KINDS),
    "restart_select": _spec("neustarts", str, "restarts", choices=C.RESTART_CHOICES),
    "struct_budget_select": _spec("budget", int, "struct_budget", choices=C.STRUCTURE_BUDGETS),
    "affine_select": _spec("formel_v", int, "affine_v", choices=C.AFFINE_SIZES),
    "trap_v_select": _spec("falle_v", int, "trap_v", choices=C.READY_SIZES),
    "trap_kind_select": _spec("falle_bauart", str, "trap_kind", choices=C.KINDS),
    "matrix_select": _spec("matrix", str, "matrix", choices=tuple(C.MATRICES)),
    "d_slider": _spec("positive", int, "d", C.D_MIN, C.D_MAX),
    "compare_select": _spec("vergleich", str, "compare", choices=C.COMPARE_CHOICES),
    "seed_input": _spec("seed", int, "seed", 0, C.SEED_MAX),
}
PRESET_KEYS = {
    "ex1_v": "ex1_v_select", "atmost": "atmost_select", "open_v": "open_v_select", "method": "method_select", "level": "level_select",
    "struct_v": "struct_v_select", "kind": "kind_select", "restarts": "restart_select", "struct_budget": "struct_budget_select",
    "affine_v": "affine_select", "trap_v": "trap_v_select", "trap_kind": "trap_kind_select", "matrix": "matrix_select", "d": "d_slider",
    "compare": "compare_select", "seed": "seed_input",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(state_key: str, raw):
    """Der Wert aus der Adresszeile, auf die Grenzen begrenzt; None, wenn er nicht lesbar oder nicht in der Auswahlliste ist."""
    spec = SETTING_SPECS[state_key]
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None:
        return value if value in spec.choices else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(state_key, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def preset_state(name: str) -> dict:
    """Alle Einstellungen, die ein Preset setzt: seine Werte, sonst der Standard."""
    preset = C.PRESETS[name]
    return {state_key: preset.get(key, SETTING_SPECS[state_key].default) for key, state_key in PRESET_KEYS.items()}


def apply_preset(name):
    for state_key, value in preset_state(name).items():
        st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    for name in C.PRESETS:
        if all(st.session_state.get(state_key, SETTING_SPECS[state_key].default) == value for state_key, value in preset_state(name).items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
