"""Nachbessern (Lokalsuche): jeder Zug gegen eine volle Neubewertung, das Ende ist ein lokales Optimum, Arbeit wird gezählt."""

import random
from itertools import combinations

import pytest

import orakel as O
import zpv_pivot as P
import zpv_search as Q
from zpv_rng import SplitMix64
from zpv_scenario import from_minus, pair_family, random_signs


def label(n, gruppen):
    return P.labels_from_groups(n, gruppen)


def kosten(inst, gruppen):
    return O.kosten(inst.n, O.minus_set(inst), label(inst.n, gruppen))


def zufaellige_gruppen(rng, n, wie_viele=4):
    gruppen = [0] * wie_viele
    for v in range(n):
        gruppen[rng.randrange(wie_viele)] |= 1 << v
    return [g for g in gruppen if g]


def test_gewinn_eines_knotens_von_hand(sechs_eins):
    assert Q.gain(sechs_eins, 2, 0b111111) == 5           # 2 passt zu allen fünf anderen
    assert Q.gain(sechs_eins, 0, 0b111110) == 4 - 1       # vier passen, 1 nicht


def test_knotenzug_aendert_die_kosten_um_genau_den_gewinn():
    rng = random.Random(3)
    for fall in range(60):
        n = rng.randint(4, 9)
        inst = random_signs(n, 50, fall)
        gruppen = zufaellige_gruppen(rng, n)
        u = rng.randrange(n)
        vorher = kosten(inst, gruppen)
        neu = list(gruppen)
        bewegt = Q.move_node(inst, neu, u, SplitMix64(fall), "kleinster")
        assert P.check_partition(inst, neu)
        nachher = kosten(inst, neu)
        if bewegt:
            assert nachher < vorher
        else:
            assert nachher == vorher and neu == gruppen
        # der gewählte Zug ist der beste aller Verschiebungen von u
        alle = [vorher]
        for ziel in range(len(gruppen) + 1):
            probe = [g & ~(1 << u) for g in gruppen] + [0]
            probe[ziel] |= 1 << u
            alle.append(kosten(inst, [g for g in probe if g]))
        assert nachher == min(alle)


def test_verschmelzen_gewinn_gegen_volle_neubewertung():
    rng = random.Random(4)
    for fall in range(60):
        n = rng.randint(4, 9)
        inst = random_signs(n, 60, fall)
        gruppen = zufaellige_gruppen(rng, n)
        if len(gruppen) < 2:
            continue
        a, b = gruppen[0], gruppen[1]
        verschmolzen = [a | b] + gruppen[2:]
        assert Q.merge_gain(inst, a, b) == kosten(inst, gruppen) - kosten(inst, verschmolzen)


@pytest.mark.parametrize("regel", Q.TIE_RULES)
def test_ende_ist_ein_lokales_optimum(regel):
    """Nach dem Abstieg verbessert weder eine Verschiebung noch ein Verschmelzen (volle Neubewertung)."""
    rng = random.Random(5)
    for fall in range(40):
        n = rng.randint(4, 10)
        inst = random_signs(n, 55, 100 + fall)
        start = zufaellige_gruppen(rng, n, 5)
        ende, gelesen = Q.descend(inst, start, SplitMix64(fall), regel)
        assert P.check_partition(inst, ende)
        wert = kosten(inst, ende)
        assert wert <= kosten(inst, start)
        for u in range(n):
            for ziel in range(len(ende) + 1):
                probe = [g & ~(1 << u) for g in ende] + [0]
                probe[ziel] |= 1 << u
                assert kosten(inst, [g for g in probe if g]) >= wert
        for i, j in combinations(range(len(ende)), 2):
            probe = [g for k, g in enumerate(ende) if k not in (i, j)] + [ende[i] | ende[j]]
            assert kosten(inst, probe) >= wert
        assert gelesen >= n * (n - 1) + n * (n - 1) // 2       # mindestens ein voller Durchgang


