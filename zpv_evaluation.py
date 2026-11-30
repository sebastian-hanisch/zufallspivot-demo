"""Kennzahlen der vier Ansichten und ihre Verdikte als reine Funktionen (Art, Text); die App ruft st.<Art>(Text)."""

from dataclasses import dataclass
from fractions import Fraction
from statistics import mean as average
from statistics import stdev

import zpv_constants as C
import zpv_data as D
import zpv_pivot as P
import zpv_rules as R
import zpv_search as Q
from zpv_format import num, share_text
from zpv_rng import SplitMix64
from zpv_scenario import Instance, disturbed, single_flip

EQ = C.EQUAL


# --- Hauptansicht: Paarfamilie ----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Run:
    """Ein gezogener Lauf: je Schritt (Pivot, Gruppe, neue Widersprüche)."""
    steps: tuple
    cost: int
    merged_cost: int      # nach dem Verschmelzen, so lange sich eines lohnt
    improved_cost: int    # nach dem ganzen Nachbessern (Verschieben und Verschmelzen)
    improved_groups: tuple


@dataclass(frozen=True)
class Main:
    m: int
    k: int
    seed: int
    inst: Instance
    opt: int
    dist: dict
    states: int
    mean: float
    share_opt: float
    best_k: float
    runs_needed: int | None
    run: Run


def sampled_run(inst: Instance, seed: int) -> Run:
    """Der Lauf zum Zufalls-Seed: eine zufällige Reihenfolge aller Knoten; vergebene werden übersprungen."""
    rng = SplitMix64(seed)
    order = list(range(inst.n))
    rng.shuffle(order)
    steps = tuple(P.run_steps(inst, order))
    groups = [g for _, g, _ in steps]
    assert P.check_partition(inst, groups)
    total = sum(e for _, _, e in steps)
    merged = list(groups)
    while Q.merge_once(inst, merged):
        pass
    improved, _ = Q.descend(inst, list(groups), SplitMix64(seed + 1))
    assert P.check_partition(inst, merged) and P.check_partition(inst, improved)
    return Run(steps, total, Q.groups_cost(inst, merged), Q.groups_cost(inst, improved), tuple(improved))


def runs_needed(m: int, n: int = C.N_PAIR, target: Fraction = Fraction(19, 20)) -> int | None:
    """Läufe, bis mit mindestens `target` ein optimaler dabei ist; None, wenn kein Lauf optimal ist (m' = n/2)."""
    bad = Fraction(2 * m, n)
    if bad >= 1:
        return None
    prob, k = Fraction(1), 0
    while prob > 1 - target:
        prob, k = prob * bad, k + 1
    return k


def analyse_main(m: int, k: int, seed: int) -> Main:
    inst = D.pair_instance(m)
    dist, states = P.distribution(inst)
    opt = m   # Dreieckspackung: jedes störende Paar braucht mindestens einen Widerspruch; „eine Gruppe“ erreicht das
    return Main(m, k, seed, inst, opt, dist, states, P.mean(dist), P.prob_of(dist, opt), P.expected_min(dist, k),
                runs_needed(m), sampled_run(inst, seed))


def best_curve(dist: dict, opt: int, k_max: int = C.CURVE_K_MAX) -> list[float]:
    return [P.expected_min(dist, k) / opt for k in range(1, k_max + 1)]


