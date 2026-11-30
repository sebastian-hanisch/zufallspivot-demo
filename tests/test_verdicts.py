"""Verdikte: jede Aussage passt in jeder Reglerstellung zu den Größen, Fälle überschneiden sich nicht und keiner fehlt.

Die Bedingungen werden hier aus den Zahlen neu gebildet (bei der Hauptansicht aus den Formeln in Brüchen), nicht aus den
Verdikt-Funktionen übernommen. Zweige, die in keiner Reglerstellung vorkommen, werden mit handgesetzten Werten geprüft."""

from fractions import Fraction as F

import pytest

import zpv_constants as C
import zpv_data as D
import zpv_evaluation as E
import zpv_search as Q
from zpv_format import num, share_text

MARKEN_HAUPT = ("Wiederholen bringt nichts", "ist Ihr Lauf optimal", "Wiederholen reicht", "Wiederholen hilft teilweise",
                "die Trefferchance schon")


def genau_eine(text, marken):
    treffer = [m for m in marken if m in text]
    assert len(treffer) == 1, (treffer, text)
    return treffer[0]


# --- Hauptansicht: 70 Stellungen von m' und k ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("m", range(C.M_MIN, C.M_MAX + 1))
def test_hauptverdikt_ueber_alle_k(m):
    n = C.N_PAIR
    schlecht = F(2 * m, n)
    teuer = F(n + m - 3, m)
    for k in C.K_OPTIONS:
        a = E.analyse_main(m, k, 1)
        art, text = E.verdict_main(a.m, a.k, a.opt, a.dist, a.share_opt, a.best_k, a.runs_needed)
        marke = genau_eine(text, MARKEN_HAUPT)
        bester = 1 + schlecht ** k * F(n - 3, m)
        noetig = next((j for j in range(1, 500) if schlecht ** j <= F(1, 20)), None)
        assert a.runs_needed == noetig
        if m == n // 2:
            assert marke == "Wiederholen bringt nichts" and art == "warning" and "2,7-mal" in text
        elif k == 1:
            assert marke == "ist Ihr Lauf optimal"
            assert share_text(float(1 - schlecht)) in text and f"das {num(float(teuer), 2, True)}-Fache" in text
            assert ("keine Grenze je Lauf" in text) == (teuer > 3) and art == ("warning" if teuer > 3 else "info")
            assert float(teuer) != pytest.approx(2.7)                        # „der Mittelwert kommt als Laufkosten nicht vor“
        elif bester <= F(105, 100):
            assert marke == "Wiederholen reicht" and art == "success"
        elif k < noetig:
            assert marke == "Wiederholen hilft teilweise" and f"braucht es {noetig} Läufe" in text
            assert f"{num(float(bester), 2)}-Fachen" in text
        else:
            assert marke == "die Trefferchance schon" and 1 - schlecht ** k >= F(95, 100)
            assert f"{num(float(bester), 2)}-Fache" in text


def test_jeder_hauptzweig_kommt_vor():
    gesehen = set()
    for m in range(1, 11):
        for k in C.K_OPTIONS:
            a = E.analyse_main(m, k, 1)
            gesehen.add(genau_eine(E.verdict_main(m, k, a.opt, a.dist, a.share_opt, a.best_k, a.runs_needed)[1], MARKEN_HAUPT))
    assert gesehen == set(MARKEN_HAUPT)


@pytest.mark.parametrize("m", range(1, 11))
def test_zusatz_zum_gezogenen_lauf(m):
    """200 Zufalls-Seeds: der Lauf kostet m' oder n + m' − 3, ein Verschmelzen und das Nachbessern liefern immer m'."""
    gesehen = set()
    for seed in range(200):
        a = E.analyse_main(m, 1, seed)
        assert a.run.cost in (m, 17 + m)
        assert a.run.merged_cost == m == a.run.improved_cost
        art, text = E.verdict_run(seed, a.run.cost, a.opt, a.run.merged_cost, len(a.dist) == 1)
        if a.run.cost == m:
            assert art == "success" and "war optimal" in text
        elif m == 10:
            assert "kostet wie jeder andere 27" in text and "macht ihn optimal" in text
        else:
            assert "war der teure" in text and f"{17 + m} Widersprüche" in text and "macht ihn optimal (" in text
        gesehen.add(a.run.cost)
    assert gesehen == ({27} if m == 10 else {m, 17 + m})


