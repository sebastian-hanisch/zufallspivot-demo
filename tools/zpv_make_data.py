"""Erzeugt zpv_data.json (alle eingefrorenen Messungen) und prüft sie mit --check.

Aufruf (Test-venv, aus dem Demo-Ordner):
    python tools/zpv_make_data.py                    alle Abschnitte neu rechnen und schreiben
    python tools/zpv_make_data.py --section planted  nur einen Abschnitt neu rechnen
    python tools/zpv_make_data.py --check [--section NAME]
                                                     neu rechnen und mit der Datei vergleichen (Gleitkomma als Band)

Abschnitte: katalog (n = 16), gross (n = 40), aufwand (Lokalsuche gegen besten von 100), stoerung, gepflanzt.
Die LP-Ladungen sind löserabhängig: --check löst die gespeicherten Ladungen x (und bei n = 16 die Packungen y) nicht neu,
sondern rechnet mit ihnen weiter und prüft ihre Zulässigkeit in Brüchen. Die Werte nach dem Umnummerieren (lp_nummerierung)
rechnet es mit neu gelösten LPs; eine Abweichung dort kann auch von einer anderen Löserversion kommen. Optima werden neu gelöst,
Einteilungen und Beweise dabei neu gebildet und geprüft, aber nicht mit den gespeicherten verglichen; die gespeicherten
Einteilungen und Packungsbeweise prüft tests/test_data.py."""

import argparse
import json
import sys
import time
from fractions import Fraction
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import zpv_constants as C   # noqa: E402
import zpv_data as D        # noqa: E402
import zpv_pivot as P       # noqa: E402
import zpv_rules as R       # noqa: E402
import zpv_search as Q      # noqa: E402
import zpv_solvers as L     # noqa: E402
from zpv_rng import SplitMix64   # noqa: E402
from zpv_scenario import STROM_NACHBESSERN, derive_seed, disturbed, relabel   # noqa: E402

STAND = "2026-11-30"
DATA_FILE = ROOT / "zpv_data.json"
SECTIONS = ("katalog", "gross", "aufwand", "stoerung", "gepflanzt")
LP_RENUMBERINGS = 8
EFFORT_START_GROUPS = 8
BIG_REFERENCE_DESCENTS = 100


def labels_text(labels) -> str:
    return "".join(D.LABEL_CHARS[a] for a in labels)


def rule_values(inst, name, x=None):
    if name in ("asc", "desc"):
        rule = R.degree_rule(inst, name == "asc")
    elif name == "greedy":
        rule = R.greedy_rule(inst)
    elif name == "lp":
        rule = R.lp_rule(inst, x)
    else:
        rule = R.condexp_rule(inst)
    dist, _ = P.distribution(inst, rule)
    return [P.mean(dist), min(dist), max(dist)]


def random_values(inst):
    dist, states = P.distribution(inst)
    return {"mean": P.mean(dist), "min": min(dist), "max": max(dist), "median": P.median(dist), "b10": P.expected_min(dist, 10),
            "b100": P.expected_min(dist, 100), "states": states}, dist


def second_proof(inst, value):
    """Untere Schranke ohne Wiederholung des ersten Lösers: disjunkte Dreiecke, Dreieckspackung oder CP-SAT."""
    if L.greedy_disjoint_triples(inst) >= value:
        return {"art": "dreiecke"}
    _, y = L.charging_lp(inst)
    if sum(y.values(), Fraction(0)) > value - 1:
        return {"art": "packung", "y": D.encode_packing(y)}
    other, proven = L.optimum_cpsat(inst, 60.0)
    if proven:
        assert other == value, ("CP-SAT widerspricht", other, value)
        return {"art": "cpsat"}
    return {"art": None}


def optimum_record(inst, proof=True):
    value, labels, proven, whole = L.optimum_milp(inst)
    assert P.cost(inst, labels) == value
    record = {"opt": value, "labels": labels_text(labels), "bewiesen_milp": proven, "lp_ganzzahlig": whole}
    if proof:
        record["zweit"] = second_proof(inst, value)
    return record