def verdict_main(m: int, k: int, opt: int, dist: dict, share_opt: float, best_k: float, needed: int | None) -> tuple[str, str]:
    mean_ratio = P.mean(dist) / opt
    if len(dist) == 1:
        return "warning", (f"**Wiederholen bringt nichts:** Jeder Lauf kostet {num(mean_ratio, 2, True)}-mal so viel wie nötig, in jeder Pivotfolge. "
                           "Ein Verschmelzen danach liefert das Optimum.")
    worst = max(dist) / opt
    if k == 1:
        text = (f"**Mit {share_text(share_opt)} ist Ihr Lauf optimal, sonst kostet er das {num(worst, 2, True)}-Fache.** "
                f"Der Mittelwert {num(mean_ratio, 2, True)} (als Vielfaches des Optimums) kommt als Laufkosten nicht vor.")
        if worst > 3:
            return "warning", text + " Die 3 ist eine Zusage über den Mittelwert, keine Grenze je Lauf."
        return "info", text
    ratio = best_k / opt
    if ratio <= C.REPEAT_ENOUGH + EQ:
        where = ("liegt im Mittel weniger als 0,05 % über dem Optimum" if ratio < 1.0005
                 else f"liegt im Mittel beim {num(ratio, 3)}-Fachen des Optimums")
        return "success", f"**Wiederholen reicht:** Der beste von k = {k} {where}."
    if needed is not None and k < needed:
        return "info", (f"**Wiederholen hilft teilweise:** Der beste von k = {k} liegt im Mittel beim {num(ratio, 2)}-Fachen des Optimums. "
                        f"Für 95 % Trefferchance braucht es {needed} Läufe.")
    hit = 1 - (1 - share_opt) ** k
    return "info", (f"Mit Ihren k = {k} Läufen ist die Trefferchance schon {share_text(hit)}; teure Fehlschläge heben den Mittelwert des "
                    f"besten von {k} auf das {num(ratio, 2)}-Fache des Optimums.")


def verdict_run(seed: int, run_cost: int, opt: int, merged_cost: int, single_valued: bool) -> tuple[str, str]:
    if run_cost == opt:
        return "success", f"Dieser Lauf (Zufalls-Seed {seed}) war optimal: {run_cost} Widersprüche."
    repaired = "macht ihn optimal" if merged_cost == opt else "senkt ihn"
    if single_valued:
        return "info", (f"Dieser Lauf (Zufalls-Seed {seed}) kostet wie jeder andere {run_cost} Widersprüche; ein Verschmelzen {repaired} "
                        f"({merged_cost}).")
    return "info", (f"Dieser Lauf (Zufalls-Seed {seed}) war der teure: {run_cost} Widersprüche. Ein Verschmelzen {repaired} ({merged_cost}).")


# --- Experiment 2: andere Reihenfolge ----------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Order:
    family: str
    seed: int
    n: int
    inst: Instance
    opt: int
    rows: dict            # Zeile -> (Mittel, billigster, teuerster Gleichstandsweg) in Widersprüchen
    random_range: tuple   # kleinste und größte Kosten des Zufalls-Pivot
    ls: tuple             # Kosten der Starts von Pivot + einmal Nachbessern
    lp_range: tuple | None   # kleinster und größter Wert der LP-Regel über Umnummerierungen mit neu gelöstem LP
    states: int


def analyse_order(family: str, seed: int, m: int) -> Order:
    """Alle Regeln auf einer Instanz live; Optimum und LP-Ladung kommen aus den eingefrorenen Daten (Paarfamilie: von Hand)."""
    if family == "pair":
        inst, opt, x, lp_range = D.pair_instance(m), m, D.pair_cover(m), None
        key = D.ls_key_pair(m)
    else:
        stored = D.load()["katalog"][family][seed]
        inst = D.catalog_instance(family, C.N_CATALOG, seed)
        opt, x = stored["opt"], D.decode_cover(C.N_CATALOG, stored["x"])
        lp_range = (stored["lp_nummerierung"]["min"], stored["lp_nummerierung"]["max"])
        key = D.ls_key(family, C.N_CATALOG, seed)
    assert R.check_cover(inst, x), "die Ladung ist nicht zulässig"
    dist, states = P.distribution(inst)
    rows = {"random": (P.mean(dist),) * 3, "best100": (P.expected_min(dist, 100),) * 3}
    table = R.expected_cost_table(inst)
    rules = {"asc": R.degree_rule(inst, True), "desc": R.degree_rule(inst, False), "greedy": R.greedy_rule(inst),
             "lp": R.lp_rule(inst, x), "cond": R.condexp_rule(inst, table)}
    for name, rule in rules.items():
        rule_dist, _ = P.distribution(inst, rule)
        rows[name] = (P.mean(rule_dist), min(rule_dist), max(rule_dist))
    ls = tuple(Q.pivot_then_descend(inst, C.LS_STARTS, key))
    rows["ls"] = (average(ls), min(ls), max(ls))
    rows["one"] = (P.one_group_cost(inst),) * 3
    rows["singles"] = (P.singles_cost(inst),) * 3
    return Order(family, seed, inst.n, inst, opt, rows, (min(dist), max(dist)), ls, lp_range, states)


