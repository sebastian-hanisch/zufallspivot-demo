"""Jede Zahl der README: nachgerechnet über dieselben Auswertungsfunktionen wie in der App.

Exakte Größen (Verteilungen, Formeln) werden mit rel 1e-9 verglichen, Zellmittel auf die in der README genannte Stellenzahl.
Zählungen sind ganze Zahlen."""

import re
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from statistics import mean, stdev

import pytest

import orakel as O
import readme_tabellen as T
import zpv_constants as C
import zpv_data as D
import zpv_evaluation as E
import zpv_pivot as P
import zpv_rules as R
import zpv_search as Q
from zpv_rng import SplitMix64
from zpv_scenario import derive_seed, disturbed, from_minus, pair_family

README = Path(__file__).resolve().parent.parent / "README.md"


def auf(wert, stellen):
    return pytest.approx(wert, abs=0.5 * 10 ** -stellen + 1e-12)


# --- Paarfamilie ----------------------------------------------------------------------------------------------------------------------------

TABELLE = {   # m': (Anteil optimal, teurer Lauf / OPT, bester von 3, von 10, von 100)
    1: (0.9, 18.00, 1.017, 1.000, 1.000),
    3: (0.7, 6.67, 1.153, 1.000, 1.000),
    5: (0.5, 4.40, 1.425, 1.003, 1.000),
    8: (0.2, 3.13, 2.088, 1.228, 1.000),
    10: (0.0, 2.70, 2.700, 2.700, 2.700),
}


@pytest.mark.parametrize("m", list(TABELLE))
def test_tabelle_n_zwanzig(m):
    anteil, teuer, b3, b10, b100 = TABELLE[m]
    dist = P.distribution(pair_family(20, m))[0]
    assert P.prob_of(dist, m) == pytest.approx(anteil)
    assert max(dist) / m == pytest.approx(float(F(17 + m, m))) and max(dist) / m == auf(teuer, 2)
    assert P.mean(dist) / m == pytest.approx(2.7)
    for k, soll in ((3, b3), (10, b10), (100, b100)):
        assert P.expected_min(dist, k) / m == auf(soll, 3)


