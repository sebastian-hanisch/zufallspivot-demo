"""Orakel: der Kern gegen zweite Rechenwege (tests/orakel.py ruft keinen Kerncode auf).

Verteilung gegen alle n! Reihenfolgen, Regeln gegen naive Mengenoperationen in Brüchen, Optimum gegen alle Einteilungen und eine
eigene dynamische Programmierung, dazu die Beweisschritte der Zusagen und die Formeln der Paarfamilie."""

import random
from fractions import Fraction as F
from itertools import combinations, permutations

import pytest

import orakel as O
import zpv_pivot as P
import zpv_rules as R
from zpv_rng import SplitMix64
from zpv_scenario import from_minus, pair_family


def zufallsgraph(rng, kleinste=3, groesste=6):
    n = rng.randint(kleinste, groesste)
    q = rng.random()
    return n, frozenset(p for p in combinations(range(n), 2) if rng.random() < q)


def gleich(float_verteilung, exakt):
    assert sorted(float_verteilung) == sorted(exakt)
    for kosten, p in exakt.items():
        assert float_verteilung[kosten] == pytest.approx(float(p), rel=1e-9)


def test_orakel_selbst_am_handbeispiel_der_sechs_personen():
    erwartet = {1: {1: F(2, 3), 4: F(1, 3)}, 2: {2: F(1, 3), 5: F(2, 3)}, 3: {6: F(1)}}
    for m, verteilung in erwartet.items():
        minus = frozenset((2 * i, 2 * i + 1) for i in range(m))
        assert O.verteilung_aller_reihenfolgen(6, minus) == verteilung
        assert O.optimum_aller_einteilungen(6, minus) == m == O.optimum_dp(6, minus)


def test_verteilung_gegen_alle_reihenfolgen():
    rng = random.Random(11)
    for _ in range(40):
        n, minus = zufallsgraph(rng)
        dist, _ = P.distribution(from_minus(n, minus))
        gleich(dist, O.verteilung_aller_reihenfolgen(n, minus))


def test_regeln_gegen_naive_fassung_in_bruechen():
    rng = random.Random(12)
    for _ in range(40):
        n, minus = zufallsgraph(rng, 3, 7)
        inst = from_minus(n, minus)
        paare = {
            "asc": (R.degree_rule(inst, True), O.regel_grad(n, minus, True)),
            "desc": (R.degree_rule(inst, False), O.regel_grad(n, minus, False)),
            "gier": (R.greedy_rule(inst), O.regel_gier(n, minus)),
            "bedingt": (R.condexp_rule(inst), O.regel_bedingt(n, minus)),
        }
        for name, (kern, naiv) in paare.items():
            gleich(P.distribution(inst, kern)[0], O.verteilung_nach_regel(n, minus, naiv))


def test_lp_regel_gegen_naive_fassung_mit_vorgegebener_ladung():
    """Jede zulässige Ladung, auch eine ungeschickte: hier gleichmäßig 1 auf allen „−“-Paaren plus Zufallsanteile."""
    rng = random.Random(13)
    for _ in range(30):
        n, minus = zufallsgraph(rng, 4, 7)
        inst = from_minus(n, minus)
        x = {p: F(rng.choice((0, 1, 2)), 2) for p in combinations(range(n), 2)}
        for t in O.schlechte_dreiecke(n, minus):
            if sum(x[p] for p in combinations(t, 2)) < 1:
                x[(t[0], t[1])] += 1
        assert R.check_cover(inst, x)
        kern = P.distribution(inst, R.lp_rule(inst, x))[0]
        gleich(kern, O.verteilung_nach_regel(n, minus, O.regel_ladung(n, minus, x)))
        assert max(kern) <= 3 * sum(x.values())        # Zusage: jeder Weg über die Gleichstände