def side(value: float, reference: float) -> str:
    if value < reference - EQ:
        return "below"
    if value > reference + EQ:
        return "above"
    return "equal"


def side_depends_on_ties(span: tuple, reference: float) -> bool:
    """Liegt je nach Wahl unter gleich guten Pivots eine andere Seite des Bezugs vor?"""
    return not (side(span[1], reference) == side(span[2], reference) == side(span[0], reference))


NAMES = {"asc": "Grad aufsteigend", "desc": "Grad absteigend"}


def verdict_order(rows: dict, random_range: tuple, family: str) -> tuple[str, str]:
    """Hauptzeile von Experiment 2. „gleich“ heißt: Unterschied höchstens 1e-9 Widersprüche."""
    pivot = [rows[key][0] for key in C.PIVOT_ROWS]
    if max(pivot) - min(pivot) <= EQ:
        if random_range[0] == random_range[1]:
            return "warning", "**Keine Reihenfolge hilft:** Jede Pivotfolge kostet hier gleich viel, und alle gezeigten Pivot-Zeilen stimmen überein."
        return "info", "**Alle gezeigten Pivot-Regeln kosten hier gleich viel.** Andere Pivotfolgen kosten mehr oder weniger."
    reference = rows["random"][0]
    asc, desc = side(rows["asc"][0], reference), side(rows["desc"][0], reference)
    if {asc, desc} == {"below", "above"}:
        winner = "asc" if asc == "below" else "desc"
        loser = "desc" if winner == "asc" else "asc"
        kind, text = "info", f"**Hier schlägt „{NAMES[winner]}“ den Zufall, und „{NAMES[loser]}“ verliert** (gegen das Zufallsmittel)."
        if family in C.PLUS_PERCENT:
            text += " Bei anderer Dichte kann es umgekehrt sein (Tabelle unten)."
    elif asc == desc == "below":
        kind, text = "success", "**Beide Gradregeln liegen hier unter dem Zufallsmittel.**"
    elif asc == desc == "above":
        kind, text = "warning", "**Beide Gradregeln verlieren hier gegen den Zufall.**"
    else:
        words = {"below": "liegt unter dem Zufallsmittel", "above": "liegt über dem Zufallsmittel"}
        if asc == desc == "equal":
            kind, text = "info", "**Beide Gradregeln ändern hier gegenüber dem Zufallsmittel nichts.**"
        else:
            same, other = ("asc", "desc") if asc == "equal" else ("desc", "asc")
            kind, text = "info", (f"**„{NAMES[same]}“ ändert hier gegenüber dem Zufallsmittel nichts;** "
                                  f"„{NAMES[other]}“ {words[asc if other == 'asc' else desc]}.")
    dependent = [f"„{NAMES[key]}“" for key in ("asc", "desc") if side_depends_on_ties(rows[key], reference)]
    if dependent:
        text += (f" Bei {' und '.join(dependent)} hängt die Seite an der Wahl unter gleich guten Pivots; verglichen ist das Mittel über alle "
                 "Gleichstände.")
    return kind, text


def _compare_word(lp: float, other: float) -> str:
    return {"below": "vor", "equal": "gleichauf mit", "above": "hinter"}[side(lp, other)]


def _ties_can_flip(lp: tuple, other: tuple) -> bool:
    """Kann eine andere Wahl unter gleich guten Pivots den Vergleich ändern?"""
    word = _compare_word(lp[0], other[0])
    if word == "vor":
        return not lp[2] < other[1] - EQ
    if word == "hinter":
        return not lp[1] > other[2] + EQ
    return not (lp[2] - lp[1] <= EQ and other[2] - other[1] <= EQ)


def _lp_suffix(lp: tuple, other: tuple, lp_range: tuple | None) -> str:
    text = ""
    if _ties_can_flip(lp, other):
        text += " Je nach Wahl unter gleich guten Pivots kann sich das ändern; verglichen sind die Mittel über alle Gleichstände."
    if lp_range is not None and _compare_word(lp_range[0], other[0]) != _compare_word(lp_range[1], other[0]):
        text += " Mit einer anderen LP-Lösung (nach Umnummerieren neu gelöst) fällt dieser Vergleich anders aus."
    return text


