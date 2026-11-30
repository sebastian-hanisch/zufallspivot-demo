"""Presets: Vollständigkeit, gültige Werte, Standard = erstes Preset, und jedes Preset zeigt, was seine Hilfe verspricht."""

import pytest

import zpv_constants as C
import zpv_evaluation as E
import zpv_presets as P

VERSPRECHEN = {
    "Ein Streit unter 20": ("warning", ("90 %", "das 18-Fache", "keine Grenze je Lauf")),
    "Fünf Streitpaare": ("success", ("Wiederholen reicht", "k = 10")),
    "Fast jeder hat jemanden": ("info", ("Wiederholen hilft teilweise", "braucht es 29 Läufe")),
    "Jeder hat jemanden": ("warning", ("Wiederholen bringt nichts", "2,7-mal")),
}


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(VERSPRECHEN)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert "gewählt" in C.PRESET_HELP[name]                    # nach Ansicht gewählte Werte sind gekennzeichnet
        assert preset["seed"] == 1                                  # Auswahlregel: Zufalls-Seed 1


def test_preset_werte_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert C.M_MIN <= preset["m"] <= C.M_MAX and preset["k"] in C.K_OPTIONS and 0 <= preset["seed"] <= C.SEED_MAX


def test_standard_ist_das_erste_preset():
    erstes = next(iter(C.PRESETS.values()))
    assert (erstes["m"], erstes["k"], erstes["seed"]) == (C.DEFAULT_M, C.DEFAULT_K, C.DEFAULT_SEED)
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name", list(VERSPRECHEN))
def test_preset_zeigt_was_es_verspricht(name):
    preset = C.PRESETS[name]
    a = E.analyse_main(preset["m"], preset["k"], preset["seed"])
    art, text = E.verdict_main(a.m, a.k, a.opt, a.dist, a.share_opt, a.best_k, a.runs_needed)
    erwartete_art, teile = VERSPRECHEN[name]
    assert art == erwartete_art
    for teil in teile:
        assert teil in text, (name, text)


def test_hilfetexte_stimmen_mit_den_zahlen():
    anteil = {name: E.analyse_main(p["m"], p["k"], p["seed"]) for name, p in C.PRESETS.items()}
    assert anteil["Ein Streit unter 20"].share_opt == pytest.approx(0.9)
    assert max(anteil["Ein Streit unter 20"].dist) == 18 * anteil["Ein Streit unter 20"].opt
    assert anteil["Fünf Streitpaare"].share_opt == pytest.approx(0.5)
    assert anteil["Fast jeder hat jemanden"].share_opt == pytest.approx(0.1)
    assert anteil["Fast jeder hat jemanden"].runs_needed > 10
    jeder = anteil["Jeder hat jemanden"]
    assert jeder.share_opt == 0 and jeder.best_k == pytest.approx(27.0) and list(jeder.dist) == [27]


def test_der_gezogene_lauf_je_preset():
    """Mit Zufalls-Seed 1: welcher Lauf zu sehen ist (nach der Auswahlregel, nicht ausgesucht)."""
    kosten = {name: E.analyse_main(p["m"], p["k"], p["seed"]).run.cost for name, p in C.PRESETS.items()}
    assert kosten["Jeder hat jemanden"] == 27
    for name, p in C.PRESETS.items():
        assert kosten[name] in (p["m"], 17 + p["m"])


def test_auswahlregel_der_stoerung():
    from zpv_scenario import disturbed

    seed = E.default_disturbed_seed()
    assert seed >= 1 and disturbed(20, 10, C.DEFAULT_KIND, C.DEFAULT_EPS, seed)[1]
    assert all(not disturbed(20, 10, C.DEFAULT_KIND, C.DEFAULT_EPS, s)[1] for s in range(1, seed))
    klein = E.default_disturbed_seed("alle", 0.005)
    assert disturbed(20, 10, "alle", 0.005, klein)[1] and all(not disturbed(20, 10, "alle", 0.005, s)[1] for s in range(1, klein))


def test_standardwerte_der_experimente():
    assert C.DEFAULT_FAMILY == C.FAMILIES[0] == "pair"
    assert C.DEFAULT_SEED == 1 and C.DEFAULT_GROUPS in C.GROUP_OPTIONS and C.DEFAULT_FLIPS in C.FLIP_OPTIONS
    assert C.DEFAULT_EPS in C.EPS_OPTIONS and C.DEFAULT_KIND in C.KINDS


def test_permalink_begrenzt_und_rastet_ein():
    assert P.clamp(P.SETTING_SPECS["m_slider"], 99) == 10 and P.clamp(P.SETTING_SPECS["m_slider"], -3) == 1
    assert P.clamp(P.SETTING_SPECS["k_slider"], 7) == 5 and P.clamp(P.SETTING_SPECS["k_slider"], 8) == 10
    assert P.clamp(P.SETTING_SPECS["k_slider"], 4) == 3 and P.clamp(P.SETTING_SPECS["k_slider"], 10 ** 6) == 100
    assert P.clamp(P.SETTING_SPECS["seed_input"], -1) == 0