def test_zusagen_auf_zufallsgraphen():
    """E ≤ 3·OPT; bedingte Erwartung ≤ E; gemessen gegen das Optimum aus allen Einteilungen."""
    rng = random.Random(14)
    for _ in range(40):
        n, minus = zufallsgraph(rng, 4, 7)
        inst = from_minus(n, minus)
        opt = O.optimum_aller_einteilungen(n, minus)
        dist = P.distribution(inst)[0]
        assert min(dist) >= opt
        assert P.mean(dist) <= 3 * opt + 1e-9
        bedingt = P.distribution(inst, R.condexp_rule(inst))[0]
        assert max(bedingt) <= P.mean(dist) + 1e-9
        if opt == 0:
            assert max(dist) == 0


def test_beweisgedanke_pt_durch_drei_ist_eine_packung():
    """E[Kosten] = Summe p_t, und p_t/3 ist eine Packung der schlechten Dreiecke (Beweis zu ACN Satz 6.1)."""
    rng = random.Random(15)
    for _ in range(25):
        n, minus = zufallsgraph(rng, 4, 6)
        dreiecke = O.schlechte_dreiecke(n, minus)
        memo = {frozenset(): {}}

        def p_t(rest):
            if rest not in memo:
                aus = {}
                for u in rest:
                    uebrig, _, _ = O.schritt(n, minus, rest, u)
                    innen = p_t(uebrig)
                    for t in dreiecke:
                        if set(t) <= rest:
                            wert = F(1) if u in t else innen.get(t, F(0))
                            aus[t] = aus.get(t, F(0)) + wert / len(rest)
                memo[rest] = aus
            return memo[rest]

        werte = p_t(frozenset(range(n)))
        assert sum(werte.values(), F(0)) == O.mittel(O.verteilung_aller_reihenfolgen(n, minus))
        O.packungswert(n, minus, {t: p / 3 for t, p in werte.items()})   # prüft die Zulässigkeit


def test_schlechte_dreiecke_und_gegenpaare():
    rng = random.Random(16)
    for _ in range(30):
        n, minus = zufallsgraph(rng, 3, 8)
        inst = from_minus(n, minus)
        assert sorted(R.bad_triples(inst)) == sorted(O.schlechte_dreiecke(n, minus))
        for u in range(n):
            assert sorted(R.opposite_pairs(inst, (1 << n) - 1, u)) == O.gegenpaare(n, minus, frozenset(range(n)), u)
            # genau die Widersprüche, die der Pivot festlegt
            assert P.step(inst, (1 << n) - 1, u)[1] == O.schritt(n, minus, frozenset(range(n)), u)[2] == len(R.opposite_pairs(inst, (1 << n) - 1, u))