def verdict_lp_greedy(rows: dict, lp_range: tuple | None) -> tuple[str, str]:
    word = _compare_word(rows["lp"][0], rows["greedy"][0])
    return "info", (f"Die Regel mit LP-Schranke liegt hier **{word}** der Gierregel ohne bekannte Zusage."
                    + _lp_suffix(rows["lp"], rows["greedy"], lp_range))


def verdict_lp_repeat(rows: dict, lp_range: tuple | None) -> tuple[str, str]:
    word = _compare_word(rows["lp"][0], rows["best100"][0])
    return "info", (f"Die Regel mit LP-Schranke liegt hier **{word}** dem besten von 100 Zufallsläufen (im Mittel)."
                    + _lp_suffix(rows["lp"], rows["best100"], lp_range))


def verdict_repair(rows: dict, costs: tuple, family: str) -> tuple[str, str]:
    """Die Pivot-Zeilen sind exakte Werte, die Zeile des Nachbesserns ist das Mittel der Starts `costs`.

    Auf der Paarfamilie endet jeder nachgebesserte Pivot-Lauf im Optimum (Test über alle ersten Pivots), dort ist der Vergleich
    exakt. Sonst gilt er für diese Starts; liegt das Mittel höchstens zwei Standardfehler vom besten Wert, sagt das Verdikt, dass
    die Starts den Vergleich der Erwartungswerte nicht entscheiden."""
    best = min(rows[key][0] for key in C.PIVOT_ROWS)
    value, error = _mean_se(list(costs))
    where = side(value, best)
    text = {"below": "unter allen gezeigten Pivot-Zeilen", "equal": "gleichauf mit der besten gezeigten Pivot-Zeile",
            "above": "nicht vorn: Mindestens eine Pivot-Zeile ist billiger"}[where]
    if family == "pair":
        return "info", f"Pivot + einmal Nachbessern erreicht auf dieser Familie nach jedem Pivot-Lauf das Optimum und liegt damit {text}."
    out = (f"In diesen {len(costs)} Starts liegt Pivot + einmal Nachbessern im Mittel {text} "
           f"({num(value, 2, True)} Widersprüche; billigste Pivot-Zeile {num(best, 2, True)}).")
    if abs(value - best) <= 2 * error + EQ:
        out += (f" Der Abstand ist höchstens zwei Standardfehler: Wie die Erwartungswerte liegen, entscheiden {len(costs)} Starts "
                "nicht.")
    return "info", out


TRIVIAL_NAMES = {"one": "„Alle in eine Gruppe“", "singles": "„Alle einzeln“"}


def verdict_trivial(rows: dict, opt: int) -> tuple[str, str] | None:
    """Die billigere triviale Lösung, vier Stufen in fester Reihenfolge; die vierte gibt keine Zeile."""
    key = "one" if rows["one"][0] <= rows["singles"][0] else "singles"
    value = rows[key][0]
    best_pivot = min(rows[name][0] for name in C.PIVOT_ROWS)
    name = TRIVIAL_NAMES[key]
    if abs(value - opt) <= EQ:
        extra = " und ist billiger als jede gezeigte Pivot-Zeile" if value < best_pivot - EQ else ""
        return "warning", f"{name} erreicht hier das Optimum{extra}."
    if value < best_pivot - EQ:
        return "warning", f"{name} ist hier billiger als jede gezeigte Pivot-Zeile."
    if value < rows["random"][0] - EQ:
        return "info", f"{name} ist hier billiger als der mittlere Pivot-Lauf."
    return None


def cell_table(n: int) -> dict:
    """Eingefrorene Zellentabelle: je Familie das Mittel über die 30 Instanzen des Verhältnisses zum Bezug.

    Bezug bei n = 16 das Optimum, bei n = 40 mit Zufallsurteilen die beste gefundene Einteilung (die wahren Verhältnisse sind
    dann mindestens so groß), bei den gepflanzten Instanzen mit n = 40 das Optimum."""
    data = D.load()["katalog" if n == C.N_CATALOG else "gross"]
    out = {}
    for family, instances in data.items():
        ratios = {key: [] for key in C.TABLE_ROWS}
        for row in instances:
            reference = row["opt"] if n == C.N_CATALOG else row["bezug"]
            values = {"random": row["random"]["mean"], "best100": row["random"]["b100"], "ls": average(row["ls"]),
                      "one": row["one"], "singles": row["singles"], **{key: row[key][0] for key in C.RULE_KEYS}}
            for key in C.TABLE_ROWS:
                ratios[key].append(values[key] / reference)
        out[family] = {key: average(v) for key, v in ratios.items()}
    return out


