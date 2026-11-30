"""Kern-Einheiten an Mini-Instanzen, Handwerte von sechs Personen (DEMO-PLAYBOOK §1b)."""

import pytest

import zpv_pivot as P
from zpv_scenario import from_minus, pair_family


def test_ein_schritt_am_streitpaar_und_daneben(sechs_eins):
    alle = (1 << 6) - 1
    # Pivot 2 ist unbeteiligt: alle sechs in eine Gruppe, ein Widerspruch (das Paar 0-1 sitzt zusammen)
    assert P.step(sechs_eins, alle, 2) == (alle, 1)
    # Pivot 0: Gruppe ohne 1, zerschnitten sind die vier „+“-Paare von 1 zu den anderen
    assert P.step(sechs_eins, alle, 0) == (alle & ~(1 << 1), 4)


@pytest.mark.parametrize("m, erwartet", [(1, {1: 2 / 3, 4: 1 / 3}), (2, {2: 1 / 3, 5: 2 / 3}), (3, {6: 1.0})])
def test_handverteilung_der_sechs_personen(m, erwartet):
    dist, _ = P.distribution(pair_family(6, m))
    assert sorted(dist) == sorted(erwartet)
    for wert, p in erwartet.items():
        assert dist[wert] == pytest.approx(p)
    assert P.mean(dist) / m == pytest.approx(2.0)                      # 3 − 6/6
    assert P.expected_min(dist, 2) / m == pytest.approx(1 + (2 * m / 6) ** 2 * 3 / m)


def test_mittel_median_und_bester_von_k_an_einer_kleinen_verteilung():
    dist = {1: 0.5, 5: 0.5}
    assert P.mean(dist) == pytest.approx(3.0)
    assert P.median(dist) == 1                                         # kleinster Wert mit aufsummiert mindestens 1/2
    assert P.median({1: 0.49, 5: 0.51}) == 5
    assert P.expected_min(dist, 1) == pytest.approx(3.0)
    assert P.expected_min(dist, 2) == pytest.approx(0.75 * 1 + 0.25 * 5)
    assert P.prob_of(dist, 7) == 0.0


def test_bester_von_k_faellt_mit_k():
    dist = P.distribution(pair_family(20, 6))[0]
    werte = [P.expected_min(dist, k) for k in range(1, 60)]
    assert all(a >= b - 1e-12 for a, b in zip(werte, werte[1:]))
    assert werte[-1] >= min(dist) - 1e-12


def test_lauf_ueberspringt_vergebene_und_prueft_die_einteilung(sechs_eins):
    schritte = P.run_steps(sechs_eins, [0, 2, 1, 3, 4, 5])
    assert [u for u, _, _ in schritte] == [0, 1]                       # 2 ist schon vergeben
    gruppen = [g for _, g, _ in schritte]
    assert P.check_partition(sechs_eins, gruppen)
    assert sum(e for _, _, e in schritte) == P.cost(sechs_eins, P.labels_from_groups(6, gruppen)) == 4


def test_pruefer_der_einteilung_lehnt_fehler_ab(sechs_eins):
    assert P.check_partition(sechs_eins, [0b111111])
    assert not P.check_partition(sechs_eins, [0b111110])               # jemand fehlt
    assert not P.check_partition(sechs_eins, [0b111111, 0b000001])     # doppelt
    assert not P.check_partition(sechs_eins, [0b111111, 0])            # leere Gruppe


def test_kosten_von_hand(sechs_drei):
    assert P.one_group_cost(sechs_drei) == 3 == P.cost(sechs_drei, [0] * 6)
    assert P.singles_cost(sechs_drei) == 12 == P.cost(sechs_drei, list(range(6)))
    assert P.free_nodes(sechs_drei) == 0
    assert P.free_nodes(pair_family(6, 1)) == 4


def test_wahrscheinlichkeiten_summieren_zu_eins_und_kein_lauf_unter_dem_optimum():
    for m in range(1, 11):
        dist, zustaende = P.distribution(pair_family(20, m))
        assert sum(dist.values()) == pytest.approx(1.0)
        assert min(dist) >= m
        # volle Menge, leere Menge und je Person eines störenden Paars die Restmenge „nur ihr Partner“
        assert zustaende == 2 * m + 2


def test_zu_viele_restmengen_geben_eine_meldung_statt_einer_rechnung():
    alle_minus = from_minus(12, [(u, v) for u in range(12) for v in range(u + 1, 12)])
    with pytest.raises(P.TooManyStates):
        P.distribution(alle_minus, limit=1000)
    # ohne Grenze: jede der 2^12 Teilmengen ist erreichbar, und jeder Lauf kostet 0
    dist, zustaende = P.distribution(alle_minus)
    assert zustaende == 2 ** 12
    assert list(dist) == [0] and dist[0] == pytest.approx(1.0)
