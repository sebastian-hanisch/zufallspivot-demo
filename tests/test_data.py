"""Eingefrorene Daten: jedes Optimum mit oberer Schranke (gespeicherte Einteilung) und zweitem Beweis, jede Ladung zulässig,
Live-Rechnung gleich eingefrorenem Wert. Neu-Rechnen-Vergleiche als Band (rel 1e-9), nie auf das letzte Bit."""

from fractions import Fraction

import pytest

import orakel as O
import zpv_constants as C
import zpv_data as D
import zpv_evaluation as E
import zpv_pivot as P
import zpv_rules as R
import zpv_search as Q
from zpv_scenario import disturbed

ANN = dict(rel=1e-9, abs=1e-12)


@pytest.fixture(scope="module")
def daten():
    return D.load()


def instanzen_mit_optimum(daten):
    """(Name, Instanz, Datensatz) für jedes eingefrorene Optimum."""
    for familie, zeilen in daten["katalog"].items():
        for seed, zeile in enumerate(zeilen):
            yield f"katalog {familie} {seed}", D.catalog_instance(familie, 16, seed), zeile
    for schluessel, zeilen in daten["stoerung"].items():
        art, eps = schluessel.split("|")
        for seed, zeile in enumerate(zeilen):
            yield f"stoerung {schluessel} {seed}", disturbed(20, 10, art, float(eps), seed)[0], zeile
    for schluessel, zeilen in daten["gepflanzt"].items():
        gruppen, f = map(int, schluessel.split("|"))
        for seed, zeile in enumerate(zeilen):
            yield f"gepflanzt {schluessel} {seed}", D.planted_instance(gruppen, f, seed), zeile


def test_vollstaendigkeit(daten):
    assert set(daten["katalog"]) == set(daten["gross"]) == {"p30", "p50", "p70", "planted"}
    assert all(len(z) == C.CATALOG_SIZE for z in daten["katalog"].values())
    assert all(len(z) == C.CATALOG_SIZE for z in daten["gross"].values())
    assert set(daten["stoerung"]) == {D.cell_key(a, e) for a in C.KINDS for e in C.EPS_OPTIONS}
    assert all(len(z) == C.CLOUD_SIZE for z in daten["stoerung"].values())
    assert set(daten["gepflanzt"]) == {D.planted_key(g, f) for g in C.GROUP_OPTIONS for f in C.FLIP_OPTIONS}
    assert all(len(z) == C.CATALOG_SIZE for z in daten["gepflanzt"].values())
    assert len(daten["aufwand"]) == 90


def test_jede_gespeicherte_einteilung_erreicht_ihr_optimum(daten):
    """Obere Schranke: die Einteilung kostet genau den gespeicherten Wert (Paar für Paar nachgezählt)."""
    zahl = 0
    for name, inst, zeile in instanzen_mit_optimum(daten):
        assert zeile["bewiesen_milp"], name
        assert P.cost(inst, D.labels_from_text(zeile["labels"])) == zeile["opt"], name
        zahl += 1
    assert zahl == 120 + 2400 + 420
    for familie, zeilen in daten["gross"].items():
        for seed, zeile in enumerate(zeilen):
            assert P.cost(D.catalog_instance(familie, 40, seed), D.labels_from_text(zeile["bezug_labels"])) == zeile["bezug"]
            assert zeile["bezug_art"] == ("optimum" if familie == "planted" else "beste gefundene")


def test_jedes_optimum_hat_einen_zweiten_beweis(daten):
    arten = {}
    for name, _, zeile in instanzen_mit_optimum(daten):
        art = zeile["zweit"]["art"]
        assert art in ("dp", "dreiecke", "packung", "cpsat"), name
        arten[art] = arten.get(art, 0) + 1
    assert arten["dp"] == 120          # jedes Katalog-Optimum mit n = 16 per dynamischer Programmierung


def test_packungsbeweise_exakt_in_bruechen(daten):
    """Untere Schranke ohne Löser: Packung zulässig (in Brüchen) und echt größer als Optimum − 1."""
    zahl = 0
    for name, inst, zeile in instanzen_mit_optimum(daten):
        if zeile["zweit"]["art"] != "packung":
            continue
        y = D.decode_packing(zeile["zweit"]["y"])
        assert R.check_packing(inst, y), name
        assert zeile["opt"] - 1 < sum(y.values(), Fraction(0)) <= zeile["opt"], name
        zahl += 1
    assert zahl == 11          # so viele Optima beruhen auf einer gespeicherten Packung (README)