def renumbering_summary() -> dict:
    """Wie oft ändert sich die LP-Regel beim Umnummerieren (Katalog, n = 16), und um wie viel höchstens (mal OPT)?"""
    rows = [row for family in D.load()["katalog"].values() for row in family]
    spread = [(r["lp_nummerierung"]["max"] - r["lp_nummerierung"]["min"]) / r["opt"] for r in rows]
    return {"instanzen": len(rows), "geaendert": sum(s > 1e-9 for s in spread), "groesste": max(spread)}


# --- Experiment 3: Störung ----------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Disturbed:
    inst: Instance
    flips: int
    opt: int
    dist: dict
    mean: float
    best100: float
    share_opt: float
    free: int
    one: int


def analyse_disturbed(kind: str, eps: float, seed: int) -> Disturbed:
    inst, flipped = disturbed(C.N_PAIR, C.M_MAX, kind, eps, seed)
    stored = D.load()["stoerung"][D.cell_key(kind, eps)][seed]
    opt = stored["opt"]
    assert P.cost(inst, D.labels_from_text(stored["labels"])) == opt, "die gespeicherte Einteilung passt nicht zur Instanz"
    dist, _ = P.distribution(inst)
    return Disturbed(inst, len(flipped), opt, dist, P.mean(dist), P.expected_min(dist, 100), P.prob_of(dist, opt), P.free_nodes(inst),
                     P.one_group_cost(inst))


def analyse_single(case: str) -> Disturbed:
    """Genau ein umgedrehtes Paar. Das Optimum ist in beiden Fällen „alle in eine Gruppe“ (Beweis: disjunkte schlechte Dreiecke)."""
    inst, _ = single_flip(C.N_PAIR, C.M_MAX, case)
    dist, _ = P.distribution(inst)
    opt = P.one_group_cost(inst)
    return Disturbed(inst, 1, opt, dist, P.mean(dist), P.expected_min(dist, 100), P.prob_of(dist, opt), P.free_nodes(inst), opt)


def is_lucky(free: int, one: int, opt: int) -> bool:
    """Glückspivot: ein Knoten ohne „−“, und „alle in eine Gruppe“ (wohin er führt) ist optimal."""
    return free > 0 and one == opt


def verdict_disturbed(flips: int, opt: int, mean: float, best100: float, share_opt: float, free: int, one: int) -> tuple[str, str]:
    if flips == 0:
        return "info", "**Unverändert:** Mit diesem Zufalls-Seed ist kein Urteil gekippt; das ist die Ausgangsfamilie mit zehn störenden Paaren."
    if opt == 0:
        return "info", "Die gekippten Urteile ergeben eine widerspruchsfreie Eingabe (Optimum 0); Verhältnisse werden nicht gebildet."
    one_text = ("„Alle in eine Gruppe“ ist hier optimal." if one == opt
                else f"„Alle in eine Gruppe“ ist hier nicht optimal ({num(one / opt, 2)}-faches Optimum).")
    if is_lucky(free, one, opt):
        return "success", (f"**Glückspivot:** Je Lauf ist das Ergebnis mit {share_text(share_opt)} optimal; der beste von 100 liegt im Mittel "
                           f"beim {num(best100 / opt, 3)}-Fachen des Optimums. {one_text}")
    extra = " Ein Knoten ohne „−“ liefert „alle in eine Gruppe“." if free > 0 else ""
    if best100 <= C.LUCKY_TOL * opt + EQ:
        return "success", ("**Auch ohne Glückspivot kommt Wiederholen hier ans Optimum:** Der beste von 100 liegt im Mittel höchstens 0,1 % "
                           f"darüber.{extra} {one_text}")
    if mean - best100 >= C.GAIN_MIN * opt - EQ:
        return "info", (f"**Wiederholen gewinnt:** vom {num(mean / opt, 2)}-Fachen (ein Lauf, Mittel) auf das {num(best100 / opt, 2)}-Fache des "
                        f"Optimums (bester von 100, im Mittel). Im Mittel erreicht er das Optimum nicht.{extra} {one_text}")
    return "warning", (f"**Wiederholen bringt hier weniger als 0,05 · OPT:** Erwartungswert {num(mean / opt, 3)}, bester von 100 im Mittel "
                       f"{num(best100 / opt, 3)} (als Vielfaches des Optimums).{extra} {one_text}")


