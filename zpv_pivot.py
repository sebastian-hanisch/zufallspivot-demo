"""Der Pivot (KwikCluster, CC-Pivot): ein Schritt, ein Lauf und die exakte Kostenverteilung ohne Stichprobe.

Nach dem Pivot u bleibt von der Restmenge R nur R ∩ N⁻(u) offen (die „−“-Partner von u). Erreichbare Restmengen sind also Schnitte der
„−“-Nachbarschaften paarweise unverträglicher Pivots. Ein Merkspeicher über diese Restmengen liefert die ganze Verteilung der Kosten.
Allgemein ist die Zahl der Restmengen exponentiell (alle Paare „−“: alle Teilmengen); deshalb gibt es eine Grenze."""

from itertools import combinations

from zpv_scenario import Instance

STATE_LIMIT = 300_000   # so viele Restmengen werden höchstens gerechnet


class TooManyStates(RuntimeError):
    """Die exakte Verteilung bräuchte mehr als STATE_LIMIT Restmengen."""


def bits(mask: int):
    """Die Nummern der gesetzten Bits, aufsteigend."""
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def step(inst: Instance, rest: int, u: int) -> tuple[int, int]:
    """Ein Pivotschritt: Gruppe = u und seine offenen „+“-Nachbarn. Liefert (Gruppe, dabei festgelegte Widersprüche).

    Gezählt werden die „−“-Paare innerhalb der Gruppe und die „+“-Paare zwischen Gruppe und Rest."""
    plus = inst.plus
    group = (plus[u] | 1 << u) & rest
    left = rest & ~group
    size = group.bit_count()
    inner_plus = 0
    cut = 0
    for v in bits(group):
        inner_plus += (plus[v] & group).bit_count()
        cut += (plus[v] & left).bit_count()
    return group, size * (size - 1) // 2 - inner_plus // 2 + cut


def distribution(inst: Instance, choose=None, limit: int = STATE_LIMIT) -> tuple[dict[int, float], int]:
    """Exakte Verteilung {Kosten: Wahrscheinlichkeit} und Zahl der gerechneten Restmengen.

    `choose(rest)` liefert die Kandidaten, unter denen gleichverteilt gewählt wird; ohne `choose` ist es der Zufalls-Pivot.
    Bei einer festen Regel sind die Kandidaten alle Knoten mit dem besten Schlüssel: die Verteilung läuft über alle Gleichstände."""
    memo: dict[int, dict[int, float]] = {0: {0: 1.0}}

    def walk(rest: int) -> dict[int, float]:
        known = memo.get(rest)
        if known is not None:
            return known
        pivots = list(bits(rest)) if choose is None else choose(rest)
        out: dict[int, float] = {}
        weight = 1.0 / len(pivots)
        for u in pivots:
            group, errors = step(inst, rest, u)
            for value, p in walk(rest & ~group).items():
                out[value + errors] = out.get(value + errors, 0.0) + weight * p
        memo[rest] = out
        if len(memo) > limit:
            raise TooManyStates(f"mehr als {limit} Restmengen")
        return out

    result = walk((1 << inst.n) - 1)
    return dict(sorted(result.items())), len(memo)


def mean(dist: dict[int, float]) -> float:
    return sum(v * p for v, p in dist.items())


def prob_of(dist: dict[int, float], value: int) -> float:
    return dist.get(value, 0.0)


def expected_min(dist: dict[int, float], k: int) -> float:
    """Erwartungswert des kleinsten von k unabhängigen Läufen („bester von k, im Mittel“)."""
    values = sorted(dist)
    above, total = 1.0, 0.0
    for i, v in enumerate(values):
        below = 0.0 if i == len(values) - 1 else max(0.0, above - dist[v])
        total += v * (above ** k - below ** k)
        above = below
    return total


def median(dist: dict[int, float]) -> int:
    """Kleinster Wert, bei dem die aufsummierte Wahrscheinlichkeit mindestens 1/2 ist (Median-Lauf)."""
    acc = 0.0
    for v in sorted(dist):
        acc += dist[v]
        if acc >= 0.5 - 1e-12:
            return v
    return max(dist)


def run_steps(inst: Instance, order: list[int]) -> list[tuple[int, int, int]]:
    """Ein Lauf in der Reihenfolge `order`: je Schritt (Pivot, Gruppe als Bitmaske, neue Widersprüche).

    Bereits vergebene Knoten werden in der Reihenfolge übersprungen; so ist jeder Pivot gleichverteilt unter den offenen."""
    rest = (1 << inst.n) - 1
    steps = []
    for u in order:
        if rest >> u & 1:
            group, errors = step(inst, rest, u)
            steps.append((u, group, errors))
            rest &= ~group
    return steps


def labels_from_groups(n: int, groups: list[int]) -> list[int]:
    """Gruppennummer je Knoten (in der Reihenfolge der Gruppen); noch nicht vergebene Knoten bekommen -1."""
    labels = [-1] * n
    for i, group in enumerate(groups):
        for v in bits(group):
            labels[v] = i
    return labels


def cost(inst: Instance, labels) -> int:
    """Widersprüche einer Einteilung, Paar für Paar gezählt."""
    plus = inst.plus
    return sum(1 for u, v in combinations(range(inst.n), 2) if bool(plus[u] >> v & 1) != (labels[u] == labels[v]))


def check_partition(inst: Instance, groups: list[int]) -> bool:
    """Unabhängige Prüffunktion: nichtleere Gruppen, die alle Knoten genau einmal enthalten."""
    seen = 0
    for group in groups:
        if not group or seen & group:
            return False
        seen |= group
    return seen == (1 << inst.n) - 1


def one_group_cost(inst: Instance) -> int:
    """„Alle in eine Gruppe“: jedes „−“-Paar ist ein Widerspruch."""
    return inst.n * (inst.n - 1) // 2 - sum(m.bit_count() for m in inst.plus) // 2


def singles_cost(inst: Instance) -> int:
    """„Alle einzeln“: jedes „+“-Paar ist ein Widerspruch."""
    return sum(m.bit_count() for m in inst.plus) // 2


def free_nodes(inst: Instance) -> int:
    """Zahl der Knoten ohne „−“: als Pivot vereinen sie alle offenen Knoten."""
    return sum(1 for m in inst.plus if m.bit_count() == inst.n - 1)
