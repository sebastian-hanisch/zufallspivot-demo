"""Zweite Rechenwege für die Tests, ohne einen Aufruf des Kerns: Instanzen nur als Menge der „−“-Paare, Brüche statt Gleitkomma.

Hier steht bewusst alles noch einmal: Pivotlauf als Schleife über Personen, Verteilung über alle n! Reihenfolgen, Optimum über alle
Einteilungen bzw. eine eigene dynamische Programmierung, schlechte Dreiecke und die Regeln als naive Mengenoperationen."""

from fractions import Fraction
from itertools import combinations, permutations


def minus_set(inst) -> frozenset:
    """Nur der Zugriff auf die Eingabe: welche Paare passen nicht."""
    return frozenset((u, v) for u, v in combinations(range(inst.n), 2) if not inst.plus[u] >> v & 1)


def paar(a, b):
    return (a, b) if a < b else (b, a)


def kosten(n, minus, label) -> int:
    return sum((label[u] == label[v]) if (u, v) in minus else (label[u] != label[v]) for u, v in combinations(range(n), 2))


def lauf(n, minus, reihenfolge) -> list:
    label = [None] * n
    for v in reihenfolge:
        if label[v] is None:
            for u in range(n):
                if label[u] is None and (u == v or paar(u, v) not in minus):
                    label[u] = v
    return label


def verteilung_aller_reihenfolgen(n, minus) -> dict:
    zaehler, gesamt = {}, 0
    for reihenfolge in permutations(range(n)):
        c = kosten(n, minus, lauf(n, minus, reihenfolge))
        zaehler[c] = zaehler.get(c, 0) + 1
        gesamt += 1
    return {c: Fraction(z, gesamt) for c, z in zaehler.items()}


def schritt(n, minus, rest: frozenset, u):
    """(neue Restmenge, Gruppe, Widersprüche) in Mengen statt Bitmasken."""
    gruppe = {u} | {v for v in rest if v != u and paar(u, v) not in minus}
    uebrig = rest - gruppe
    fehler = sum(paar(a, b) in minus for a, b in combinations(sorted(gruppe), 2))
    fehler += sum(paar(a, b) not in minus for a in gruppe for b in uebrig)
    return frozenset(uebrig), frozenset(gruppe), fehler


def verteilung_nach_regel(n, minus, waehle) -> dict:
    """Exakte Verteilung einer Regel `waehle(rest) -> Kandidaten` in Brüchen."""
    memo = {frozenset(): {0: Fraction(1)}}

    def gehe(rest):
        if rest not in memo:
            kandidaten = waehle(rest)
            aus = {}
            for u in kandidaten:
                uebrig, _, fehler = schritt(n, minus, rest, u)
                for c, p in gehe(uebrig).items():
                    aus[c + fehler] = aus.get(c + fehler, 0) + p / len(kandidaten)
            memo[rest] = aus
        return memo[rest]

    return gehe(frozenset(range(n)))


def mittel(verteilung):
    return sum(c * p for c, p in verteilung.items())


def schlechte_dreiecke(n, minus) -> list:
    return [t for t in combinations(range(n), 3) if sum(p in minus for p in combinations(t, 2)) == 1]


def kleinste(rest, schluessel):
    werte = {u: schluessel(rest, u) for u in rest}
    best = min(werte.values())
    return sorted(u for u, w in werte.items() if w == best)


def regel_grad(n, minus, aufsteigend):
    grad = [sum(paar(u, v) not in minus for v in range(n) if v != u) for u in range(n)]
    vorzeichen = 1 if aufsteigend else -1
    return lambda rest: kleinste(rest, lambda r, u: vorzeichen * grad[u])


def regel_gier(n, minus):
    dreiecke = schlechte_dreiecke(n, minus)

    def schluessel(rest, u):
        _, gruppe, fehler = schritt(n, minus, rest, u)
        zerstoert = sum(1 for t in dreiecke if set(t) <= rest and set(t) & gruppe)
        return Fraction(fehler, zerstoert) if fehler else Fraction(0)

    return lambda rest: kleinste(rest, schluessel)