def section_katalog(old=None, check=False):
    out = {}
    for family in ("p30", "p50", "p70", "planted"):
        rows = []
        for seed in range(C.CATALOG_SIZE):
            inst = D.catalog_instance(family, C.N_CATALOG, seed)
            row = optimum_record(inst, proof=False)
            dp = L.optimum_dp(inst)
            assert dp == row["opt"], ("DP widerspricht", family, seed, dp, row["opt"])
            row["zweit"] = {"art": "dp"}
            if check:
                x = D.decode_cover(C.N_CATALOG, old[family][seed]["x"])
                y = D.decode_packing(old[family][seed]["y"])
            else:
                x, y = L.charging_lp(inst)
            assert R.check_cover(inst, x) and R.check_packing(inst, y)
            total_x, total_y = sum(x.values(), Fraction(0)), sum(y.values(), Fraction(0))
            assert total_y <= total_x and total_x - total_y < Fraction(1, 100), ("LP nicht optimal belegt", family, seed, total_x, total_y)
            assert total_y <= row["opt"]
            row["x"] = D.encode_cover(C.N_CATALOG, x)
            row["y"] = D.encode_packing(y)
            rand, _ = random_values(inst)
            row["random"] = rand
            for name in C.RULE_KEYS:
                row[name] = rule_values(inst, name, x)
            assert row["lp"][2] <= 3 * float(total_x) + 1e-9, "Zusage 3·Σx verletzt"
            assert row["cond"][2] <= rand["mean"] + 1e-9, "bedingte Erwartung über dem Mittel"
            key = D.ls_key(family, C.N_CATALOG, seed)
            row["ls"] = Q.pivot_then_descend(inst, C.LS_STARTS, key)
            row["ls_zufall"] = Q.pivot_then_descend(inst, C.LS_STARTS, key, tie="zufall")
            row["one"] = P.one_group_cost(inst)
            row["singles"] = P.singles_cost(inst)
            # auch bei --check neu gerechnet (jede Umnummerierung löst ihr LP neu)
            values = [row["lp"][0]]
            for i in range(LP_RENUMBERINGS):
                perm = list(range(C.N_CATALOG))
                SplitMix64(derive_seed(90, seed, i, len(family), ord(family[1]))).shuffle(perm)
                other = relabel(inst, perm)
                other_x, _ = L.charging_lp(other)
                values.append(rule_values(other, "lp", other_x)[0])
            row["lp_nummerierung"] = {"min": min(values), "max": max(values),
                                      "geaendert": sum(abs(v - values[0]) > 1e-9 for v in values[1:])}
            rows.append(row)
        out[family] = rows
        print("katalog", family, "fertig", flush=True)
    return out


def cheapest_pivot_groups(inst):
    """Die Gruppen der billigsten aller Pivotfolgen (Minimum über dieselben Restmengen wie die Verteilung)."""
    memo = {0: (0, None)}

    def walk(rest):
        if rest not in memo:
            options = []
            for u in P.bits(rest):
                group, errors = P.step(inst, rest, u)
                options.append((errors + walk(rest & ~group)[0], u, group))
            value, _, group = min(options)
            memo[rest] = (value, group)
        return memo[rest]

    rest = (1 << inst.n) - 1
    walk(rest)
    groups = []
    while rest:
        group = memo[rest][1]
        groups.append(group)
        rest &= ~group
    return groups