def test_paarfamilie_formeln_gegen_alle_reihenfolgen_und_einteilungen():
    for n in range(4, 8):
        for m in range(1, n // 2 + 1):
            minus = frozenset((2 * i, 2 * i + 1) for i in range(m))
            alle = O.verteilung_aller_reihenfolgen(n, minus)
            schlecht = F(2 * m, n)
            erwartet = {n + m - 3: schlecht}
            if schlecht < 1:
                erwartet[m] = 1 - schlecht
            assert alle == erwartet
            assert O.optimum_aller_einteilungen(n, minus) == m
            assert O.mittel(alle) / m == 3 - F(6, n)
            dist = P.distribution(pair_family(n, m))[0]
            for k in (1, 2, 3, 10):
                assert P.expected_min(dist, k) / m == pytest.approx(float(1 + schlecht ** k * F(n - 3, m)), rel=1e-9)


def test_bester_von_k_gegen_aufzaehlung_aller_k_tupel():
    dist = {2: 0.25, 5: 0.5, 9: 0.25}
    werte = list(dist)
    for k in (1, 2, 3, 4):
        summe = 0.0
        tupel = [()]
        for _ in range(k):
            tupel = [t + (w,) for t in tupel for w in werte]
        for t in tupel:
            p = 1.0
            for w in t:
                p *= dist[w]
            summe += p * min(t)
        assert P.expected_min(dist, k) == pytest.approx(summe, rel=1e-12)


def test_jede_pivotfolge_bei_fast_allen_gleich_wenn_jeder_ein_streitpaar_hat():
    """m' = n/2: alle n! Folgen (n = 6 und 8) kosten 3n/2 − 3 und liefern n verschiedene Einteilungen."""
    for n in (6, 8):
        minus = frozenset((2 * i, 2 * i + 1) for i in range(n // 2))
        kosten, einteilungen = set(), set()
        for folge in permutations(range(n)):
            label = O.lauf(n, minus, folge)
            kosten.add(O.kosten(n, minus, label))
            einteilungen.add(frozenset(frozenset(v for v in range(n) if label[v] == x) for x in set(label)))
        assert kosten == {3 * n // 2 - 3}
        assert len(einteilungen) == n


def test_ein_verschmelzen_repariert_jeden_teuren_lauf():
    """Für n bis 12 und jedes m': aus „alle außer v“ plus „v allein“ wird durch Verschmelzen eine Einteilung mit m' Widersprüchen."""
    for n in range(4, 13):
        for m in range(1, n // 2 + 1):
            minus = frozenset((2 * i, 2 * i + 1) for i in range(m))
            for v in range(2 * m):
                getrennt = [1 if u == v else 0 for u in range(n)]
                assert O.kosten(n, minus, getrennt) - O.kosten(n, minus, [0] * n) == n - 3
                assert O.kosten(n, minus, [0] * n) == m


def test_markov_folgerung_je_lauf():
    """P(Kosten − OPT ≥ t·OPT) ≤ 2/t' mit t' = t − 1: auf der Paarfamilie für alle m' und mehrere Schwellen."""
    for m in range(1, 11):
        dist = P.distribution(pair_family(20, m))[0]
        for eps in (0.5, 1, 3, 10):
            assert sum(p for c, p in dist.items() if c > (3 + eps) * m) <= 2 / (2 + eps) + 1e-12


def test_gezogene_laeufe_liegen_im_band_der_exakten_verteilung():
    """Für n = 40 gibt es keine Aufzählung: 4 000 gezogene Läufe, Abstand höchstens 5 Standardfehler."""
    rng = random.Random(17)
    for fall in range(3):
        n = 40
        minus = frozenset(p for p in combinations(range(n), 2) if (p[0] % 4 != p[1] % 4) != (rng.random() < 0.02 * fall))
        inst = from_minus(n, minus)
        dist = P.distribution(inst)[0]
        zieher = SplitMix64(100 + fall)
        werte = []
        for _ in range(4000):
            folge = list(range(n))
            zieher.shuffle(folge)
            werte.append(O.kosten(n, minus, O.lauf(n, minus, folge)))
        mittel = sum(werte) / len(werte)
        streuung = (sum((v - P.mean(dist)) ** 2 * p for v, p in dist.items()) / len(werte)) ** 0.5
        assert abs(mittel - P.mean(dist)) < 5 * streuung + 1e-9, (fall, mittel, P.mean(dist))
        assert set(werte) <= set(dist)


def test_eigenschaften_umnummerieren_und_zusatzperson():
    """Umnummerieren ändert Verteilung, Gier, Grad und bedingte Erwartung nicht; eine Person, die zu niemandem passt, ändert keine Kosten."""
    rng = random.Random(18)
    for _ in range(25):
        n, minus = zufallsgraph(rng, 4, 8)
        neu = list(range(n))
        rng.shuffle(neu)
        umbenannt = from_minus(n, [O.paar(neu[u], neu[v]) for u, v in minus])
        mit_zusatz = from_minus(n + 1, list(minus) + [(u, n) for u in range(n)])
        inst = from_minus(n, minus)
        for waehle in (lambda i: None, lambda i: R.greedy_rule(i), lambda i: R.condexp_rule(i), lambda i: R.degree_rule(i, True),
                       lambda i: R.degree_rule(i, False)):
            a = P.distribution(inst, waehle(inst))[0]
            b = P.distribution(umbenannt, waehle(umbenannt))[0]
            assert sorted(a) == sorted(b)
            assert all(a[c] == pytest.approx(b[c], rel=1e-9) for c in a)
        original = P.distribution(inst)[0]
        zusatz = P.distribution(mit_zusatz)[0]
        assert sorted(original) == sorted(zusatz) and P.mean(original) == pytest.approx(P.mean(zusatz), rel=1e-9)