def test_zusatz_wenn_verschmelzen_nicht_reicht():
    art, text = E.verdict_run(3, 20, 10, 15, False)
    assert "senkt ihn (15)" in text and "optimal (" not in text


# --- Experiment 2: 10 Paarfamilien und 120 Katalog-Instanzen ----------------------------------------------------------------------------

MARKEN_ORDNUNG = ("Keine Reihenfolge hilft", "Alle gezeigten Pivot-Regeln kosten hier gleich viel", "den Zufall, und",
                  "Beide Gradregeln liegen hier unter", "Beide Gradregeln verlieren", "ändern hier gegenüber", "ändert hier gegenüber")


def alle_ordnungs_stellungen():
    for m in range(1, 11):
        yield "pair", 0, m
    for familie in ("p30", "p50", "p70", "planted"):
        for seed in range(C.CATALOG_SIZE):
            yield familie, seed, 1


def seite(a, b):
    return -1 if a < b - 1e-9 else 1 if a > b + 1e-9 else 0


def test_experiment_zwei_ueber_alle_stellungen():
    zaehlung = {}
    stufen = {1: 0, 2: 0, 3: 0, 4: 0}
    for familie, seed, m in alle_ordnungs_stellungen():
        o = E.analyse_order(familie, seed, m)
        zeilen = {k: v[0] for k, v in o.rows.items()}
        art, text = E.verdict_order(o.rows, o.random_range, familie)
        marke = genau_eine(text, MARKEN_ORDNUNG)
        zaehlung[marke] = zaehlung.get(marke, 0) + 1
        pivot = [zeilen[k] for k in C.PIVOT_ROWS]
        alle_gleich = max(pivot) - min(pivot) <= 1e-9
        zufall = zeilen["random"]
        auf, ab = seite(zeilen["asc"], zufall), seite(zeilen["desc"], zufall)
        if alle_gleich:
            assert marke == ("Keine Reihenfolge hilft" if o.random_range[0] == o.random_range[1]
                             else "Alle gezeigten Pivot-Regeln kosten hier gleich viel")
        elif {auf, ab} == {-1, 1}:
            sieger = "Grad aufsteigend" if auf == -1 else "Grad absteigend"
            assert marke == "den Zufall, und" and f"Hier schlägt „{sieger}“" in text
            assert ("Bei anderer Dichte kann es umgekehrt sein" in text) == (familie in C.PLUS_PERCENT)
        elif auf == ab == -1:
            assert marke == "Beide Gradregeln liegen hier unter"
        elif auf == ab == 1:
            assert marke == "Beide Gradregeln verlieren"
        elif auf == ab == 0:
            assert marke == "ändern hier gegenüber"
        else:
            assert marke == "ändert hier gegenüber"
        # Abhängigkeit von der Gleichstandsregel: genau dann genannt, wenn billigster und teuerster Weg verschiedene Seiten haben
        abhaengig = any(len({seite(o.rows[k][i], zufall) for i in (0, 1, 2)}) > 1 for k in ("asc", "desc"))
        if not alle_gleich:
            assert ("hängt die Seite an der Wahl" in text) == abhaengig

        for verdikt, gegner in ((E.verdict_lp_greedy, "greedy"), (E.verdict_lp_repeat, "best100")):
            _, zeile = verdikt(o.rows, o.lp_range)
            wort = {-1: "**vor**", 0: "**gleichauf mit**", 1: "**hinter**"}[seite(zeilen["lp"], zeilen[gegner])]
            assert wort in zeile
            lp, g = o.rows["lp"], o.rows[gegner]
            stellen = {seite(a, b) for a in lp[1:] for b in g[1:]} | {seite(lp[0], g[0])}
            assert ("Je nach Wahl unter gleich guten Pivots" in zeile) == (len(stellen) > 1)
            andere = False
            if o.lp_range is not None:
                andere = seite(o.lp_range[0], g[0]) != seite(o.lp_range[1], g[0])
            assert ("Mit einer anderen LP-Lösung" in zeile) == andere

        _, nach = E.verdict_repair(o.rows, o.ls, familie)
        lage = seite(zeilen["ls"], min(pivot))
        assert {-1: "unter allen", 0: "gleichauf mit der besten", 1: "Mindestens eine Pivot-Zeile ist billiger"}[lage] in nach
        if familie == "pair":
            assert set(o.ls) == {o.opt} and "nach jedem Pivot-Lauf das Optimum" in nach and "Starts" not in nach
        else:
            assert nach.startswith("In diesen 20 Starts")
            mittel = sum(o.ls) / 20
            fehler = (sum((c - mittel) ** 2 for c in o.ls) / 19 / 20) ** 0.5
            assert ("entscheiden 20 Starts nicht" in nach) == (abs(mittel - min(pivot)) <= 2 * fehler + 1e-9), (familie, seed)

        trivial = E.verdict_trivial(o.rows, o.opt)
        billig = min(zeilen["one"], zeilen["singles"])
        if abs(billig - o.opt) <= 1e-9:
            assert trivial and "erreicht hier das Optimum" in trivial[1]
            assert ("billiger als jede gezeigte Pivot-Zeile" in trivial[1]) == (billig < min(pivot) - 1e-9)
            stufen[1] += 1
        elif billig < min(pivot) - 1e-9:
            assert "ist hier billiger als jede gezeigte Pivot-Zeile." in trivial[1]
            stufen[2] += 1
        elif billig < zufall - 1e-9:
            assert "ist hier billiger als der mittlere Pivot-Lauf" in trivial[1]
            stufen[3] += 1
        else:
            assert trivial is None
            stufen[4] += 1
        # der feste Einleitungssatz: beide Regeln mit Zusage halten das Dreifache auf jedem Weg
        assert o.rows["lp"][2] <= 3 * o.opt + 1e-9 and o.rows["cond"][2] <= 3 * o.opt + 1e-9
    assert zaehlung["Keine Reihenfolge hilft"] >= 1 and zaehlung["den Zufall, und"] >= 1
    assert all(v > 0 for v in stufen.values()), stufen


