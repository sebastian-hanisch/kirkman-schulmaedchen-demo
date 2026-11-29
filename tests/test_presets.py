"""Presets: Vollständigkeit, gültige Werte, verschiedene Zustände, Ausgangseinstellung; Permalink-Werte werden begrenzt oder verworfen."""

import kmn_constants as C
import kmn_presets as P


def test_jedes_preset_hat_eine_hilfe_und_nur_bekannte_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for name in C.PRESETS:
        for key, value in P.preset_state(name).items():
            spec = P.SETTING_SPECS[key]
            if spec.choices is not None:
                assert value in spec.choices, (name, key)
            else:
                assert spec.lo <= value <= spec.hi, (name, key)


def test_presets_ergeben_verschiedene_zustaende_und_das_erste_ist_der_standard():
    states = [tuple(sorted(P.preset_state(name).items())) for name in C.PRESETS]
    assert len(set(states)) == len(states)
    first = next(iter(C.PRESETS))
    assert P.preset_state(first) == {key: spec.default for key, spec in P.SETTING_SPECS.items()}


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS) and set(P.PRESET_KEYS) == set(C.DEFAULTS)


def test_auswahllisten():
    assert P.SETTING_SPECS["atmost_select"].choices == C.CASES_ATMOST
    assert set(C.METHOD_LABELS) == set(C.METHODS) and set(C.MATRIX_LABELS) == set(C.MATRICES)
    assert set(C.COMPARE_LABELS) == set(C.COMPARE_CHOICES) and set(C.RESTART_LABELS) == set(C.RESTART_CHOICES)


def test_permalink_werte():
    assert P.parse_value("d_slider", "9") == C.D_MAX
    assert P.parse_value("d_slider", "x") is None
    assert P.parse_value("struct_v_select", "81") is None and P.parse_value("struct_v_select", "63") == 63
    assert P.parse_value("atmost_select", "12/5") == "12/5" and P.parse_value("atmost_select", "12/6") is None
    assert P.parse_value("seed_input", "-3") == 0