def section_gross(old=None, check=False):
    out = {}
    for family in ("p30", "p50", "p70", "planted"):
        rows = []
        for seed in range(C.CATALOG_SIZE):
            inst = D.catalog_instance(family, C.N_BIG, seed)
            if check:
                x = D.decode_cover(C.N_BIG, old[family][seed]["x"])
            else:
                x, y = L.charging_lp(inst)
                assert abs(sum(x.values()) - sum(y.values())) < Fraction(1, 2)
            assert R.check_cover(inst, x)
            rand, dist = random_values(inst)
            row = {"x": D.encode_cover(C.N_BIG, x), "random": rand}
            for name in C.RULE_KEYS:
                row[name] = rule_values(inst, name, x)
            assert row["lp"][2] <= 3 * float(sum(x.values())) + 1e-9
            assert row["cond"][2] <= rand["mean"] + 1e-9
            key = D.ls_key(family, C.N_BIG, seed)
            row["ls"] = Q.pivot_then_descend(inst, C.LS_STARTS, key)
            row["one"] = P.one_group_cost(inst)
            row["singles"] = P.singles_cost(inst)
            if family == "planted":
                record = optimum_record(inst)
                row["bezug"], row["bezug_art"], row["bezug_labels"] = record["opt"], "optimum", record["labels"]
                row["zweit"] = record["zweit"]
                assert record["bewiesen_milp"]
            else:
                best, best_groups = None, None
                for i in range(BIG_REFERENCE_DESCENTS):
                    rng = SplitMix64(derive_seed(91, *key, i))
                    groups = [0] * EFFORT_START_GROUPS
                    for v in range(C.N_BIG):
                        groups[rng.below(EFFORT_START_GROUPS)] |= 1 << v
                    groups, _ = Q.descend(inst, groups, rng)
                    value = Q.groups_cost(inst, groups)
                    if best is None or value < best:
                        best, best_groups = value, groups
                # auch die billigste aller Pivotfolgen (samt Nachbessern) zählt mit: so liegt keine Pivot-Zeile unter dem Bezug
                folge = cheapest_pivot_groups(inst)
                assert Q.groups_cost(inst, folge) == rand["min"]
                nachgebessert, _ = Q.descend(inst, folge, SplitMix64(derive_seed(93, *key)))
                if Q.groups_cost(inst, nachgebessert) < best:
                    best, best_groups = Q.groups_cost(inst, nachgebessert), nachgebessert
                # ebenso die Starts von „Pivot + einmal Nachbessern“ (dieselben Läufe wie in row["ls"])
                for i in range(C.LS_STARTS):
                    rng = SplitMix64(derive_seed(STROM_NACHBESSERN, *key, i))
                    groups, _ = Q.pivot_run(inst, rng)
                    groups, _ = Q.descend(inst, groups, rng)
                    if Q.groups_cost(inst, groups) < best:
                        best, best_groups = Q.groups_cost(inst, groups), groups
                labels = P.labels_from_groups(C.N_BIG, best_groups)
                if row["one"] < best:
                    best, labels = row["one"], [0] * C.N_BIG
                assert best <= min([rand["min"], min(row["ls"])] + [row[name][1] for name in C.RULE_KEYS])
                assert P.cost(inst, labels) == best
                row["bezug"], row["bezug_art"], row["bezug_labels"] = best, "beste gefundene", labels_text(labels)
            rows.append(row)
        out[family] = rows
        print("gross", family, "fertig", flush=True)
    return out


def section_aufwand(old=None, check=False):
    """Gleiche gezählte Arbeit: 100 gezogene Pivot-Läufe samt Kostenberechnung gegen Lokalsuche mit Neustarts."""
    rows = []
    for family in ("p30", "p50", "p70"):
        for seed in range(C.CATALOG_SIZE):
            inst = D.catalog_instance(family, C.N_BIG, seed)
            rng = SplitMix64(derive_seed(STROM_NACHBESSERN, 92, C.PLUS_PERCENT[family], seed))
            best, reads = Q.best_of_pivot_runs(inst, 100, rng)
            dist, _ = P.distribution(inst)
            ls_best, restarts, ls_reads = Q.restarts_within(inst, reads, rng, EFFORT_START_GROUPS)
            assert ls_reads <= reads or restarts == 1
            rows.append({"family": family, "seed": seed, "best100_gezogen": best, "best100_mittel": P.expected_min(dist, 100),
                         "budget": reads, "ls": ls_best, "neustarts": restarts, "ls_gelesen": ls_reads, "one": P.one_group_cost(inst)})
        print("aufwand", family, "fertig", flush=True)
    return rows