def zeilen_mit(**werte):
    """Handgesetzte Zeilen: jede Zeile (Mittel, billigster, teuerster Weg)."""
    basis = {k: 20.0 for k in C.TABLE_ROWS}
    basis.update(werte)
    return {k: v if isinstance(v, tuple) else (v, v, v) for k, v in basis.items()}


def test_alle_gleich_aber_mehrwertig():
    art, text = E.verdict_order(zeilen_mit(), (10, 30), "pair")
    assert art == "info" and "Alle gezeigten Pivot-Regeln kosten hier gleich viel" in text and "Keine Reihenfolge" not in text
    art, text = E.verdict_order(zeilen_mit(), (20, 20), "pair")
    assert art == "warning" and "Keine Reihenfolge hilft" in text


@pytest.mark.parametrize("auf, ab, erwartet", [
    (19.0, 21.0, "Hier schlägt „Grad aufsteigend“"), (21.0, 19.0, "Hier schlägt „Grad absteigend“"),
    (19.0, 19.0, "Beide Gradregeln liegen hier unter"), (21.0, 21.0, "Beide Gradregeln verlieren"),
    (20.0, 20.0, "Beide Gradregeln ändern hier"), (20.0, 19.0, "„Grad aufsteigend“ ändert hier gegenüber dem Zufallsmittel nichts;** „Grad absteigend“ liegt unter"),
    (21.0, 20.0, "„Grad absteigend“ ändert hier gegenüber dem Zufallsmittel nichts;** „Grad aufsteigend“ liegt über"),
])
def test_hauptzeile_von_hand(auf, ab, erwartet):
    zeilen = zeilen_mit(asc=auf, desc=ab, greedy=15.0)     # greedy weicht ab, damit nicht alle gleich sind
    assert erwartet in E.verdict_order(zeilen, (10, 30), "pair")[1]


