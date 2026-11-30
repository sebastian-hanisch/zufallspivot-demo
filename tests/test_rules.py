"""Reihenfolgeregeln an Mini-Instanzen: Handwerte für Gier und LP-Ladung, Gradfamilien, Zweig-Test (jede Regel weicht irgendwo ab)."""

from fractions import Fraction as F
from itertools import combinations

import pytest

import zpv_data as D
import zpv_pivot as P
import zpv_rules as R
from zpv_scenario import from_minus, pair_family

ALLE6 = (1 << 6) - 1


def test_schlechte_dreiecke_der_sechs_personen(sechs_eins, sechs_drei):
    assert len(R.bad_triples(sechs_eins)) == 4          # das Paar (0, 1) mit je einer der vier anderen
    assert len(R.bad_triples(sechs_drei)) == 12


def gier_quotient(inst, u):
    gruppe, fehler = P.step(inst, ALLE6, u)
    zerstoert = sum(1 for a, b, c in R.bad_triples(inst) if gruppe & ((1 << a) | (1 << b) | (1 << c)))
    return F(fehler, zerstoert), fehler, zerstoert


def test_gier_quotient_von_hand(sechs_eins, sechs_drei):
    assert gier_quotient(sechs_eins, 2) == (F(1, 4), 1, 4)      # unbeteiligt: 1 Widerspruch, 4 Dreiecke
    assert gier_quotient(sechs_eins, 0) == (F(1), 4, 4)         # im Streitpaar: 4 Widersprüche, 4 Dreiecke
    assert R.greedy_rule(sechs_eins)(ALLE6) == [2, 3, 4, 5]
    assert all(gier_quotient(sechs_drei, u) == (F(1, 2), 6, 12) for u in range(6))
    assert R.greedy_rule(sechs_drei)(ALLE6) == list(range(6))


def test_ladung_der_paarfamilie_und_quotient_drei(sechs_drei):
    """Ladung 1 auf jedem störenden Paar; bei m' = n/2 hat der erste Schritt für jeden Pivot den Quotienten 6 / 2 = 3."""
    x = D.pair_cover(3)
    assert R.check_cover(sechs_drei, x) and sum(x.values()) == 3
    for u in range(6):
        paare = R.opposite_pairs(sechs_drei, ALLE6, u)
        assert len(paare) == 6 and sum(x.get(p, 0) for p in paare) == 2