def gegenpaare(n, minus, rest, u) -> list:
    """Paare vw der offenen Personen, die mit u ein schlechtes Dreieck bilden."""
    return [(v, w) for v, w in combinations(sorted(rest - {u}), 2)
            if [paar(u, v) in minus, paar(u, w) in minus, (v, w) in minus].count(True) == 1]


def regel_ladung(n, minus, x):
    def schluessel(rest, u):
        paare = gegenpaare(n, minus, rest, u)
        if not paare:
            return Fraction(0)
        ladung = sum((x.get(p, Fraction(0)) for p in paare), Fraction(0))
        return Fraction(len(paare)) / ladung if ladung else Fraction(10 ** 9)

    return lambda rest: kleinste(rest, schluessel)


def erwartung(n, minus):
    memo = {frozenset(): Fraction(0)}

    def e(rest):
        if rest not in memo:
            summe = Fraction(0)
            for u in rest:
                uebrig, _, fehler = schritt(n, minus, rest, u)
                summe += fehler + e(uebrig)
            memo[rest] = summe / len(rest)
        return memo[rest]

    return e


def regel_bedingt(n, minus):
    e = erwartung(n, minus)

    def schluessel(rest, u):
        uebrig, _, fehler = schritt(n, minus, rest, u)
        return fehler + e(uebrig)

    return lambda rest: kleinste(rest, schluessel)


def einteilungen(personen):
    if not personen:
        yield []
        return
    kopf, uebrige = personen[0], personen[1:]
    for teil in einteilungen(uebrige):
        for i in range(len(teil)):
            yield teil[:i] + [[kopf] + teil[i]] + teil[i + 1:]
        yield [[kopf]] + teil


def optimum_aller_einteilungen(n, minus) -> int:
    best = None
    for teil in einteilungen(list(range(n))):
        label = {v: i for i, gruppe in enumerate(teil) for v in gruppe}
        c = kosten(n, minus, label)
        best = c if best is None else min(best, c)
    return best


def optimum_dp(n, minus) -> int:
    """Dynamische Programmierung in reinem Python (für n bis etwa 14)."""
    plus_nachbarn = [0] * n
    gesamt_plus = 0
    for u, v in combinations(range(n), 2):
        if (u, v) not in minus:
            plus_nachbarn[u] |= 1 << v
            plus_nachbarn[v] |= 1 << u
            gesamt_plus += 1
    gewicht = [0] * (1 << n)
    for s in range(1, 1 << n):
        tief = (s & -s).bit_length() - 1
        r = s & (s - 1)
        gewicht[s] = gewicht[r] + bin(r).count("1") - 2 * bin(plus_nachbarn[tief] & r).count("1")
    best = [0] * (1 << n)
    for s in range(1, 1 << n):
        tief = s & -s
        r = s ^ tief
        teil, wert = r, None
        while True:
            c = gewicht[teil | tief] + best[r ^ teil]
            wert = c if wert is None or c < wert else wert
            if not teil:
                break
            teil = (teil - 1) & r
        best[s] = wert
    return gesamt_plus + best[-1]


def disjunkte_schlechte_dreiecke(n, minus, versuche=60) -> int:
    """Untere Schranke: schlechte Dreiecke ohne gemeinsames Paar, gierig gesammelt (eigene, einfache Fassung)."""
    import random

    dreiecke = schlechte_dreiecke(n, minus)
    rng = random.Random(5)
    best = 0
    for _ in range(versuche):
        rng.shuffle(dreiecke)
        benutzt, zahl = set(), 0
        for t in dreiecke:
            kanten = list(combinations(t, 2))
            if not any(k in benutzt for k in kanten):
                benutzt.update(kanten)
                zahl += 1
        best = max(best, zahl)
    return best


def packungswert(n, minus, y) -> Fraction:
    """Wert einer Dreieckspackung, nachdem ihre Zulässigkeit hier geprüft wurde."""
    schlecht = set(schlechte_dreiecke(n, minus))
    last = {}
    for t, wert in y.items():
        assert t in schlecht and wert >= 0, ("keine Packung", t)
        for p in combinations(t, 2):
            last[p] = last.get(p, Fraction(0)) + wert
    assert all(v <= 1 for v in last.values()), "ein Paar ist überladen"
    return sum(y.values(), Fraction(0))