def test_schwelle_der_gleichheit():
    knapp = zeilen_mit(lp=20.0 + 5e-10, greedy=20.0)
    assert "**gleichauf mit**" in E.verdict_lp_greedy(knapp, None)[1]
    drueber = zeilen_mit(lp=20.0 + 5e-9, greedy=20.0)
    assert "**hinter**" in E.verdict_lp_greedy(drueber, None)[1]
    assert "**vor**" in E.verdict_lp_greedy(zeilen_mit(lp=19.0, greedy=20.0), None)[1]


def test_hinweise_auf_gleichstand_und_andere_lp_loesung_von_hand():
    zeilen = zeilen_mit(lp=(19.0, 18.0, 22.0), greedy=(20.0, 20.0, 20.0))
    text = E.verdict_lp_greedy(zeilen, (19.0, 19.0))[1]
    assert "Je nach Wahl unter gleich guten Pivots" in text and "andere LP-Lösung" not in text and "anderen LP-Lösung" not in text
    zeilen = zeilen_mit(lp=19.0, greedy=20.0)
    assert "Mit einer anderen LP-Lösung" in E.verdict_lp_greedy(zeilen, (19.0, 21.0))[1]
    assert "Mit einer anderen LP-Lösung" not in E.verdict_lp_greedy(zeilen, (18.0, 19.5))[1]


def test_alle_vier_stufen_der_trivialzeile():
    basis = {k: 30.0 for k in C.PIVOT_ROWS}
    stufe1 = E.verdict_trivial(zeilen_mit(**basis, one=10.0, singles=90.0), 10)
    assert "„Alle in eine Gruppe“ erreicht hier das Optimum und ist billiger als jede gezeigte Pivot-Zeile" in stufe1[1]
    gleich = E.verdict_trivial(zeilen_mit(**{**basis, "greedy": 10.0}, one=90.0, singles=10.0), 10)
    assert "„Alle einzeln“ erreicht hier das Optimum." in gleich[1] and "billiger als jede" not in gleich[1]
    assert "billiger als jede gezeigte Pivot-Zeile" in E.verdict_trivial(zeilen_mit(**basis, one=29.0, singles=90.0), 10)[1]
    stufe3 = E.verdict_trivial(zeilen_mit(**{**basis, "greedy": 20.0}, one=25.0, singles=90.0), 10)
    assert stufe3[0] == "info" and "billiger als der mittlere Pivot-Lauf" in stufe3[1]
    assert E.verdict_trivial(zeilen_mit(**basis, one=31.0, singles=90.0), 10) is None


@pytest.mark.parametrize("ls, wort", [(9, "unter allen"), (10, "gleichauf mit der besten"), (11, "Mindestens eine Pivot-Zeile ist billiger")])
def test_nachbesser_zeile_von_hand(ls, wort):
    zeilen = zeilen_mit(**{k: 12.0 for k in C.PIVOT_ROWS if k != "greedy"}, greedy=10.0, ls=float(ls))
    assert wort in E.verdict_repair(zeilen, (ls,) * 20, "p30")[1]


def test_nachbesser_verdikt_sagt_wenn_20_starts_nicht_entscheiden():
    """Die Pivot-Zeilen sind exakt, das Nachbessern ein Mittel aus Starts: bei knappem Abstand darf das Verdikt nichts entscheiden."""
    zeilen = zeilen_mit(**{k: 18.0 for k in C.PIVOT_ROWS}, ls=17.95)
    knapp = E.verdict_repair(zeilen, (17,) + (18,) * 19, "p30")[1]
    assert "In diesen 20 Starts" in knapp and "unter allen" in knapp and "entscheiden 20 Starts nicht" in knapp
    klar = E.verdict_repair(zeilen_mit(**{k: 18.0 for k in C.PIVOT_ROWS}, ls=17.0), (17,) * 20, "p30")[1]
    assert "In diesen 20 Starts" in klar and "entscheiden" not in klar
    # Instanz aus der Aussagenprüfung (30 % „+“, Zufalls-Seed 15): im Mittel der 20 Starts vorn, im langen Lauf hinten
    o = E.analyse_order("p30", 15, 1)
    text = E.verdict_repair(o.rows, o.ls, "p30")[1]
    beste = min(o.rows[k][0] for k in C.PIVOT_ROWS)
    assert sum(o.ls) / 20 < beste and "entscheiden 20 Starts nicht" in text
    lang = Q.pivot_then_descend(o.inst, 2000, (77, 3, ord("3"), 15, 1))
    assert sum(lang) / len(lang) > beste
    # gleiche Werte in allen 20 Starts entscheiden den Gleichstand ebenfalls nicht (4 gepflanzte Gruppen, Zufalls-Seed 4)
    o = E.analyse_order("planted", 4, 1)
    text = E.verdict_repair(o.rows, o.ls, "planted")[1]
    assert len(set(o.ls)) == 1 and "gleichauf" in text and "entscheiden 20 Starts nicht" in text


