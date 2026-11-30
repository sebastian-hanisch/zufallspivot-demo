"""Reihenfolgeregeln für den Pivot: je Regel eine eigene Kandidatenfunktion `choose(rest)`.

Eine Regel wählt den Pivot mit dem kleinsten Schlüssel; bei Gleichstand liefert sie alle gleich guten Kandidaten. `distribution`
rechnet dann über alle Gleichstände (gleichverteilt) und liefert damit auch den billigsten und den teuersten Gleichstandsweg.
Die Gruppe ist in jeder Regel dieselbe wie beim Zufalls-Pivot: Pivot plus offene „+“-Nachbarn."""

from fractions import Fraction
from itertools import combinations

from zpv_pivot import bits, step
from zpv_scenario import Instance

TIE = 1e-9   # Schlüssel, die sich um höchstens diesen Anteil unterscheiden, gelten als gleich


def rule_by_key(key):
    """Aus einem Schlüssel eine Regel machen: Kandidaten sind alle Knoten mit dem kleinsten Schlüssel."""
    def choose(rest: int) -> list[int]:
        scored = [(key(rest, u), u) for u in bits(rest)]
        best = min(s for s, _ in scored)
        bound = best + TIE * max(1.0, abs(best))
        return [u for s, u in scored if s <= bound]
    return choose


def degree_rule(inst: Instance, ascending: bool):
    """Grad = Zahl der „+“-Partner in der ganzen Eingabe (nicht nur unter den offenen Knoten)."""
    degree = [m.bit_count() for m in inst.plus]
    sign = 1 if ascending else -1
    return rule_by_key(lambda rest, u: sign * degree[u])


def bad_triples(inst: Instance) -> list[tuple[int, int, int]]:
    """Schlechte Dreiecke: genau zwei Paare „+“, eines „−“; jede Einteilung verletzt mindestens eines davon."""
    p = inst.plus
    return [(a, b, c) for a, b, c in combinations(range(inst.n), 3) if (p[a] >> b & 1) + (p[a] >> c & 1) + (p[b] >> c & 1) == 2]


def opposite_pairs(inst: Instance, rest: int, u: int) -> list[tuple[int, int]]:
    """Offene Paare vw, die mit u ein schlechtes Dreieck bilden: genau die Widersprüche, die der Pivot u festlegt."""
    plus = inst.plus
    near = plus[u] & rest
    far = rest & ~near & ~(1 << u)
    out = []
    for v in bits(near):
        # beide in der Gruppe, aber „−“
        out += [(v, w) for w in bits(near & ~plus[v] & ~((2 << v) - 1))]
        # v in der Gruppe, w draußen, aber „+“
        out += [(v, w) if v < w else (w, v) for w in bits(plus[v] & far)]
    return out


def greedy_rule(inst: Instance):
    """Gier je Dreieck: wenigste neue Widersprüche je zerstörtem schlechtem Dreieck (zerstört: ein Eckknoten wird vergeben)."""
    masks = [(1 << a) | (1 << b) | (1 << c) for a, b, c in bad_triples(inst)]
    alive: dict[int, list[int]] = {}

    def key(rest: int, u: int) -> float:
        group, errors = step(inst, rest, u)
        if not errors:
            return 0.0
        if rest not in alive:
            alive[rest] = [t for t in masks if t & rest == t]
        return errors / sum(1 for t in alive[rest] if t & group)

    return rule_by_key(key)


def pair_index(n: int) -> dict[tuple[int, int], int]:
    return {p: k for k, p in enumerate(combinations(range(n), 2))}


def check_cover(inst: Instance, x: dict) -> bool:
    """Unabhängige Prüffunktion der Ladung: x >= 0 und jedes schlechte Dreieck bekommt zusammen mindestens 1 (exakt in Brüchen)."""
    if any(v < 0 for v in x.values()):
        return False
    return all(x.get((a, b), 0) + x.get((a, c), 0) + x.get((b, c), 0) >= 1 for a, b, c in bad_triples(inst))


def check_packing(inst: Instance, y: dict) -> bool:
    """Unabhängige Prüffunktion einer Dreieckspackung: y >= 0 nur auf schlechten Dreiecken, jedes Paar bekommt zusammen höchstens 1.

    Eine zulässige Packung ist eine untere Schranke: Jede Einteilung hat mindestens Summe y Widersprüche."""
    bad = set(bad_triples(inst))
    load: dict[tuple[int, int], Fraction] = {}
    for t, value in y.items():
        if value < 0 or t not in bad:
            return False
        for p in combinations(t, 2):
            load[p] = load.get(p, 0) + value
    return all(v <= 1 for v in load.values())


def lp_rule(inst: Instance, x: dict):
    """Feste Regel mit LP-Schranke (Algorithmus 4 bei Fischer u. a., Rahmen van Zuylen/Williamson).

    Kleinster Quotient „neue Widersprüche / Ladung dieser Paare“. Für jede zulässige Ladung x gibt es in jedem Zustand einen
    Pivot mit Quotient höchstens 3, also kosten alle Läufe zusammen höchstens 3 mal die Summe der Ladungen."""
    charge = {p: float(v) for p, v in x.items()}

    def key(rest: int, u: int) -> float:
        pairs = opposite_pairs(inst, rest, u)
        if not pairs:
            return 0.0
        total = sum(charge.get(p, 0.0) for p in pairs)
        return len(pairs) / total if total > 1e-12 else float("inf")

    return rule_by_key(key)


def expected_cost_table(inst: Instance):
    """E(R) = Mittel über u in R von [neue Widersprüche + E(R ohne Gruppe)]: der bedingte Erwartungswert als Rekursion."""
    memo = {0: 0.0}

    def expect(rest: int) -> float:
        value = memo.get(rest)
        if value is None:
            total = 0.0
            for u in bits(rest):
                group, errors = step(inst, rest, u)
                total += errors + expect(rest & ~group)
            value = memo[rest] = total / rest.bit_count()
        return value

    return expect, memo


def condexp_rule(inst: Instance, table=None):
    """Bedingte Erwartung (Verfahren aus „Aus dem Erwartungswert wird ein Verfahren“): Pivot mit kleinstem c(u) + E(Rest).

    Weil E(R) das Mittel dieser Werte ist, steigt der Erwartungswert nie: Kosten <= E(Zufalls-Pivot)."""
    expect = (table or expected_cost_table(inst))[0]

    def key(rest: int, u: int) -> float:
        group, errors = step(inst, rest, u)
        return errors + expect(rest & ~group)

    return rule_by_key(key)