def test_erwartungswert_fuer_jedes_m_bei_jeder_groesse_bis_zwanzig():
    for n in range(3, 21):
        for m in range(1, n // 2 + 1):
            assert P.mean(P.distribution(pair_family(n, m))[0]) / m == pytest.approx(3 - 6 / n)
    # bei n = 2 gilt „OPT = m′“ nicht: „alle einzeln“ verletzt nichts (daher die Voraussetzung n ≥ 3)
    assert P.singles_cost(pair_family(2, 1)) == 0


def test_gleich_ist_das_vielfache_nicht_die_zahl_der_widersprueche():
    werte = [P.mean(P.distribution(pair_family(20, m))[0]) for m in range(1, 11)]
    assert werte == pytest.approx([2.7 * m for m in range(1, 11)]) and (min(werte), max(werte)) == pytest.approx((2.7, 27.0))


def test_vier_regeln_liefern_bis_m_neun_das_optimum():
    """Dieselbe Gruppenbildung, anderer Pivot: bis m′ = 9 gibt es Regeln, die das Optimum treffen; bei m′ = 10 trifft es keine."""
    for m in range(1, 11):
        inst = D.pair_instance(m)
        regeln = {"desc": R.degree_rule(inst, False), "greedy": R.greedy_rule(inst), "lp": R.lp_rule(inst, D.pair_cover(m)),
                  "cond": R.condexp_rule(inst)}
        soll = m if m <= 9 else 27
        for name, regel in regeln.items():
            assert list(P.distribution(inst, regel)[0]) == [soll], (m, name)
        assert list(P.distribution(inst, R.degree_rule(inst, True))[0]) == [17 + m]


def test_laeufe_bis_95_prozent():
    assert [E.runs_needed(m) for m in range(1, 11)] == [2, 2, 3, 4, 5, 6, 9, 14, 29, None]


def test_sechs_personen():
    for m, soll in ((1, {1: F(2, 3), 4: F(1, 3)}), (2, {2: F(1, 3), 5: F(2, 3)}), (3, {6: F(1)})):
        dist = P.distribution(pair_family(6, m))[0]
        assert {k: F(v).limit_denominator(100) for k, v in dist.items()} == soll
        assert P.mean(dist) / m == pytest.approx(2.0)


def test_gradfamilien_bei_n_zwanzig_und_optimum_des_sterns():
    n = 20
    ein_paar = pair_family(n, 1)
    assert list(P.distribution(ein_paar, R.degree_rule(ein_paar, True))[0]) == [18]
    stern = from_minus(n, list(combinations(range(1, n), 2)))
    assert list(P.distribution(stern, R.degree_rule(stern, False))[0]) == [171]
    # Optimum des Sterns: Die Außenknoten paarweise „passt nicht“, also zählt nur, wie viele k bei der Mitte sitzen
    werte = [(n - 1 - k) + k * (k - 1) // 2 for k in range(n)]
    assert min(werte) == 18 == P.cost(stern, [0, 0] + list(range(1, n - 1)))
    for klein in (6, 7, 8):                                      # dasselbe gegen alle Einteilungen
        minus = frozenset(combinations(range(1, klein), 2))
        assert O.optimum_aller_einteilungen(klein, minus) == klein - 2


def test_genau_ein_gekipptes_urteil():
    a, b = E.analyse_single("A"), E.analyse_single("B")
    assert a.opt == 9 and b.opt == 11
    assert a.mean / a.opt == pytest.approx(2.7) and a.best100 / a.opt == auf(1.0001, 4) and a.share_opt == pytest.approx(0.1) and a.free == 2
    assert {k: round(v, 12) for k, v in b.dist.items()} == {26: 0.1, 28: 0.8, 41: 0.1}
    assert b.mean == pytest.approx(29.1) and b.mean / 11 == auf(2.645, 3) and b.best100 / 11 == auf(2.364, 3)
    assert b.free == 0 and b.share_opt == 0 and min(b.dist) > b.opt
    # Optimum 9 und 11: „alle in eine Gruppe“ und ebenso viele schlechte Dreiecke ohne gemeinsames Paar
    for eintrag in (a, b):
        assert O.disjunkte_schlechte_dreiecke(20, O.minus_set(eintrag.inst)) == eintrag.opt


@pytest.mark.parametrize("fall, anzahl", [("A", 10), ("B", 180)])
def test_alle_190_einzelfaelle_sind_je_gleich(fall, anzahl):
    basis = {(2 * i, 2 * i + 1) for i in range(10)}
    referenz = E.analyse_single(fall)
    zahl = 0
    for paar in combinations(range(20), 2):
        if (paar in basis) != (fall == "A"):
            continue
        inst = from_minus(20, basis.symmetric_difference([paar]))
        dist = P.distribution(inst)[0]
        assert sorted(dist) == sorted(referenz.dist)
        assert all(dist[k] == pytest.approx(referenz.dist[k]) for k in dist)
        assert P.one_group_cost(inst) == referenz.opt
        zahl += 1
    assert zahl == anzahl


# --- Experiment 2: Zellentabelle -----------------------------------------------------------------------------------------------------------

FAMILIEN = ("p30", "p50", "p70", "planted")


@pytest.mark.parametrize("tabelle", list(T.ALLE))
def test_readme_tabellen_zeilengenau(tabelle):
    """Jede Zeile der fünf Zahlentabellen steht so in der README, wie sie aus den Daten entsteht (Rundung wie in der App)."""
    readme = README.read_text(encoding="utf-8")
    zeilen = T.ALLE[tabelle]()
    assert zeilen
    for zeile in zeilen:
        assert zeile in readme, zeile


def katalog(familie):
    return D.load()["katalog"][familie]


def test_gier_liegt_in_allen_acht_zellmitteln_vor_beiden_gradregeln_auch_mit_unguenstigstem_gleichstand():
    for name, feld in (("katalog", "opt"), ("gross", "bezug")):
        for familie in FAMILIEN:
            zeilen = D.load()[name][familie]
            gier_teuerst = mean(r["greedy"][2] / r[feld] for r in zeilen)
            for grad in ("asc", "desc"):
                assert gier_teuerst < mean(r[grad][1] / r[feld] for r in zeilen), (name, familie, grad)


def test_gradregel_je_instanz_gegen_gier():
    alle = [r for f in FAMILIEN for r in katalog(f)]
    for grad in ("asc", "desc"):
        assert sum(r[grad][0] < r["greedy"][0] - 1e-9 for r in alle) == 0          # Mittel über die Gleichstände
        assert sum(r[grad][1] < r["greedy"][2] for r in alle) == 1                 # günstigster gegen teuersten Gier-Weg
        assert sum(r[grad][2] < r["greedy"][1] for r in alle) == 0


GRADRICHTUNG = {   # Familie: (aufsteigend unter, über, in jedem Gleichstandsweg unter, über), dasselbe absteigend
    "p30": ((30, 0, 26, 0), (1, 29, 1, 27)),
    "p50": ((15, 15, 10, 7), (9, 21, 7, 19)),
    "p70": ((2, 28, 1, 24), (29, 1, 26, 0)),
    "planted": ((29, 1, 22, 0), (0, 30, 0, 26)),
}


@pytest.mark.parametrize("familie", FAMILIEN)
def test_gradrichtung_je_instanz_gegen_das_zufallsmittel(familie):
    for grad, soll in zip(("asc", "desc"), GRADRICHTUNG[familie]):
        zeilen = katalog(familie)
        ist = (sum(r[grad][0] < r["random"]["mean"] - 1e-9 for r in zeilen), sum(r[grad][0] > r["random"]["mean"] + 1e-9 for r in zeilen),
               sum(r[grad][2] < r["random"]["mean"] - 1e-9 for r in zeilen), sum(r[grad][1] > r["random"]["mean"] + 1e-9 for r in zeilen))
        assert ist == soll, (familie, grad)


def test_die_bessere_gradrichtung_kippt_mit_der_dichte():
    for n in (16, 40):
        z = E.cell_table(n)
        assert z["p30"]["asc"] < z["p30"]["random"] < z["p30"]["desc"]
        assert z["p70"]["desc"] < z["p70"]["random"] < z["p70"]["asc"]


GEPAART = {   # (n, Familie): (LP − Gier, SE), (LP − bedingte Erwartung, SE), (LP − bester von 100, SE)
    (16, "p30"): ((0.063, 0.014), (0.043, 0.015), (0.034, 0.015)),
    (16, "p50"): ((0.119, 0.015), (0.125, 0.017), (0.114, 0.016)),
    (16, "p70"): ((0.057, 0.018), (0.058, 0.018), (0.059, 0.018)),
    (40, "p30"): ((0.039, 0.006), (0.031, 0.008), (-0.035, 0.006)),
    (40, "p50"): ((0.077, 0.007), (0.088, 0.007), (0.065, 0.007)),
    (40, "p70"): ((0.038, 0.013), (0.038, 0.013), (0.031, 0.013)),
}


@pytest.mark.parametrize("zelle", list(GEPAART))
def test_lp_regel_gepaart_in_den_sechs_zufallszellen(zelle):
    n, familie = zelle
    zeilen = D.load()["katalog" if n == 16 else "gross"][familie]
    bezug = [r["opt"] if n == 16 else r["bezug"] for r in zeilen]
    for gegner, (soll, soll_se) in zip(("greedy", "cond", "b100"), GEPAART[zelle]):
        andere = [r["random"]["b100"] if gegner == "b100" else r[gegner][0] for r in zeilen]
        diff = [(r["lp"][0] - a) / b for r, a, b in zip(zeilen, andere, bezug)]
        m, se = mean(diff), stdev(diff) / len(diff) ** 0.5
        assert m == auf(soll, 3) and se == auf(soll_se, 3), (zelle, gegner, m, se)
        assert abs(m) > 2 * se                                      # in jeder genannten Zelle trennbar (2 Standardfehler)


def test_pivot_mit_nachbessern_hat_in_den_sechs_zufallszellen_das_kleinste_mittel():
    for n in (16, 40):
        z = E.cell_table(n)
        for familie in ("p30", "p50", "p70"):
            assert z[familie]["ls"] == min(z[familie].values()), (n, familie)
    assert E.cell_table(40)["p70"]["one"] == auf(1.001, 3) and E.cell_table(40)["p70"]["ls"] == auf(1.000, 3)


def test_siebzig_prozent_eine_gruppe_billiger_als_jede_pivot_zeile():
    for n, billiger, bezug in ((16, 16, 15), (40, 30, 26)):
        zeilen = D.load()["katalog" if n == 16 else "gross"]["p70"]
        pivot = lambda r: [r["random"]["mean"], r["random"]["b100"]] + [r[k][0] for k in C.RULE_KEYS]   # noqa: E731
        assert sum(all(r["one"] < v - 1e-9 for v in pivot(r)) for r in zeilen) == billiger
        assert sum(r["one"] == (r["opt"] if n == 16 else r["bezug"]) for r in zeilen) == bezug
        assert sum(r["one"] < r["random"]["mean"] for r in zeilen) == 30
        z = E.cell_table(n)["p70"]
        assert z["one"] < min(z[k] for k in C.PIVOT_ROWS)


def test_umnummerieren_und_neu_geloestes_lp():
    s = E.renumbering_summary()
    assert s["instanzen"] == 120 and s["geaendert"] == 8 and s["groesste"] == auf(0.278, 3)
    je = {f: sum(r["lp_nummerierung"]["max"] - r["lp_nummerierung"]["min"] > 1e-9 for r in katalog(f)) for f in FAMILIEN}
    assert je == {"p30": 4, "p50": 0, "p70": 4, "planted": 0}


def test_restmengen():
    assert max(r["random"]["states"] for f in FAMILIEN for r in katalog(f)) == 1174
    assert max(r["random"]["states"] for f in FAMILIEN for r in D.load()["gross"][f]) == 70683
    assert max(r["random"]["states"] for z in D.load()["gepflanzt"].values() for r in z) == 9013


def test_beweisarten_der_eingefrorenen_optima():
    def arten(block):
        out = {}
        for zeilen in D.load()[block].values():
            for r in zeilen:
                out[r["zweit"]["art"]] = out.get(r["zweit"]["art"], 0) + 1
        return out

    assert arten("katalog") == {"dp": 120}
    assert arten("stoerung") == {"dreiecke": 2400}
    assert arten("gepflanzt") == {"dreiecke": 409, "packung": 11}
    gross = [r["zweit"]["art"] for r in D.load()["gross"]["planted"]]
    assert gross.count("dreiecke") == 30


# --- Experiment 3: Störung ----------------------------------------------------------------------------------------------------------------

STOERUNG = {   # (Art, Rate): (E, SE, bester von 100, SE, Glückspivot, unverändert)
    ("alle", 0.005): (2.655, 0.003, 2.392, 0.027, 10, 79),
    ("alle", 0.02): (2.537, 0.006, 1.924, 0.031, 29, 5),
    ("alle", 0.05): (2.345, 0.007, 1.545, 0.023, 44, 0),
    ("alle", 0.10): (2.086, 0.008, 1.327, 0.014, 42, 0),
    ("zu_minus", 0.005): (2.646, 0.004, 2.426, 0.016, 0, 69),
    ("zu_minus", 0.02): (2.524, 0.006, 2.049, 0.016, 0, 7),
    ("zu_minus", 0.05): (2.326, 0.008, 1.665, 0.013, 0, 1),
    ("zu_minus", 0.10): (2.069, 0.008, 1.437, 0.008, 0, 0),
    ("zu_plus", 0.005): (2.700, 0.000, 2.624, 0.025, 9, 191),
    ("zu_plus", 0.02): (2.700, 0.000, 2.326, 0.050, 44, 156),
    ("zu_plus", 0.05): (2.700, 0.000, 1.935, 0.060, 90, 110),
    ("zu_plus", 0.10): (2.700, 0.000, 1.587, 0.057, 131, 69),
}


@pytest.mark.parametrize("zelle", list(STOERUNG))
def test_stoerungszellen(zelle):
    e, e_se, b, b_se, glueck, gleich = STOERUNG[zelle]
    s = E.cloud_summary(*zelle)
    assert s["n"] == 200 and s["proven"] == 200 and s["one_optimal"] == 200
    assert s["mean"] == auf(e, 3) and s["mean_se"] == auf(e_se, 3) and s["b100"] == auf(b, 3) and s["b100_se"] == auf(b_se, 3)
    assert s["lucky"] == glueck == s["free"] and s["unchanged"] == gleich


def test_glueckspivot_bringt_den_besten_von_100_nahe_ans_optimum():
    werte = []
    for zeilen in D.load()["stoerung"].values():
        werte += [r["b100"] / r["opt"] for r in zeilen if E.is_lucky(r["frei"], r["one"], r["opt"])]
    assert max(werte) < 1.009 + 1e-3 and max(werte) == auf(1.009, 3)
    ohne = {eps: E.cloud_summary("alle", eps)["b100_other"] for eps in C.EPS_OPTIONS}
    assert [round(ohne[e], 2) for e in C.EPS_OPTIONS] == [2.47, 2.08, 1.70, 1.41]


def test_nur_passt_nicht_wird_passt_laesst_das_verhaeltnis_bei_2_7():
    for eps in C.EPS_OPTIONS:
        zeilen = D.load()["stoerung"][D.cell_key("zu_plus", eps)]
        assert all(r["mean"] / r["opt"] == pytest.approx(2.7) for r in zeilen)
        for r in zeilen:                                  # genau die geänderten Instanzen haben einen Glückspivot
            assert (r["umgedreht"] > 0) == E.is_lucky(r["frei"], r["one"], r["opt"])


def test_neue_passt_nicht_senken_das_vielfache_und_heben_die_widersprueche():
    """Basis: Erwartungswert 27 bei Optimum 10."""
    soll = {"alle": (54.8, 26.4), "zu_minus": (57.0, 27.7)}
    for art, (erwartet, optimum) in soll.items():
        zellen = [D.load()["stoerung"][D.cell_key(art, eps)] for eps in C.EPS_OPTIONS]
        assert all(r["mean"] / r["opt"] <= 2.7 + 1e-9 for z in zellen for r in z)
        vielfache = [2.7] + [mean(r["mean"] / r["opt"] for r in z) for z in zellen]
        widersprueche = [27.0] + [mean(r["mean"] for r in z) for z in zellen]
        assert vielfache == sorted(vielfache, reverse=True) and widersprueche == sorted(widersprueche)
        assert widersprueche[-1] == auf(erwartet, 1) and mean(r["opt"] for r in zellen[-1]) == auf(optimum, 1)


def test_verschwundenes_passt_nicht_gibt_nicht_immer_einen_glueckspivot():
    """In den gemessenen Instanzen: Person ohne „passt nicht“ vorhanden genau dann, wenn Glückspivot (399-mal); bei „jedes Paar
    kann kippen“ verschwindet oft ein „passt nicht“, ohne dass eine Person frei wird."""
    alle_zeilen = [r for z in D.load()["stoerung"].values() for r in z]
    assert all((r["frei"] > 0) == E.is_lucky(r["frei"], r["one"], r["opt"]) for r in alle_zeilen)
    assert sum(r["frei"] > 0 for r in alle_zeilen) == 399
    basis = {(2 * i, 2 * i + 1) for i in range(10)}
    zaehlung = []
    for eps in C.EPS_OPTIONS:
        ohne = gesamt = 0
        for seed, r in enumerate(D.load()["stoerung"][D.cell_key("alle", eps)]):
            inst = disturbed(20, 10, "alle", eps, seed)[0]
            if basis - set(inst.minus_pairs()):                 # mindestens ein „passt nicht“ ist verschwunden
                gesamt += 1
                ohne += not E.is_lucky(r["frei"], r["one"], r["opt"])
        zaehlung.append((ohne, gesamt))
    assert zaehlung == [(0, 10), (10, 39), (26, 70), (86, 128)]


def test_neue_passt_nicht_geben_verschiedene_kosten_und_der_beste_faellt():
    basis = {(2 * i, 2 * i + 1) for i in range(10)}
    gekippt = []
    for eps in C.EPS_OPTIONS:
        werte = []
        for art in C.KINDS:
            for seed, r in enumerate(D.load()["stoerung"][D.cell_key(art, eps)]):
                inst, umgedreht = disturbed(20, 10, art, eps, seed)
                if set(inst.minus_pairs()) - basis:
                    assert len(P.distribution(inst)[0]) >= 2, (art, eps, seed)
                if art == "alle":
                    if not umgedreht:
                        assert r["b100"] / r["opt"] == pytest.approx(2.7)
                    elif not E.is_lucky(r["frei"], r["one"], r["opt"]):
                        werte.append(r["b100"] / r["opt"])
        gekippt.append(round(mean(werte), 2))
    assert gekippt == [2.30, 2.06, 1.70, 1.41]


def test_zweige_ueber_alle_2400_instanzen():
    zahl = {}
    for zeilen in D.load()["stoerung"].values():
        for r in zeilen:
            text = E.verdict_disturbed(r["umgedreht"], r["opt"], r["mean"], r["b100"], r["popt"], r["frei"], r["one"])[1]
            marke = next(m for m in ("Unverändert", "Glückspivot:", "Auch ohne Glückspivot", "Wiederholen gewinnt", "weniger als 0,05")
                         if m in text)
            zahl[marke] = zahl.get(marke, 0) + 1
    assert zahl == {"Wiederholen gewinnt": 1314, "Unverändert": 687, "Glückspivot:": 399}


def test_standardeinstellung_der_stoerung():
    assert E.default_disturbed_seed() == 1
    a = E.analyse_disturbed("alle", 0.02, 1)
    assert (a.flips, a.opt, a.free) == (8, 18, 0)
    assert a.mean / a.opt == auf(2.37, 2) and a.best100 / a.opt == auf(1.61, 2)


# --- Experiment 4: gepflanzte Gruppen ------------------------------------------------------------------------------------------------------

def test_standardfehler_der_gepflanzten_erwartungswerte_hoechstens_0_025():
    groesster = 0
    for zeilen in D.load()["gepflanzt"].values():
        werte = [r["random"]["mean"] / r["opt"] for r in zeilen]
        groesster = max(groesster, stdev(werte) / len(werte) ** 0.5)
    assert groesster <= 0.0255 and groesster == auf(0.025, 3)


def test_nachbessern_trifft_in_allen_8400_starts_das_optimum():
    for feld in ("ls", "ls_zufall"):                # beide Gleichstandsregeln der Lokalsuche
        treffer = sum(c == r["opt"] for z in D.load()["gepflanzt"].values() for r in z for c in r[feld])
        assert treffer == 420 * 20
    # Gegenprobe, dass die Lokalsuche auch scheitern kann: auf den Zufallsurteilen mit n = 16 trifft nur ein Teil der Starts
    anteile = {f: sum(c == r["opt"] for r in katalog(f) for c in r["ls"]) / 600 for f in FAMILIEN}
    assert [round(100 * anteile[f]) for f in FAMILIEN] == [47, 34, 90, 96]
    anders = {f: sum(c == r["opt"] for r in katalog(f) for c in r["ls_zufall"]) / 600 for f in FAMILIEN}
    assert all(abs(anders[f] - anteile[f]) <= 0.011 for f in FAMILIEN)


@pytest.mark.parametrize("ausgang", ["einzeln", "eine", "acht"])
def test_nachbessern_ohne_pivot_start_trifft_ebenfalls(ausgang):
    """Kontrolle zum Nachbessern: dieselbe Lokalsuche ohne Pivot-Lauf davor, je Instanz 20 Starts, beide Gleichstandsregeln."""
    nummer = ("einzeln", "eine", "acht").index(ausgang)
    for regel in Q.TIE_RULES:
        treffer = starts = 0
        for schluessel, zeilen in D.load()["gepflanzt"].items():
            gruppen, f = map(int, schluessel.split("|"))
            for seed, r in enumerate(zeilen):
                inst = D.planted_instance(gruppen, f, seed)
                for i in range(C.LS_STARTS):
                    rng = SplitMix64(derive_seed(94, nummer, gruppen, f, seed, i))
                    if ausgang == "einzeln":
                        anfang = [1 << v for v in range(inst.n)]
                    elif ausgang == "eine":
                        anfang = [(1 << inst.n) - 1]
                    else:
                        anfang = [0] * 8
                        for v in range(inst.n):
                            anfang[rng.below(8)] |= 1 << v
                    ende, _ = Q.descend(inst, anfang, rng, regel)
                    treffer += Q.groups_cost(inst, ende) == r["opt"]
                    starts += 1
        assert treffer == starts == 8400, (ausgang, regel)


def test_readme_nennt_nur_vorhandene_tests():
    """Jeder in der README genannte Test steht in der genannten Datei (ohne Angabe: in tests/)."""
    readme = README.read_text(encoding="utf-8")
    ordner = Path(__file__).resolve().parent
    quellen = {p.name: p.read_text(encoding="utf-8") for p in ordner.glob("test_*.py")}
    genannt = re.findall(r"`(?:tests/(test_\w+\.py)::)?(test_\w+)`", readme)
    assert len(genannt) > 20
    for datei, name in genannt:
        suchen = [quellen[datei]] if datei else list(quellen.values())
        assert any(f"def {name}(" in text for text in suchen), (datei, name)


def test_zweige_ueber_alle_420_gepflanzten_instanzen():
    zahl = {}
    for zeilen in D.load()["gepflanzt"].values():
        for r in zeilen:
            text = E.verdict_planted(r["opt"], True, r["random"]["mean"], r["random"]["median"], r["popt"], r["random"]["b100"])[1]
            marke = next(m for m in ("Auch der beste", "der Mittelwert liegt beim", "Der typische Lauf ist optimal;",
                                     "höchstens 0,1 · OPT", "typischer Lauf") if m in text)
            zahl[marke] = zahl.get(marke, 0) + 1
    assert zahl == {"Auch der beste": 86, "der Mittelwert liegt beim": 201, "typischer Lauf": 100, "höchstens 0,1 · OPT": 33}


def test_triviale_loesungen_sind_gepflanzt_immer_teurer_als_der_mittlere_lauf():
    for zeilen in D.load()["gepflanzt"].values():
        assert all(min(r["one"], r["singles"]) > r["random"]["mean"] for r in zeilen)


def test_das_optimum_gepflanzter_instanzen_ist_in_den_420_faellen_gleich_f():
    """Beobachtung aus den Daten (keine Zusage): in jeder der 420 Instanzen kostet die gepflanzte Einteilung das Optimum."""
    for schluessel, zeilen in D.load()["gepflanzt"].items():
        gruppen, f = map(int, schluessel.split("|"))
        for seed, r in enumerate(zeilen):
            inst = D.planted_instance(gruppen, f, seed)
            assert P.cost(inst, [v % gruppen for v in range(40)]) == f == r["opt"], (schluessel, seed)


# --- Aufwand: Lokalsuche gegen besten von 100 --------------------------------------------------------------------------------------------

def test_lokalsuche_bei_gleicher_gelesener_arbeit():
    s = E.effort_summary()
    assert s["instanzen"] == 90 and s["besser_gezogen"] == 90 == s["besser_mittel"]
    assert s["gleich_gezogen"] == 0 == s["schlechter_gezogen"]
    assert (s["neustarts_min"], s["neustarts_max"]) == (5, 11)
    assert round(s["budget_mittel"], -2) == 85600
    verhaeltnis = {f: mean(r["ls"] / r["best100_mittel"] for r in D.load()["aufwand"] if r["family"] == f) for f in ("p30", "p50", "p70")}
    assert [round(verhaeltnis[f], 2) for f in ("p30", "p50", "p70")] == [0.82, 0.87, 0.79]
    assert s["eine_gruppe_billiger"] == 0


# --- fehlende Urteile ------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("s, verletzt", [(3, 6), (5, 20), (10, 90)])
def test_fehlende_urteile_kein_faktor(s, verletzt):
    """„Passt“ nur zwischen zwei Seiten, innerhalb kein Urteil; Pivot behandelt kein Urteil wie nicht zusammen."""
    ergebnisse = set()
    for u in range(2 * s):
        seite = u < s
        gruppe = {u} | {v for v in range(2 * s) if (v < s) != seite}
        rest = set(range(2 * s)) - gruppe
        zerschnitten = sum(1 for a in gruppe for b in rest if (a < s) != (b < s))
        # der Rest liegt ganz auf einer Seite: untereinander kein Urteil, keine weiteren Verletzungen
        assert len({v < s for v in rest}) <= 1
        ergebnisse.add(zerschnitten)
    assert ergebnisse == {s * (s - 1)} == {verletzt}


def test_paket_der_readme_nennt_den_stand():
    assert D.load()["stand"] == "2026-11-30" and D.load()["quelle"] == "tools/zpv_make_data.py"