def test_nachbesser_verdikt_auf_der_paarfamilie_ohne_stichproben_vorbehalt():
    for m in (1, 10):
        o = E.analyse_order("pair", 0, m)
        text = E.verdict_repair(o.rows, o.ls, "pair")[1]
        assert "nach jedem Pivot-Lauf das Optimum" in text and "entscheiden" not in text
        assert ("gleichauf mit der besten" if m == 1 else "unter allen") in text


# --- Experiment 3: alle 2 400 Stellungen ------------------------------------------------------------------------------------------------

MARKEN_STOERUNG = ("Unverändert", "Glückspivot:", "Auch ohne Glückspivot", "Wiederholen gewinnt", "weniger als 0,05 · OPT")


def zweig_stoerung(flips, opt, mean, b100, free, one):
    if flips == 0:
        return "Unverändert"
    if free > 0 and one == opt:
        return "Glückspivot:"
    if b100 <= 1.001 * opt:
        return "Auch ohne Glückspivot"
    if mean - b100 >= 0.05 * opt:
        return "Wiederholen gewinnt"
    return "weniger als 0,05 · OPT"


def test_experiment_drei_ueber_alle_stellungen():
    zaehlung = {}
    for schluessel, zeilen in D.load()["stoerung"].items():
        for r in zeilen:
            art, text = E.verdict_disturbed(r["umgedreht"], r["opt"], r["mean"], r["b100"], r["popt"], r["frei"], r["one"])
            assert r["opt"] > 0
            marke = genau_eine(text, MARKEN_STOERUNG)
            assert marke == zweig_stoerung(r["umgedreht"], r["opt"], r["mean"], r["b100"], r["frei"], r["one"]), (schluessel, r)
            zaehlung[marke] = zaehlung.get(marke, 0) + 1
            if marke != "Unverändert":
                assert ("ist hier optimal" in text) == (r["one"] == r["opt"])
                assert ("nicht optimal (" in text) == (r["one"] != r["opt"])
            if marke == "Unverändert":
                assert r["opt"] == 10 and r["mean"] == pytest.approx(27.0) and r["b100"] == pytest.approx(27.0)
            if marke == "Wiederholen gewinnt":
                assert r["b100"] > 1.001 * r["opt"]                    # „im Mittel erreicht er das Optimum nicht“
    assert sum(zaehlung.values()) == 2400
    assert {"Unverändert", "Glückspivot:", "Wiederholen gewinnt"} <= set(zaehlung)


def test_stoerungszweige_von_hand():
    """Die Zweige, die auf den 2 400 Instanzen nicht vorkommen müssen, an gesetzten Werten."""
    art, text = E.verdict_disturbed(3, 100, 120.0, 100.05, 0.4, 0, 100)
    assert art == "success" and "Auch ohne Glückspivot" in text and "Knoten ohne" not in text
    art, text = E.verdict_disturbed(3, 100, 104.0, 101.0, 0.0, 0, 103)
    assert art == "warning" and "weniger als 0,05 · OPT" in text and "nicht optimal (1,03-faches Optimum)" in text
    art, text = E.verdict_disturbed(3, 100, 200.0, 101.0, 0.0, 2, 103)
    assert "Wiederholen gewinnt" in text and "Ein Knoten ohne „−“ liefert" in text and "Glückspivot:**" not in text
    # Schwellen gelten einschließlich
    assert "Auch ohne" in E.verdict_disturbed(1, 1000, 2000.0, 1001.0, 0.1, 0, 1000)[1]
    assert "Wiederholen gewinnt" in E.verdict_disturbed(1, 100, 110.0, 105.0, 0.0, 0, 100)[1]
    assert "weniger als" in E.verdict_disturbed(1, 100, 109.9, 105.0, 0.0, 0, 100)[1]
    art, text = E.verdict_disturbed(4, 0, 3.0, 0.0, 0.5, 0, 0)
    assert "Optimum 0" in text and "Fach" not in text


