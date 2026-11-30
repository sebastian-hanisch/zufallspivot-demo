"""Nachbessern (Lokalsuche) und ihre gezählte Arbeit.

Züge: einen Knoten in eine andere oder in eine neue Gruppe verschieben; zwei Gruppen verschmelzen. Beides nur, wenn die Zahl der
Widersprüche dadurch echt sinkt; Ende, wenn kein solcher Zug mehr da ist. Gruppen sind Bitmasken. Für die Lokalsuche wird keine
Gütezusage behauptet.

Arbeit wird als Zahl gelesener Paar-Urteile gezählt: ein Knotenzug liest die n - 1 Urteile des Knotens, eine Durchsicht der
Gruppenpaare höchstens alle n(n-1)/2, eine Kostenberechnung alle n(n-1)/2, ein Pivotschritt die Urteile zu den offenen Knoten."""

from zpv_pivot import bits, cost, labels_from_groups, one_group_cost, run_steps
from zpv_rng import SplitMix64
from zpv_scenario import STROM_NACHBESSERN, Instance, derive_seed

TIE_RULES = ("kleinster", "zufall")   # bei mehreren gleich guten Zielgruppen: die mit dem kleinsten Knoten bzw. eine gezogene


def gain(inst: Instance, u: int, group: int) -> int:
    """„+“ minus „−“ zwischen u und der Gruppe (u selbst zählt nicht): so viele Widersprüche spart u, wenn er dort ist."""
    others = group & ~(1 << u)
    return 2 * (inst.plus[u] & others).bit_count() - others.bit_count()


def move_node(inst: Instance, groups: list[int], u: int, rng: SplitMix64, tie: str) -> bool:
    """Knoten u in die beste andere (oder eine neue) Gruppe verschieben, wenn das echt weniger Widersprüche gibt."""
    bit = 1 << u
    home = next(i for i, g in enumerate(groups) if g & bit)
    here = gain(inst, u, groups[home])
    values = [(gain(inst, u, g), i) for i, g in enumerate(groups) if i != home]
    best = max((v for v, _ in values), default=None)
    if best is None or best <= 0:
        # eine neue Gruppe (Wert 0) ist mindestens so gut wie jede andere
        if here >= 0:
            return False
        groups[home] &= ~bit
        groups.append(bit)
    else:
        if best <= here:
            return False
        targets = [i for v, i in values if v == best]
        if tie == "zufall":
            target = targets[rng.below(len(targets))]
        else:
            target = min(targets, key=lambda i: groups[i] & -groups[i])
        groups[home] &= ~bit
        groups[target] |= bit
    if not groups[home]:
        del groups[home]
    return True


def merge_gain(inst: Instance, a: int, b: int) -> int:
    """So viele Widersprüche spart das Verschmelzen der Gruppen a und b („+“ minus „−“ dazwischen)."""
    return sum(2 * (inst.plus[u] & b).bit_count() for u in bits(a)) - a.bit_count() * b.bit_count()


def merge_once(inst: Instance, groups: list[int]) -> bool:
    """Das erste Gruppenpaar verschmelzen, bei dem sich das lohnt (Reihenfolge: kleinster Knoten)."""
    groups.sort(key=lambda g: g & -g)
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            if merge_gain(inst, groups[i], groups[j]) > 0:
                groups[i] |= groups[j]
                del groups[j]
                return True
    return False


def descend(inst: Instance, groups: list[int], rng: SplitMix64, tie: str = "kleinster") -> tuple[list[int], int]:
    """Verschieben und Verschmelzen, bis nichts mehr verbessert. Liefert (Gruppen, gelesene Paar-Urteile)."""
    n = inst.n
    groups = [g for g in groups if g]
    reads = 0
    changed = True
    while changed:
        changed = False
        order = list(range(n))
        rng.shuffle(order)
        for u in order:
            reads += n - 1
            if move_node(inst, groups, u, rng, tie):
                changed = True
        reads += n * (n - 1) // 2
        if merge_once(inst, groups):
            changed = True
    return groups, reads


def groups_cost(inst: Instance, groups: list[int]) -> int:
    return cost(inst, labels_from_groups(inst.n, groups))


def pivot_run(inst: Instance, rng: SplitMix64) -> tuple[list[int], int]:
    """Ein Zufallslauf des Pivots. Liefert (Gruppen, gelesene Paar-Urteile ohne die Kostenberechnung)."""
    order = list(range(inst.n))
    rng.shuffle(order)
    reads, open_nodes, groups = 0, inst.n, []
    for _, group, _ in run_steps(inst, order):
        reads += open_nodes - 1
        open_nodes -= group.bit_count()
        groups.append(group)
    return groups, reads


def pivot_then_descend(inst: Instance, starts: int, key: tuple, tie: str = "kleinster") -> list[int]:
    """`starts` unabhängige Pivot-Läufe, jeder einmal nachgebessert; liefert die Kosten nach dem Nachbessern.

    `key` (ganze Zahlen) benennt die Instanz, damit App und eingefrorene Messung dieselben Läufe ziehen."""
    out = []
    for i in range(starts):
        rng = SplitMix64(derive_seed(STROM_NACHBESSERN, *key, i))
        groups, _ = pivot_run(inst, rng)
        groups, _ = descend(inst, groups, rng, tie)
        out.append(groups_cost(inst, groups))
    return out


def best_of_pivot_runs(inst: Instance, runs: int, rng: SplitMix64) -> tuple[int, int]:
    """Bester von `runs` gezogenen Pivot-Läufen und die dafür gelesenen Paar-Urteile (Läufe plus Kostenberechnungen)."""
    best, reads = None, 0
    pairs = inst.n * (inst.n - 1) // 2
    for _ in range(runs):
        groups, r = pivot_run(inst, rng)
        reads += r + pairs
        value = groups_cost(inst, groups)
        best = value if best is None else min(best, value)
    return best, reads


def restarts_within(inst: Instance, budget: int, rng: SplitMix64, start_groups: int) -> tuple[int, int, int]:
    """Lokalsuche mit Neustarts aus zufälligen Einteilungen, höchstens `budget` gelesene Paar-Urteile.

    Ein Neustart zählt nur, wenn er samt Kostenberechnung ins Budget passt; der erste zählt immer.
    Liefert (beste Kosten, Zahl der gezählten Neustarts, gelesene Paar-Urteile)."""
    pairs = inst.n * (inst.n - 1) // 2
    best, count, used = None, 0, 0
    while True:
        groups = [0] * start_groups
        for v in range(inst.n):
            groups[rng.below(start_groups)] |= 1 << v
        groups, reads = descend(inst, groups, rng)
        if count and used + reads + pairs > budget:
            return best, count, used
        used += reads + pairs
        count += 1
        value = groups_cost(inst, groups)
        best = value if best is None else min(best, value)


__all__ = ["descend", "move_node", "merge_once", "merge_gain", "gain", "groups_cost", "pivot_run", "pivot_then_descend",
           "best_of_pivot_runs", "restarts_within", "one_group_cost", "TIE_RULES"]