def _mean_se(values: list) -> tuple:
    if not values:
        return None, None
    return average(values), (stdev(values) / len(values) ** 0.5 if len(values) > 1 else 0.0)


def cloud_summary(kind: str, eps: float) -> dict:
    """Eine eingefrorene Zelle: 200 Instanzen, je Instanz die Verteilung exakt. Verhältnisse zum Optimum."""
    rows = D.load()["stoerung"][D.cell_key(kind, eps)]
    assert all(r["opt"] > 0 for r in rows)
    lucky = [is_lucky(r["frei"], r["one"], r["opt"]) for r in rows]
    e = [r["mean"] / r["opt"] for r in rows]
    b = [r["b100"] / r["opt"] for r in rows]
    mean_e, se_e = _mean_se(e)
    mean_b, se_b = _mean_se(b)
    return {"points": list(zip(e, b, lucky)), "n": len(rows), "mean": mean_e, "mean_se": se_e, "b100": mean_b, "b100_se": se_b,
            "b100_median": sorted(b)[len(b) // 2 - 1] / 2 + sorted(b)[len(b) // 2] / 2, "lucky": sum(lucky),
            "free": sum(r["frei"] > 0 for r in rows),
            "b100_lucky": _mean_se([v for v, flag in zip(b, lucky) if flag])[0],
            "b100_other": _mean_se([v for v, flag in zip(b, lucky) if not flag])[0],
            "one_optimal": sum(r["one"] == r["opt"] for r in rows), "unchanged": sum(r["umgedreht"] == 0 for r in rows),
            "proven": sum(r["bewiesen_milp"] and r["zweit"]["art"] is not None for r in rows)}


def default_disturbed_seed(kind: str = C.DEFAULT_KIND, eps: float = C.DEFAULT_EPS) -> int:
    """Auswahlregel: der kleinste Zufalls-Seed ab 1, bei dem mindestens ein Urteil gekippt ist."""
    for seed in range(1, C.CLOUD_SIZE):
        if disturbed(C.N_PAIR, C.M_MAX, kind, eps, seed)[1]:
            return seed
    return 1


# --- Experiment 4: gepflanzte Gruppen ------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Planted:
    inst: Instance
    opt: int
    proven: bool
    dist: dict
    states: int
    mean: float
    median: int
    share_opt: float
    best10: float
    best100: float
    one: int
    singles: int
    ls: tuple


def analyse_planted(groups: int, flips: int, seed: int) -> Planted:
    inst = D.planted_instance(groups, flips, seed)
    stored = D.load()["gepflanzt"][D.planted_key(groups, flips)][seed]
    opt = stored["opt"]
    assert P.cost(inst, D.labels_from_text(stored["labels"])) == opt, "die gespeicherte Einteilung passt nicht zur Instanz"
    dist, states = P.distribution(inst)
    ls = tuple(Q.pivot_then_descend(inst, C.LS_STARTS, D.ls_key_planted(groups, flips, seed)))
    proven = bool(stored["bewiesen_milp"] and stored["zweit"]["art"] is not None)
    return Planted(inst, opt, proven, dist, states, P.mean(dist), P.median(dist), P.prob_of(dist, opt), P.expected_min(dist, 10),
                   P.expected_min(dist, 100), P.one_group_cost(inst), P.singles_cost(inst), ls)


def verdict_planted(opt: int, proven: bool, mean: float, median: float, share_opt: float, best100: float) -> tuple[str, str]:
    if not proven or opt <= 0:
        return "info", "Das Optimum ist hier nicht bewiesen; gezeigt werden nur die Kosten."
    if best100 > C.BEST100_NEAR * opt + EQ:
        return "warning", (f"**Auch der beste von 100 Läufen bleibt im Mittel {num(100 * (best100 / opt - 1), 1)} % über dem Optimum.** "
                           f"Erwartungswert {num(mean / opt, 2)}-fach, Median-Lauf {num(median / opt, 2)}-fach.")
    if median == opt and mean >= 2 * opt - EQ:
        source = "aus wenigen teuren Läufen" if share_opt >= C.FEW_RUNS_SHARE - EQ else "aus den teuren Läufen"
        return "warning", (f"**Der typische Lauf ist optimal, der Mittelwert liegt beim {num(mean / opt, 2)}-Fachen:** Er kommt {source} "
                           f"({share_text(share_opt)} der Läufe sind optimal).")
    if median == opt:
        return "info", f"**Der typische Lauf ist optimal;** im Mittel kostet ein Lauf das {num(mean / opt, 2)}-Fache des Optimums."
    if abs(mean - median) <= C.CLOSE * opt + EQ:
        return "info", ("**Mittel und typischer Lauf liegen höchstens 0,1 · OPT auseinander;** der beste von 100 liegt im Mittel höchstens 1 % "
                        "über dem Optimum.")
    return "info", (f"**Mittel {num(mean / opt, 2)}-fach, typischer Lauf {num(median / opt, 2)}-fach;** der beste von 100 liegt im Mittel "
                    "höchstens 1 % über dem Optimum.")


def verdict_planted_repair(opt: int, proven: bool, costs: tuple) -> tuple[str, str]:
    if not proven:
        return "info", f"Pivot + einmal Nachbessern: kleinste Kosten in {len(costs)} Starts {min(costs)}, größte {max(costs)}."
    hits = sum(c == opt for c in costs)
    return ("success" if hits == len(costs) else "info"), f"Pivot + einmal Nachbessern erreicht das Optimum in {hits} von {len(costs)} Starts."


def planted_table(groups: int) -> list[dict]:
    """Zellmittel über die 30 Instanzen je Zahl falscher Urteile, Verhältnisse zum Optimum."""
    out = []
    for flips in C.FLIP_OPTIONS:
        rows = D.load()["gepflanzt"][D.planted_key(groups, flips)]
        ratio = lambda f: average(f(r) / r["opt"] for r in rows)   # noqa: E731
        out.append({
            "flips": flips, "mean": ratio(lambda r: r["random"]["mean"]), "median": ratio(lambda r: r["random"]["median"]),
            "share_opt": average(r["popt"] for r in rows), "best10": ratio(lambda r: r["random"]["b10"]),
            "best100": ratio(lambda r: r["random"]["b100"]),
            "split": sum(r["random"]["median"] == r["opt"] and r["random"]["mean"] >= 2 * r["opt"] for r in rows),
            "repair_hits": average(sum(c == r["opt"] for c in r["ls"]) / len(r["ls"]) for r in rows),
            "one": ratio(lambda r: r["one"]), "singles": ratio(lambda r: r["singles"]),
        })
    return out


def effort_summary() -> dict:
    """Gleiche gezählte Arbeit (gelesene Paar-Urteile): Lokalsuche mit Neustarts gegen den besten von 100 Pivot-Läufen, n = 40."""
    rows = D.load()["aufwand"]
    return {
        "instanzen": len(rows),
        "besser_gezogen": sum(r["ls"] < r["best100_gezogen"] for r in rows),
        "gleich_gezogen": sum(r["ls"] == r["best100_gezogen"] for r in rows),
        "schlechter_gezogen": sum(r["ls"] > r["best100_gezogen"] for r in rows),
        "besser_mittel": sum(r["ls"] < r["best100_mittel"] - EQ for r in rows),
        "neustarts_min": min(r["neustarts"] for r in rows), "neustarts_max": max(r["neustarts"] for r in rows),
        "budget_mittel": average(r["budget"] for r in rows),
        "eine_gruppe_billiger": sum(r["one"] < r["ls"] for r in rows),
        "eine_gruppe_billiger_p70": sum(r["one"] < r["ls"] for r in rows if r["family"] == "p70"),
    }