def test_dreiecksbeweise_stichprobe_mit_eigenem_sammler(daten):
    """Die Beweisart „disjunkte schlechte Dreiecke“ wird mit dem Löser-freien Sammler des Werkzeugs für jede Instanz und mit
    einer eigenen Fassung auf einer Stichprobe nachvollzogen."""
    import zpv_solvers as L

    eigene = 0
    for i, (name, inst, zeile) in enumerate(instanzen_mit_optimum(daten)):
        if zeile["zweit"]["art"] != "dreiecke":
            continue
        assert L.greedy_disjoint_triples(inst, target=zeile["opt"]) == zeile["opt"], name
        if name.startswith("stoerung") and i % 97 == 0:
            assert O.disjunkte_schlechte_dreiecke(inst.n, O.minus_set(inst)) == zeile["opt"], name
            eigene += 1
    assert eigene >= 20


def test_katalog_optima_gegen_eigene_dynamische_programmierung_stichprobe(daten):
    """Reines Python über alle Teilmengen bei n = 16 ist zu langsam; die eigene DP läuft deshalb auf 12 Personen gegen alle
    Einteilungen und die Werkzeug-DP (numpy) auf Katalog-Instanzen."""
    import zpv_solvers as L

    for familie, seed in (("p30", 0), ("p50", 7), ("p70", 11), ("planted", 29)):
        inst = D.catalog_instance(familie, 16, seed)
        assert L.optimum_dp(inst) == daten["katalog"][familie][seed]["opt"]
    from zpv_scenario import random_signs

    for seed in range(6):
        inst = random_signs(9, 50, seed)
        minus = O.minus_set(inst)
        assert L.optimum_dp(inst) == O.optimum_dp(9, minus) == O.optimum_aller_einteilungen(9, minus)


def test_cp_sat_weg_gegen_eigene_dynamische_programmierung():
    """Der Ersatzweg des Werkzeugs (kein eingefrorener Wert beruht auf ihm), an kleinen Instanzen gegen die eigene DP."""
    pytest.importorskip("ortools")
    import zpv_solvers as L
    from zpv_scenario import random_signs

    for seed in range(4):
        inst = random_signs(10, 50, seed)
        wert, bewiesen = L.optimum_cpsat(inst, 60.0)
        assert bewiesen and wert == O.optimum_dp(10, O.minus_set(inst))


def test_optimum_stichprobe_mit_milp_neu_geloest(daten):
    pytest.importorskip("scipy")
    import zpv_solvers as L

    stichprobe = [(D.catalog_instance(f, 16, 5), daten["katalog"][f][5]["opt"]) for f in ("p30", "p50", "p70", "planted")]
    stichprobe += [(D.planted_instance(g, f, 5), daten["gepflanzt"][D.planted_key(g, f)][5]["opt"]) for g in (2, 4) for f in (1, 64)]
    stichprobe += [(disturbed(20, 10, a, 0.10, 5)[0], daten["stoerung"][D.cell_key(a, 0.10)][5]["opt"]) for a in C.KINDS]
    for inst, wert in stichprobe:
        loesung, labels, bewiesen, _ = L.optimum_milp(inst)
        assert bewiesen and loesung == wert == P.cost(inst, labels)


def test_ladungen_zulaessig_und_durch_packung_als_optimal_belegt(daten):
    """n = 16: x zulässig in Brüchen, mitgespeicherte Packung zulässig und höchstens 0,01 darunter; Σx ≤ OPT.
    n = 40: x zulässig. Kein Löser nötig."""
    for familie, zeilen in daten["katalog"].items():
        for seed, zeile in enumerate(zeilen):
            inst = D.catalog_instance(familie, 16, seed)
            x, y = D.decode_cover(16, zeile["x"]), D.decode_packing(zeile["y"])
            assert R.check_cover(inst, x) and R.check_packing(inst, y)
            sx, sy = sum(x.values(), Fraction(0)), sum(y.values(), Fraction(0))
            assert 0 <= sx - sy < Fraction(1, 100)
            assert sy <= zeile["opt"]
            assert sx <= zeile["opt"]                                  # App: „≤ 3 · LP ≤ 3 · Optimum“
            assert zeile["lp"][2] <= 3 * float(sx) + 1e-9            # Zusage der Regel, jeder Gleichstandsweg
    for familie, zeilen in daten["gross"].items():
        for seed, zeile in enumerate(zeilen):
            inst = D.catalog_instance(familie, 40, seed)
            x = D.decode_cover(40, zeile["x"])
            assert R.check_cover(inst, x), (familie, seed)
            assert sum(x.values(), Fraction(0)) <= zeile["bezug"]
            assert zeile["lp"][2] <= 3 * float(sum(x.values())) + 1e-9


