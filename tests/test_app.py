"""Oberfläche mit AppTest: Standard, jedes Preset, jeder Knopf, jeder Regler am Rand (auch die der Experimente), Permalink."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import zpv_constants as C

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def frisch(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in query.items():
        at.query_params[name] = wert
    at.run()
    ohne_fehler(at)
    return at


def ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def texte(at) -> str:
    teile = []
    for art in ("success", "info", "warning", "markdown", "caption"):
        teile += [e.value for e in getattr(at, art)]
    return "\n".join(teile)


def wert(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_startseite_zeigt_hauptansicht_und_alle_abschnitte():
    at = frisch()
    ueberschriften = [h.value for h in at.subheader] + [m.value for m in at.markdown if m.value.startswith("## ")]
    for teil in ("Ein Erwartungswert, zehn Verhalten", "Kernfrage", "Experiment 2", "Experiment 3", "Experiment 4", "Wo die Annahmen enden"):
        assert any(teil in u for u in ueberschriften), teil
    assert wert(at, "Optimum (Widersprüche)") == "1"
    assert wert(at, "Ein Lauf im Erwartungswert") == "2,70-fach"
    assert wert(at, "Anteil optimaler Läufe") == "90 %"


def test_einleitung_hat_beide_leitfragen_wortgleich_und_den_brueckensatz():
    text = texte(frisch())
    assert "Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?" in text
    assert ("In „Aus dem Erwartungswert wird ein Verfahren“ hielt jede Reihenfolge die Zusage. Beim Zufalls-Pivot ist die Reihenfolge der "
            "Zufall, zugesagt ist ein Mittelwert; einfache feste Regeln wie die zwei nach Grad haben keine Konstante.") in text
    assert "Die gebaute Familie ist leicht" in text and "ausgedacht" in text
    assert "Teuer wird ein Pivot-Lauf, wenn sein erster Pivot" in text and "Schwierig macht sie" not in text
    assert "**Gleich ist der Erwartungswert als Vielfaches des Optimums**" in text
    # das LP und das schlechte Dreieck sind vor der Tabelle erklärt
    assert 0 <= text.find("**LP** steht für lineares Programm") and 0 <= text.find("Ein **schlechtes Dreieck** sind")
    assert "Die Pivot-Regeln bilden die Gruppe wie der Zufalls-Pivot" in text and "(vom Pivot geerbt)" in text
    assert "Der Pivot-Start ist dafür hier nicht nötig" in text and "Mehr Umnummerierungen können mehr" not in text


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_setzt_die_regler(name):
    at = frisch()
    at.sidebar.button(key=f"preset_{name}").click().run()
    ohne_fehler(at)
    assert at.sidebar.slider(key="m_slider").value == C.PRESETS[name]["m"]
    assert at.sidebar.select_slider(key="k_slider").value == C.PRESETS[name]["k"]
    assert wert(at, "Ein Lauf im Erwartungswert") == "2,70-fach"       # „E bleibt 2,70“ für jedes m'


def test_jeder_knopf_laeuft_ohne_fehler():
    labels = [(b.label, b.key) for b in frisch().button]
    for label, _ in labels:
        at = frisch()
        knopf = next(b for b in at.button if b.label == label)
        if knopf.disabled:
            continue
        knopf.click().run()
        ohne_fehler(at)


def test_schrittweise_durch_den_lauf():
    at = frisch()
    knopf = lambda label: next(b for b in at.button if b.label == label)   # noqa: E731
    knopf("Von vorn").click().run()
    ohne_fehler(at)
    assert "Schritt 0 von" in texte(at)
    for _ in range(25):
        if knopf("Nächster Pivot").disabled:
            break
        knopf("Nächster Pivot").click().run()
        ohne_fehler(at)
    assert "Fertig nach" in texte(at)
    knopf("Von vorn").click().run()
    knopf("Zu Ende").click().run()
    assert "Fertig nach" in texte(at)
    # ein anderes m' beginnt wieder beim fertigen Lauf
    knopf("Von vorn").click().run()
    at.sidebar.slider(key="m_slider").set_value(4).run()
    assert "Fertig nach" in texte(at)


@pytest.mark.parametrize("m, seed", [(1, 1), (10, 1), (9, 3)])
def test_schalter_nachbessern_zeigt_kosten_vorher_nachher(m, seed):
    at = frisch(m=str(m), seed=str(seed))
    at.toggle(key="repair_toggle").set_value(True).run()
    ohne_fehler(at)
    assert f"→ {m}** Widersprüche durch Nachbessern" in texte(at)


@pytest.mark.parametrize("rand", ["min", "max"])
def test_alle_regler_gemeinsam_am_rand(rand):
    at = frisch()
    pick = (lambda folge: folge[0]) if rand == "min" else (lambda folge: folge[-1])
    at.sidebar.slider(key="m_slider").set_value(pick([C.M_MIN, C.M_MAX]))
    at.sidebar.select_slider(key="k_slider").set_value(pick(C.K_OPTIONS))
    at.sidebar.number_input(key="seed_input").set_value(pick([0, C.SEED_MAX]))
    at.selectbox(key="e2_family").set_value(pick(C.FAMILIES))
    at.selectbox(key="e3_kind").set_value(pick(C.KINDS))
    at.select_slider(key="e3_eps").set_value(pick(C.EPS_OPTIONS))
    at.slider(key="e3_seed").set_value(pick([0, C.CLOUD_SIZE - 1]))
    at.radio(key="e4_groups").set_value(pick(C.GROUP_OPTIONS))
    at.select_slider(key="e4_flips").set_value(pick(C.FLIP_OPTIONS))
    at.slider(key="e4_seed").set_value(pick([0, C.CATALOG_SIZE - 1]))
    at.run()
    ohne_fehler(at)
    if not at.slider(key="e2_seed").disabled:           # bei der Paarfamilie ist der Seed ohne Wirkung und abgeschaltet
        at.slider(key="e2_seed").set_value(pick([0, C.CATALOG_SIZE - 1])).run()
        ohne_fehler(at)


@pytest.mark.parametrize("familie", C.FAMILIES)
def test_experiment_zwei_jede_familie_und_seed_nur_wo_er_wirkt(familie):
    at = frisch(m="10")
    at.selectbox(key="e2_family").set_value(familie).run()
    ohne_fehler(at)
    assert at.slider(key="e2_seed").disabled == (familie == "pair")
    if familie == "pair":
        assert "Keine Reihenfolge hilft" in texte(at) and "nach jedem Pivot-Lauf das Optimum" in texte(at)
    else:
        assert "Mehr Umnummerierungen können mehr" in texte(at) and "In diesen 20 Starts liegt" in texte(at)
        at.slider(key="e2_seed").set_value(29).run()
        ohne_fehler(at)


@pytest.mark.parametrize("art", C.KINDS)
def test_experiment_drei_jede_art_mit_jeder_rate(art):
    at = frisch()
    at.selectbox(key="e3_kind").set_value(art).run()
    for eps in C.EPS_OPTIONS:
        at.select_slider(key="e3_eps").set_value(eps).run()
        ohne_fehler(at)


@pytest.mark.parametrize("gruppen", C.GROUP_OPTIONS)
def test_experiment_vier_jede_zahl_falscher_urteile(gruppen):
    at = frisch()
    at.radio(key="e4_groups").set_value(gruppen).run()
    for f in C.FLIP_OPTIONS:
        at.select_slider(key="e4_flips").set_value(f).run()
        ohne_fehler(at)
        assert "von 20 Starts" in texte(at)


def test_permalink_wird_uebernommen_und_begrenzt():
    at = frisch(m="7", k="30", seed="12")
    assert at.sidebar.slider(key="m_slider").value == 7
    assert at.sidebar.select_slider(key="k_slider").value == 30
    assert at.sidebar.number_input(key="seed_input").value == 12
    at = frisch(m="99", k="7", seed="-4")
    assert at.sidebar.slider(key="m_slider").value == 10
    assert at.sidebar.select_slider(key="k_slider").value == 5
    assert at.sidebar.number_input(key="seed_input").value == 0
    at = frisch(m="abc", k="", seed="1e400")
    assert at.sidebar.slider(key="m_slider").value == C.DEFAULT_M


def test_adresszeile_spiegelt_die_seitenleiste():
    at = frisch()
    at.sidebar.slider(key="m_slider").set_value(6).run()
    assert str(at.query_params["m"]).strip("[']") == "6"


def test_pdf_erst_nach_klick():
    at = frisch()
    assert not at.get("download_button")
    next(b for b in at.button if b.label.startswith("PDF")).click().run()
    ohne_fehler(at)
    assert len(at.get("download_button")) == 1
    # nach einer Änderung gilt das alte Blatt nicht mehr
    at.sidebar.slider(key="m_slider").set_value(3).run()
    assert not at.get("download_button")


def test_tabellen_haben_alle_zeilen():
    at = frisch()
    zellen, gepflanzt = at.dataframe[0].value, at.dataframe[1].value
    assert list(zellen.index) == [C.ROW_LABELS[z] for z in C.TABLE_ROWS] and len(zellen.columns) == 4
    assert list(gepflanzt["f"]) == [str(f) for f in C.FLIP_OPTIONS]
