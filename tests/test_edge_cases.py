"""Randfälle: eine Person, zwei Personen, alle „passt“, alle „passt nicht“ (Optimum 0), leere Eingabe der Prüffunktionen."""

from itertools import combinations

import pytest

import zpv_pivot as P
import zpv_rules as R
import zpv_search as Q
from zpv_rng import SplitMix64
from zpv_scenario import from_minus, pair_family


def alle_regeln(inst):
    return [None, R.degree_rule(inst, True), R.degree_rule(inst, False), R.greedy_rule(inst), R.lp_rule(inst, {}),
            R.condexp_rule(inst)]


def test_eine_person():
    inst = from_minus(1, [])
    assert P.distribution(inst)[0] == {0: 1.0}
    assert P.one_group_cost(inst) == 0 == P.singles_cost(inst)
    gruppen, _ = Q.descend(inst, [1], SplitMix64(1))
    assert gruppen == [1]


@pytest.mark.parametrize("minus, soll", [([], 0), ([(0, 1)], 0)])
def test_genau_zwei_personen(minus, soll):
    inst = from_minus(2, minus)
    assert R.bad_triples(inst) == []
    for regel in alle_regeln(inst):
        dist = P.distribution(inst, regel)[0]
        assert list(dist) == [soll] and sum(dist.values()) == pytest.approx(1.0)
    gruppen, _ = Q.descend(inst, [0b01, 0b10], SplitMix64(2))
    assert Q.groups_cost(inst, gruppen) == soll
    assert len(gruppen) == (1 if not minus else 2)


@pytest.mark.parametrize("alle_minus", [False, True])
def test_widerspruchsfreie_eingaben_haben_optimum_null(alle_minus):
    """Alle „passt“ oder alle „passt nicht“: jede Regel und jeder Zufallslauf kostet 0; Verhältnisse werden nicht gebildet."""
    n = 8
    inst = from_minus(n, list(combinations(range(n), 2)) if alle_minus else [])
    for regel in alle_regeln(inst):
        assert list(P.distribution(inst, regel)[0]) == [0]
    assert min(P.one_group_cost(inst), P.singles_cost(inst)) == 0


def test_paarfamilie_an_den_grenzen_von_m():
    assert P.distribution(pair_family(4, 2))[0] == {3: pytest.approx(1.0)}      # n = 4, m' = 2: 3·4/2 − 3
    assert P.distribution(pair_family(20, 0))[0] == {0: pytest.approx(1.0)}      # ohne störendes Paar: eine Gruppe


def test_bester_von_einem_und_von_sehr_vielen():
    dist = P.distribution(pair_family(20, 9))[0]
    assert P.expected_min(dist, 1) == pytest.approx(P.mean(dist))
    assert P.expected_min(dist, 10_000) == pytest.approx(9.0)


def test_gleichstand_median_genau_bei_der_haelfte():
    assert P.median({3: 0.5, 9: 0.5}) == 3


def test_regel_mit_unendlichem_schluessel():
    """Ladung 0 auf den Gegenpaaren eines Pivots: Quotient unendlich, er wird nur gewählt, wenn alle so sind."""
    inst = pair_family(6, 1)
    kandidaten = R.lp_rule(inst, {})((1 << 6) - 1)
    assert kandidaten == list(range(6))                      # alle Quotienten unendlich: alle sind gleich gut