def test_nachbessern_repariert_den_teuren_lauf_der_paarfamilie():
    for m in range(1, 11):
        inst = pair_family(20, m)
        teuer = [((1 << 20) - 1) & ~1, 1]               # alle außer Person 0, und Person 0 allein
        assert kosten(inst, teuer) == 17 + m
        verschmolzen = list(teuer)
        assert Q.merge_once(inst, verschmolzen) and kosten(inst, verschmolzen) == m
        assert not Q.merge_once(inst, verschmolzen)
        ende, _ = Q.descend(inst, teuer, SplitMix64(m))
        assert kosten(inst, ende) == m


def test_nachgebesserter_pivot_lauf_ist_nicht_teurer_als_der_lauf():
    """Grundlage der Zeile „im Erwartungswert ≤ 3 · Optimum (vom Pivot geerbt)“: jeder Zug muss echt sparen."""
    for fall in range(120):
        inst = random_signs(12, (30, 50, 70)[fall % 3], fall)
        rng = SplitMix64(1000 + fall)
        gruppen, _ = Q.pivot_run(inst, rng)
        vorher = kosten(inst, gruppen)
        ende, _ = Q.descend(inst, gruppen, rng, Q.TIE_RULES[fall % 2])
        assert kosten(inst, ende) <= vorher


@pytest.mark.parametrize("regel", Q.TIE_RULES)
def test_paarfamilie_nach_jedem_ersten_pivot_endet_das_nachbessern_im_optimum(regel):
    """n = 20: Der erste Pivot legt auf dieser Familie den ganzen Lauf fest (eine Gruppe, oder alle außer seinem Partner)."""
    voll = (1 << 20) - 1
    for m in range(1, 11):
        inst = pair_family(20, m)
        for u in range(20):
            gruppe, _ = P.step(inst, voll, u)
            gruppen = [gruppe] + ([voll & ~gruppe] if voll & ~gruppe else [])
            assert (voll & ~gruppe).bit_count() == (1 if u < 2 * m else 0)
            for seed in range(5):
                ende, _ = Q.descend(inst, list(gruppen), SplitMix64(seed), regel)
                assert kosten(inst, ende) == m, (m, u, seed)


def test_gelesene_urteile_eines_pivot_laufs():
    """Alle „passt nicht“ (n = 5): fünf Pivots, gelesen 4 + 3 + 2 + 1 + 0 = 10. Alle „passt“: ein Pivot, 4."""
    alle_minus = from_minus(5, list(combinations(range(5), 2)))
    gruppen, gelesen = Q.pivot_run(alle_minus, SplitMix64(1))
    assert len(gruppen) == 5 and gelesen == 10
    gruppen, gelesen = Q.pivot_run(from_minus(5, []), SplitMix64(1))
    assert len(gruppen) == 1 and gelesen == 4
    bester, gesamt = Q.best_of_pivot_runs(alle_minus, 3, SplitMix64(2))
    assert bester == 0 and gesamt == 3 * (10 + 10)       # je Lauf Pivotarbeit plus eine Kostenberechnung


def test_neustarts_bleiben_im_budget_und_der_erste_zaehlt_immer():
    inst = random_signs(20, 50, 3)
    bester, zahl, gelesen = Q.restarts_within(inst, 20_000, SplitMix64(9), 4)
    assert zahl >= 1 and gelesen <= 20_000 and bester >= 0
    _, zahl_klein, _ = Q.restarts_within(inst, 1, SplitMix64(9), 4)
    assert zahl_klein == 1


def test_pivot_dann_nachbessern_ist_wiederholbar_und_haengt_am_schluessel():
    inst = random_signs(16, 50, 2)
    a = Q.pivot_then_descend(inst, 8, (1, 2, 3))
    assert a == Q.pivot_then_descend(inst, 8, (1, 2, 3))
    assert len(a) == 8
    assert min(a) >= O.optimum_dp(16, O.minus_set(inst))
