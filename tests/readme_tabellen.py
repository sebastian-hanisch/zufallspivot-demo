"""Die Zahlentabellen der README, Zeile für Zeile aus den Auswertungsfunktionen erzeugt (dieselbe Rundung wie in der App).

tests/test_claims.py verlangt jede dieser Zeilen wörtlich in der README."""

from statistics import mean, stdev

import zpv_constants as C
import zpv_data as D
import zpv_evaluation as E
import zpv_pivot as P
from zpv_format import num, pct

FAMILIEN = ("p30", "p50", "p70", "planted")
ZEILENNAMEN = {"random": "Zufalls-Pivot, Mittel", "best100": "bester von 100 (im Mittel)", "asc": "Grad aufsteigend",
               "desc": "Grad absteigend", "greedy": "Gier je Dreieck", "lp": "Feste Regel mit LP-Schranke",
               "cond": "Bedingte Erwartung", "ls": "Pivot + einmal Nachbessern", "one": "eine Gruppe", "singles": "alle einzeln"}


def paarfamilie():
    verteilungen = {m: P.distribution(D.pair_instance(m))[0] for m in (1, 3, 5, 8, 10)}

    def zeile(name, werte):
        return f"| {name} | " + " | ".join(werte) + " |"

    anteil = [P.prob_of(d, m) for m, d in verteilungen.items()]
    return [
        zeile("Anteil optimaler Läufe", [pct(a) if a else "0" for a in anteil]),
        zeile("teurer Lauf / OPT", [num(max(d) / m, 2, m == 1) for m, d in verteilungen.items()]),
        zeile("E / OPT", [num(P.mean(d) / m, 2) for m, d in verteilungen.items()]),
    ] + [zeile(f"bester von {k}", [num(P.expected_min(d, k) / m, 3) for m, d in verteilungen.items()]) for k in (3, 10, 100)]


def stoerung():
    zeilen = []
    for eps in C.EPS_OPTIONS:
        alle, minus, plus = (E.cloud_summary(art, eps) for art in ("alle", "zu_minus", "zu_plus"))

        def pm(s, feld):
            return f"{num(s[feld], 3)} ± {num(s[feld + '_se'], 3)}"

        zeilen.append(f"| {num(100 * eps, 1, True)} % | {pm(alle, 'mean')} | {pm(alle, 'b100')} | {alle['lucky']} / {alle['unchanged']} | "
                      f"{pm(minus, 'mean')} | {pm(minus, 'b100')} | {pm(plus, 'b100')} | {plus['lucky']} |")
    return zeilen


def zellen():
    klein, gross = E.cell_table(16), E.cell_table(40)
    return [f"| {ZEILENNAMEN[z]} | " + " | ".join(f"{num(klein[f][z], 2)} / {num(gross[f][z], 2)}" for f in FAMILIEN) + " |"
            for z in C.TABLE_ROWS]


def gepaart():
    zeilen = []
    for n, block in ((16, "katalog"), (40, "gross")):
        for familie, name in (("p30", "30 %"), ("p50", "50 %"), ("p70", "70 %")):
            daten = D.load()[block][familie]
            bezug = [r["opt"] if n == 16 else r["bezug"] for r in daten]
            felder = []
            for gegner in ("greedy", "cond", "b100"):
                andere = [r["random"]["b100"] if gegner == "b100" else r[gegner][0] for r in daten]
                diff = [(r["lp"][0] - a) / b for r, a, b in zip(daten, andere, bezug)]
                m, se = mean(diff), stdev(diff) / len(diff) ** 0.5
                felder.append(("+" if m >= 0 else "−") + f"{num(abs(m), 3)} ± {num(se, 3)}")
            zeilen.append(f"| n = {n}, {name} | " + " | ".join(felder) + " |")
    return zeilen


def gepflanzt():
    zeilen = []
    for gruppen in C.GROUP_OPTIONS:
        for r in E.planted_table(gruppen):
            beide = f"{r['split']} von 30" if (gruppen, r["flips"]) == (2, 1) else str(r["split"])
            zeilen.append(f"| {gruppen}, {r['flips']} | {num(r['mean'], 2)} | {num(r['median'], 2)} | {num(100 * r['share_opt'], 1)} % | "
                          f"{num(r['best10'], 2)} | {num(r['best100'], 2)} | {beide} |")
    return zeilen


ALLE = {"paarfamilie": paarfamilie, "stoerung": stoerung, "zellen": zellen, "gepaart": gepaart, "gepflanzt": gepflanzt}