# --- Experiment 4: alle 420 Stellungen ------------------------------------------------------------------------------------------------------

def zweig_gepflanzt(opt, mean, median, share, b100):
    if b100 > 1.01 * opt:
        return "a"
    if median == opt and mean >= 2 * opt:
        return "b"
    if median == opt:
        return "c"
    if abs(mean - median) <= 0.1 * opt:
        return "d"
    return "e"


def test_experiment_vier_ueber_alle_stellungen():
    zaehlung = {}
    for schluessel, zeilen in D.load()["gepflanzt"].items():
        for r in zeilen:
            proven = r["bewiesen_milp"] and r["zweit"]["art"] is not None
            assert proven                                   # in den 420 Instanzen kommt „nicht bewiesen“ nicht vor
            opt, mean, median, share, b100 = r["opt"], r["random"]["mean"], r["random"]["median"], r["popt"], r["random"]["b100"]
            art, text = E.verdict_planted(opt, proven, mean, median, share, b100)
            zweig = zweig_gepflanzt(opt, mean, median, share, b100)
            zaehlung[zweig] = zaehlung.get(zweig, 0) + 1
            if zweig == "a":
                assert "Auch der beste von 100 Läufen bleibt im Mittel" in text and num(100 * (b100 / opt - 1), 1) + " %" in text
            elif zweig == "b":
                assert "Der typische Lauf ist optimal, der Mittelwert liegt beim" in text
                assert ("aus wenigen teuren Läufen" in text) == (share >= 0.75)
                assert ("aus den teuren Läufen" in text) == (share < 0.75)
            elif zweig == "c":
                assert "Der typische Lauf ist optimal;** im Mittel" in text
            elif zweig == "d":
                assert "höchstens 0,1 · OPT auseinander" in text and median > opt
            else:
                assert "typischer Lauf" in text and "höchstens 1 % über dem Optimum" in text and median > opt
            art, zeile = E.verdict_planted_repair(opt, proven, tuple(r["ls"]))
            treffer = sum(c == opt for c in r["ls"])
            assert f"in {treffer} von 20 Starts" in zeile
    assert sum(zaehlung.values()) == 420
    assert {"a", "b"} <= set(zaehlung)


def test_gepflanzt_zweige_von_hand():
    assert "nicht bewiesen" in E.verdict_planted(10, False, 20.0, 10, 0.9, 10.0)[1]
    assert "Fach" not in E.verdict_planted(10, False, 20.0, 10, 0.9, 10.0)[1]
    assert "Auch der beste von 100" in E.verdict_planted(100, True, 200.0, 150, 0.0, 101.1)[1]
    assert "Auch der beste" not in E.verdict_planted(100, True, 200.0, 150, 0.0, 101.0)[1]       # genau 1 % zählt als nahe
    assert "wenigen teuren" in E.verdict_planted(10, True, 20.0, 10, 0.75, 10.0)[1]
    assert "aus den teuren" in E.verdict_planted(10, True, 20.0, 10, 0.74, 10.0)[1]
    assert "typische Lauf ist optimal;" in E.verdict_planted(10, True, 19.9, 10, 0.6, 10.0)[1]
    assert "höchstens 0,1 · OPT auseinander" in E.verdict_planted(100, True, 160.0, 150, 0.0, 100.5)[1]
    assert "Mittel 1,70-fach, typischer Lauf 1,50-fach" in E.verdict_planted(100, True, 170.0, 150, 0.0, 100.5)[1]
    assert "zwischen" not in E.verdict_planted_repair(10, False, (11, 12, 13))[1]
    assert "kleinste Kosten in 3 Starts 11, größte 13" in E.verdict_planted_repair(10, False, (11, 12, 13))[1]
    assert E.verdict_planted_repair(10, True, (10, 10))[0] == "success"
    assert E.verdict_planted_repair(10, True, (10, 11))[0] == "info"