def test_katalog_live_gleich_eingefroren(daten):
    """Alle 120 Katalog-Instanzen: die App rechnet dieselben Werte, die in der Tabelle stehen."""
    for familie, zeilen in daten["katalog"].items():
        for seed, zeile in enumerate(zeilen):
            live = E.analyse_order(familie, seed, 1)
            assert live.opt == zeile["opt"]
            assert live.rows["random"][0] == pytest.approx(zeile["random"]["mean"], **ANN)
            assert live.rows["best100"][0] == pytest.approx(zeile["random"]["b100"], **ANN)
            for name in C.RULE_KEYS:
                assert list(live.rows[name]) == pytest.approx(zeile[name], **ANN), (familie, seed, name)
            assert list(live.ls) == zeile["ls"]
            assert live.rows["one"][0] == zeile["one"] and live.rows["singles"][0] == zeile["singles"]
            assert live.lp_range == (zeile["lp_nummerierung"]["min"], zeile["lp_nummerierung"]["max"])
            assert live.lp_range[0] - 1e-9 <= live.rows["lp"][0] <= live.lp_range[1] + 1e-9


def test_grosse_tabelle_stichprobe_neu_gerechnet(daten):
    for familie in ("p30", "p50", "p70", "planted"):
        for seed in (0, 11):
            zeile = daten["gross"][familie][seed]
            inst = D.catalog_instance(familie, 40, seed)
            dist = P.distribution(inst)[0]
            assert P.mean(dist) == pytest.approx(zeile["random"]["mean"], **ANN)
            assert P.expected_min(dist, 100) == pytest.approx(zeile["random"]["b100"], **ANN)
            x = D.decode_cover(40, zeile["x"])
            regeln = {"asc": R.degree_rule(inst, True), "desc": R.degree_rule(inst, False), "greedy": R.greedy_rule(inst),
                      "lp": R.lp_rule(inst, x), "cond": R.condexp_rule(inst)}
            for name, regel in regeln.items():
                d = P.distribution(inst, regel)[0]
                assert [P.mean(d), min(d), max(d)] == pytest.approx(zeile[name], **ANN), (familie, seed, name)
            assert Q.pivot_then_descend(inst, C.LS_STARTS, D.ls_key(familie, 40, seed)) == zeile["ls"]
            assert zeile["bezug"] <= min(min(dist), zeile["one"])
    # in allen 120 Instanzen liegt keine gezeigte Zeile unter dem Bezug, also kein Verhältnis unter 1
    for familie, zeilen in daten["gross"].items():
        for seed, zeile in enumerate(zeilen):
            unterste = min([zeile["random"]["min"], min(zeile["ls"]), zeile["one"], zeile["singles"]] + [zeile[n][1] for n in C.RULE_KEYS])
            assert zeile["bezug"] <= unterste, (familie, seed)


def test_aufwand_stichprobe_neu_gerechnet(daten):
    from zpv_rng import SplitMix64
    from zpv_scenario import STROM_NACHBESSERN, derive_seed

    for zeile in daten["aufwand"][::13]:
        inst = D.catalog_instance(zeile["family"], 40, zeile["seed"])
        rng = SplitMix64(derive_seed(STROM_NACHBESSERN, 92, C.PLUS_PERCENT[zeile["family"]], zeile["seed"]))
        bester, gelesen = Q.best_of_pivot_runs(inst, 100, rng)
        assert (bester, gelesen) == (zeile["best100_gezogen"], zeile["budget"])
        ls, neustarts, ls_gelesen = Q.restarts_within(inst, gelesen, rng, 8)
        assert (ls, neustarts, ls_gelesen) == (zeile["ls"], zeile["neustarts"], zeile["ls_gelesen"])
    assert all(r["ls_gelesen"] <= r["budget"] for r in daten["aufwand"])