@pytest.mark.parametrize("n", [6, 8, 10, 20])
def test_packung_beweist_dass_die_ladung_optimal_ist(n):
    """Je 1/(n−2) auf die m'(n−2) Dreiecke an den störenden Paaren: Wert m' = Wert der Ladung."""
    for m in sorted({1, 2, n // 2 - 1, n // 2}):
        inst = pair_family(n, m)
        x = D.pair_cover(m) if n == 20 else {(2 * i, 2 * i + 1): F(1) for i in range(m)}
        eigene = [t for t in R.bad_triples(inst) if any(p in x for p in combinations(t, 2))]
        y = {t: F(1, n - 2) for t in eigene}
        assert len(eigene) == m * (n - 2)
        assert R.check_packing(inst, y) and R.check_cover(inst, x)
        assert sum(y.values()) == m == sum(x.values())


def test_ladung_ist_bei_n_vier_nicht_eindeutig_und_ab_n_sechs_schlupfig():
    """Ab n > 4 ist die Packung auf jedem „+“-Paar echt unter 1: also ist x dort in jeder optimalen Lösung 0."""
    for n, strikt in ((4, False), (6, True)):
        m = 2
        last = {}
        inst = pair_family(n, m)
        x_orte = {(2 * i, 2 * i + 1) for i in range(m)}
        for t in R.bad_triples(inst):
            if any(p in x_orte for p in combinations(t, 2)):
                for p in combinations(t, 2):
                    last[p] = last.get(p, 0) + F(1, n - 2)
        assert all(v < 1 for p, v in last.items() if p not in x_orte) is strikt
    # bei n = 4, m' = 2 gibt es eine zweite Ladung mit demselben Wert 2: je 1/2 auf den vier „+“-Paaren
    inst = pair_family(4, 2)
    andere = {p: F(1, 2) for p in combinations(range(4), 2) if inst.is_plus(*p)}
    assert R.check_cover(inst, andere) and sum(andere.values()) == 2


def test_pruefer_der_ladung_und_der_packung_lehnen_fehler_ab(sechs_eins):
    assert not R.check_cover(sechs_eins, {})
    assert not R.check_cover(sechs_eins, {(0, 1): F(1, 2)})
    assert not R.check_cover(sechs_eins, {(0, 1): F(1), (0, 2): F(-1, 5)})
    assert R.check_packing(sechs_eins, {(0, 1, 2): F(1)})
    assert not R.check_packing(sechs_eins, {(0, 1, 2): F(1), (0, 1, 3): F(1, 4)})   # Paar (0, 1) überladen
    assert not R.check_packing(sechs_eins, {(1, 2, 3): F(1, 4)})                    # kein schlechtes Dreieck


def regeln(inst, x):
    return {"asc": R.degree_rule(inst, True), "desc": R.degree_rule(inst, False), "gier": R.greedy_rule(inst),
            "lp": R.lp_rule(inst, x), "bedingt": R.condexp_rule(inst)}


@pytest.mark.parametrize("n", [6, 8, 10, 20])
def test_regeln_auf_der_paarfamilie(n):
    """m' < n/2: vier Regeln treffen das Optimum, „Grad aufsteigend“ nie; m' = n/2: alle zahlen 3n/2 − 3."""
    for m in sorted({1, 2, n // 2 - 1, n // 2}):
        inst = pair_family(n, m)
        x = {(2 * i, 2 * i + 1): F(1) for i in range(m)}
        for name, regel in regeln(inst, x).items():
            dist = P.distribution(inst, regel)[0]
            if m < n // 2:
                erwartet = n + m - 3 if name == "asc" else m
            else:
                erwartet = 3 * n // 2 - 3
            assert list(dist) == [erwartet], (name, n, m, dist)


@pytest.mark.parametrize("n", [7, 8, 9, 20])
def test_gradregeln_haben_keine_konstante(n):
    ein_paar = pair_family(n, 1)
    assert P.distribution(ein_paar, R.degree_rule(ein_paar, True))[0] == {n - 2: pytest.approx(1.0)}      # Optimum 1
    stern = from_minus(n, list(combinations(range(1, n), 2)))   # 0 passt zu allen, die anderen paarweise nicht
    dist = P.distribution(stern, R.degree_rule(stern, False))[0]
    assert list(dist) == [(n - 1) * (n - 2) // 2]
    assert R.degree_rule(stern, False)((1 << n) - 1) == [0]


def test_regel_waehlt_alle_gleich_guten_und_toleriert_rundung():
    waehle = R.rule_by_key(lambda rest, u: {0: 1.0, 1: 1.0 + 1e-13, 2: 1.1}[u])
    assert waehle(0b111) == [0, 1]


def test_zweig_test_die_regeln_unterscheiden_sich_im_katalog():
    """Jede Regel weicht auf mindestens einer Katalog-Instanz von jeder anderen ab (sonst liefe eine Variante nie)."""
    katalog = D.load()["katalog"]
    zeilen = [row for familie in katalog.values() for row in familie]
    namen = ("asc", "desc", "greedy", "lp", "cond")
    for a, b in combinations(namen, 2):
        assert any(abs(row[a][0] - row[b][0]) > 1e-9 for row in zeilen), (a, b)
    # Gleichstände: bei mindestens einer Instanz kostet der teuerste Weg einer Regel mehr als der billigste
    for name in namen:
        assert any(row[name][2] > row[name][1] for row in zeilen), name


def test_bedingte_erwartung_rekursion_an_der_kleinen_instanz(sechs_eins):
    erwartung, merk = R.expected_cost_table(sechs_eins)
    assert erwartung(ALLE6) == pytest.approx(2.0)                           # (4·1 + 2·4)/6
    assert erwartung(0b000011) == pytest.approx(0.0)                        # nur das Streitpaar: jeder allein, kein Widerspruch
    assert merk[0] == 0.0