def disturbed_row(kind, eps, seed):
    inst, flips = disturbed(C.N_PAIR, C.M_MAX, kind, eps, seed)
    record = optimum_record(inst)
    dist, _ = P.distribution(inst)
    opt = record["opt"]
    assert min(dist) >= opt
    return {**record, "umgedreht": len(flips), "frei": P.free_nodes(inst), "one": P.one_group_cost(inst), "mean": P.mean(dist),
            "b100": P.expected_min(dist, 100), "popt": P.prob_of(dist, opt), "min": min(dist)}


def section_stoerung(old=None, check=False):
    out = {}
    for kind in C.KINDS:
        for eps in C.EPS_OPTIONS:
            out[D.cell_key(kind, eps)] = [disturbed_row(kind, eps, seed) for seed in range(C.CLOUD_SIZE)]
            print("stoerung", kind, eps, "fertig", flush=True)
    return out


def planted_row(groups, flips, seed):
    inst = D.planted_instance(groups, flips, seed)
    record = optimum_record(inst)
    rand, dist = random_values(inst)
    opt = record["opt"]
    assert min(dist) >= opt
    key = D.ls_key_planted(groups, flips, seed)
    return {**record, "random": rand, "popt": P.prob_of(dist, opt), "one": P.one_group_cost(inst), "singles": P.singles_cost(inst),
            "ls": Q.pivot_then_descend(inst, C.LS_STARTS, key), "ls_zufall": Q.pivot_then_descend(inst, C.LS_STARTS, key, tie="zufall")}


def section_gepflanzt(old=None, check=False):
    out = {}
    for groups in C.GROUP_OPTIONS:
        for flips in C.FLIP_OPTIONS:
            out[D.planted_key(groups, flips)] = [planted_row(groups, flips, seed) for seed in range(C.CATALOG_SIZE)]
            print("gepflanzt", groups, flips, "fertig", flush=True)
    return out


BUILDERS = {"katalog": section_katalog, "gross": section_gross, "aufwand": section_aufwand, "stoerung": section_stoerung,
            "gepflanzt": section_gepflanzt}


def compare(old, new, path, problems):
    """Rekursiv: Gleitkomma als Band, alles andere exakt."""
    if isinstance(new, float) or isinstance(old, float):
        if abs(old - new) > 1e-9 * max(1.0, abs(old)):
            problems.append(f"{path}: {old} gegen {new}")
    elif isinstance(new, dict):
        if set(old) != set(new):
            problems.append(f"{path}: Schlüssel {sorted(set(old) ^ set(new))}")
        for k in set(old) & set(new):
            # Einteilungen und Packungen sind nicht eindeutig; sie werden beim Rechnen selbst nachgeprüft
            if k not in ("labels", "bezug_labels", "y", "zweit"):
                compare(old[k], new[k], f"{path}.{k}", problems)
    elif isinstance(new, list):
        if len(old) != len(new):
            problems.append(f"{path}: Länge {len(old)} gegen {len(new)}")
        for i, (a, b) in enumerate(zip(old, new)):
            compare(a, b, f"{path}[{i}]", problems)
    elif old != new:
        problems.append(f"{path}: {old!r} gegen {new!r}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--section", choices=SECTIONS, action="append")
    args = parser.parse_args()
    sections = args.section or list(SECTIONS)
    data = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {}
    problems: list = []
    for name in sections:
        start = time.time()
        built = json.loads(json.dumps(BUILDERS[name](old=data.get(name), check=args.check)))
        if args.check:
            compare(data[name], built, name, problems)
        else:
            data[name] = built
            data["stand"] = STAND
            data["quelle"] = "tools/zpv_make_data.py"
            DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
        print(f"{name}: {time.time() - start:.0f} s", flush=True)
    if args.check:
        print("\n".join(problems[:40]) if problems else "OK: neu gerechnet, keine Abweichung")
        print(f"GESAMT: {len(problems)} Abweichungen")
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