def test_stoerung_live_gleich_eingefroren_stichprobe(daten):
    for art in C.KINDS:
        for eps in C.EPS_OPTIONS:
            for seed in range(0, C.CLOUD_SIZE, 7):
                zeile = daten["stoerung"][D.cell_key(art, eps)][seed]
                live = E.analyse_disturbed(art, eps, seed)
                assert (live.opt, live.flips, live.free, live.one) == (zeile["opt"], zeile["umgedreht"], zeile["frei"], zeile["one"])
                assert live.mean == pytest.approx(zeile["mean"], **ANN)
                assert live.best100 == pytest.approx(zeile["b100"], **ANN)
                assert live.share_opt == pytest.approx(zeile["popt"], **ANN)


def test_gepflanzt_live_gleich_eingefroren_stichprobe(daten):
    for gruppen in C.GROUP_OPTIONS:
        for f in C.FLIP_OPTIONS:
            for seed in (1, 17, 29):
                zeile = daten["gepflanzt"][D.planted_key(gruppen, f)][seed]
                live = E.analyse_planted(gruppen, f, seed)
                assert live.proven and live.opt == zeile["opt"]
                assert live.mean == pytest.approx(zeile["random"]["mean"], **ANN)
                assert live.median == zeile["random"]["median"]
                assert live.best10 == pytest.approx(zeile["random"]["b10"], **ANN)
                assert live.best100 == pytest.approx(zeile["random"]["b100"], **ANN)
                assert live.share_opt == pytest.approx(zeile["popt"], **ANN)
                assert list(live.ls) == zeile["ls"]


def test_zeitgrenze_mit_und_ohne_loesung(monkeypatch):
    """Ersatzlöser: status 1 mit Lösung heißt „nicht bewiesen“, ohne Lösung gibt es eine Meldung statt „unzulässig“."""
    optimize = pytest.importorskip("scipy.optimize")
    import numpy as np
    import zpv_solvers as L
    from zpv_scenario import pair_family

    inst = pair_family(6, 1)
    paare = 15

    class LP:
        status = 0
        message = "ok"
        x = np.full(paare, 0.5)          # gebrochen, damit das ganzzahlige Programm läuft

    class MitLoesung:
        status = 1
        message = "Zeitgrenze"
        x = np.zeros(paare)              # alle zusammen
        fun = 0.0

    class OhneLoesung:
        status = 1
        message = "Zeitgrenze"
        x = None
        fun = None

    monkeypatch.setattr(optimize, "linprog", lambda *a, **k: LP())
    monkeypatch.setattr(optimize, "milp", lambda *a, **k: MitLoesung())
    wert, _, bewiesen, ganz = L.optimum_milp(inst)
    assert wert == 1 and not bewiesen and not ganz
    monkeypatch.setattr(optimize, "milp", lambda *a, **k: OhneLoesung())
    with pytest.raises(RuntimeError, match="Lösbarkeit offen"):
        L.optimum_milp(inst)


def test_check_rechnet_die_umnummerierungen_neu(monkeypatch, daten):
    """--check darf die Werte nach dem Umnummerieren nicht aus der Datei übernehmen: Ein verfälschter Wert muss auffallen."""
    pytest.importorskip("scipy")
    import zpv_make_data as M

    monkeypatch.setattr(C, "CATALOG_SIZE", 1)
    verfaelscht = {f: [dict(z[0], lp_nummerierung={"min": -1.0, "max": -1.0, "geaendert": 99})] for f, z in daten["katalog"].items()}
    neu = M.section_katalog(old=verfaelscht, check=True)
    for familie, zeilen in neu.items():
        n = zeilen[0]["lp_nummerierung"]
        assert n["min"] - 1e-9 <= zeilen[0]["lp"][0] <= n["max"] + 1e-9 and 0 <= n["geaendert"] <= M.LP_RENUMBERINGS, familie
    probleme: list = []
    M.compare(verfaelscht["p30"], neu["p30"], "katalog.p30", probleme)
    assert any("lp_nummerierung" in zeile for zeile in probleme)


def test_milp_wird_mit_strenger_luecke_gerufen():
    text = (D.DATA_FILE.parent / "tools" / "zpv_solvers.py").read_text(encoding="utf-8")
    assert text.count("res = milp(") == 1 and text.count('"mip_rel_gap": 0.0') == 1


def test_app_braucht_keinen_loeser():
    """In der App und ihren Modulen kommt weder scipy noch ortools vor; alle Löser-Ergebnisse sind eingefroren."""
    wurzel = D.DATA_FILE.parent
    for pfad in wurzel.glob("*.py"):
        text = pfad.read_text(encoding="utf-8")
        assert "import scipy" not in text and "from scipy" not in text and "ortools" not in text, pfad.name
