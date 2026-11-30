"""Löser für das Einfrieren (nur Werkzeug und Tests, nicht in der App): Ladungs-LP, Optimum und die zweiten Rechenwege.

scipy (HiGHS) steht nur in requirements-dev.txt; die App liest alle Löser-Ergebnisse aus zpv_data.json."""

from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import zpv_pivot as P   # noqa: E402
import zpv_rules as R   # noqa: E402
from zpv_rng import SplitMix64   # noqa: E402
from zpv_scenario import Instance   # noqa: E402


def charging_lp(inst: Instance) -> tuple[dict, dict]:
    """Überdeckungs-LP: min Summe x, jedes schlechte Dreieck bekommt mindestens 1. Liefert (x, y) exakt als Brüche.

    y ist die Dreieckspackung aus den Dualwerten. x wird in Brüchen auf Zulässigkeit geprüft, y auf Packung; fällt eine
    Rundung durch, wird x hochskaliert bzw. y heruntergeskaliert, sodass beide sicher zulässig sind."""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    triples = R.bad_triples(inst)
    if not triples:
        return {}, {}
    index = R.pair_index(inst.n)
    rows, cols = [], []
    for r, (a, b, c) in enumerate(triples):
        for p in ((a, b), (a, c), (b, c)):
            rows.append(r)
            cols.append(index[p])
    matrix = coo_matrix((-np.ones(len(rows)), (rows, cols)), shape=(len(triples), len(index))).tocsr()
    res = linprog(np.ones(len(index)), A_ub=matrix, b_ub=-np.ones(len(triples)), bounds=(0, None), method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    x = {}
    for p, k in index.items():
        value = Fraction(float(res.x[k])).limit_denominator(1000)
        if value > 0:
            x[p] = value
    low = min(x.get((a, b), 0) + x.get((a, c), 0) + x.get((b, c), 0) for a, b, c in triples)
    if low < 1:
        x = {p: v / low for p, v in x.items()}
    y = {}
    for t, marginal in zip(triples, res.ineqlin.marginals):
        value = Fraction(float(-marginal)).limit_denominator(1000)
        if value > 0:
            y[t] = value
    load: dict = {}
    for t, v in y.items():
        for p in combinations(t, 2):
            load[p] = load.get(p, 0) + v
    top = max(load.values(), default=0)
    if top > 1:
        y = {t: v / top for t, v in y.items()}
    if not R.check_cover(inst, x) or not R.check_packing(inst, y):
        raise RuntimeError("Ladung oder Packung nach dem Runden unzulässig")
    return x, y


def optimum_milp(inst: Instance, time_limit: float = 120.0) -> tuple[int, list[int], bool, bool]:
    """Optimum über das metrische LP (Dreiecksungleichungen), bei Bruch als ganzzahliges Programm mit mip_rel_gap = 0.

    Liefert (Kosten, Gruppennummer je Knoten, bewiesen, LP schon ganzzahlig). Die Einteilung wird nachgerechnet."""
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp
    from scipy.sparse import coo_matrix

    n = inst.n
    index = R.pair_index(n)
    pairs = list(index)
    objective = np.array([1.0 if inst.is_plus(u, v) else -1.0 for u, v in pairs])   # x = getrennt
    constant = sum(not inst.is_plus(u, v) for u, v in pairs)
    rows, cols, data, r = [], [], [], 0
    for a, b, c in combinations(range(n), 3):
        sides = (index[a, b], index[a, c], index[b, c])
        for k in range(3):
            rows += [r] * 3
            cols += list(sides)
            data += [1.0 if j == k else -1.0 for j in range(3)]
            r += 1
    matrix = coo_matrix((data, (rows, cols)), shape=(r, len(pairs))).tocsr()
    res = linprog(objective, A_ub=matrix, b_ub=np.zeros(r), bounds=(0, 1), method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    whole = bool(np.all(np.minimum(res.x, 1 - res.x) < 1e-6))
    proven = True
    if not whole:
        res = milp(objective, constraints=[LinearConstraint(matrix, -np.inf, 0)], integrality=np.ones(len(pairs)), bounds=Bounds(0, 1),
                   options={"mip_rel_gap": 0.0, "time_limit": time_limit})
        if res.x is None:
            raise RuntimeError("keine Lösung gefunden, Lösbarkeit offen: " + res.message)
        proven = res.status == 0
    labels = list(range(n))
    for (u, v), k in index.items():
        if res.x[k] < 0.5:
            old, new = labels[v], labels[u]
            labels = [new if a == old else a for a in labels]
    value = P.cost(inst, labels)
    if abs(value - (res.fun + constant)) > 1e-5:
        raise RuntimeError("die Lösung ist keine Einteilung mit dem gemeldeten Wert")
    names: dict = {}
    labels = [names.setdefault(a, len(names)) for a in labels]
    return value, labels, proven, whole


def optimum_dp(inst: Instance) -> int:
    """Zweiter Rechenweg ohne Löser: dynamische Programmierung über Teilmengen (ganze Zahlen, bis n = 16 gedacht)."""
    n = inst.n
    size = 1 << n
    weight = np.zeros(size, dtype=np.int64)   # Beitrag einer Gruppe: „−“ innen minus „+“ innen
    for v in range(n):
        low = 1 << v
        block = np.arange(low, dtype=np.int64)
        inside = np.zeros(low, dtype=np.int64)
        for u in range(v):
            inside += (block >> u & 1) * (-1 if inst.is_plus(u, v) else 1)
        weight[low:2 * low] = weight[0:low] + inside
    best = np.zeros(size, dtype=np.int64)
    for s in range(1, size):
        low = s & -s
        rest = s ^ low
        candidates = np.zeros(1, dtype=np.int64)   # alle Teilmengen von rest
        for bit in P.bits(rest):
            candidates = np.concatenate([candidates, candidates | (1 << bit)])
        best[s] = np.min(weight[candidates | low] + best[rest ^ candidates])
    return P.singles_cost(inst) + int(best[size - 1])


def optimum_cpsat(inst: Instance, seconds: float = 60.0) -> tuple[int | None, bool]:
    """Zweiter Löser (OR-Tools CP-SAT): Wahrheitswert „gleiche Gruppe“ je Paar mit Transitivität. Nur OPTIMAL zählt."""
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    same = {p: model.new_bool_var(f"s{p[0]}_{p[1]}") for p in combinations(range(inst.n), 2)}
    for a, b, c in combinations(range(inst.n), 3):
        ab, ac, bc = same[a, b], same[a, c], same[b, c]
        model.add_bool_or([ab.Not(), bc.Not(), ac])
        model.add_bool_or([ab.Not(), ac.Not(), bc])
        model.add_bool_or([ac.Not(), bc.Not(), ab])
    model.minimize(sum((1 - v) if inst.is_plus(*p) else v for p, v in same.items()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_workers = 2
    status = solver.solve(model)
    if status != cp_model.OPTIMAL:
        return None, False
    return int(round(solver.objective_value)), True


def greedy_disjoint_triples(inst: Instance, tries: int = 40, seed: int = 1, target: int | None = None) -> int:
    """Untere Schranke ohne Löser: so viele schlechte Dreiecke ohne gemeinsames Paar findet ein gieriges Sammeln.

    Jede Einteilung verletzt in jedem davon mindestens ein Paar. Mehrere zufällige Reihenfolgen, das beste Ergebnis zählt;
    mit `target` wird aufgehört, sobald so viele gefunden sind."""
    triples = R.bad_triples(inst)
    best = 0
    rng = SplitMix64(seed)
    for _ in range(tries):
        order = list(triples)
        rng.shuffle(order)
        used: set = set()
        found = 0
        for a, b, c in order:
            edges = ((a, b), (a, c), (b, c))
            if not any(e in used for e in edges):
                used.update(edges)
                found += 1
        best = max(best, found)
        if target is not None and best >= target:
            break
    return best
