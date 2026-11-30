"""Zugriff auf die eingefrorenen Messungen (zpv_data.json, erzeugt von tools/zpv_make_data.py) und die Instanzen dazu.

Eingefroren ist, was an einem Löser hängt (Optima, LP-Ladungen) oder für einen Lauf der App zu teuer wäre (Zellentabellen,
Punktwolke). Die Verteilung der gewählten Instanz und die Regeln rechnet die App selbst."""

import json
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import zpv_constants as C
from zpv_scenario import Instance, pair_family, pair_family_minus, planted, random_signs

DATA_FILE = Path(__file__).resolve().parent / "zpv_data.json"
LABEL_CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
FAMILY_NUMBER = {"p30": 30, "p50": 50, "p70": 70, "planted": 1}


@lru_cache(maxsize=1)
def load() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def catalog_instance(family: str, n: int, seed: int) -> Instance:
    """Instanz der Zufallsurteile bzw. der gepflanzten Familie für Experiment 2 und die Tabelle (n = 16 oder 40)."""
    if family == "planted":
        return planted(n, C.PLANTED_GROUPS_E2, C.PLANTED_FLIPS_E2[n], seed)
    return random_signs(n, C.PLUS_PERCENT[family], seed)


def planted_instance(groups: int, flips: int, seed: int) -> Instance:
    return planted(C.N_PLANTED, groups, flips, seed)


def pair_cover(m: int) -> dict:
    """Ladung der Paarfamilie von Hand: 1 auf jedem störenden Paar."""
    return {p: Fraction(1) for p in pair_family_minus(m)}


def pair_instance(m: int) -> Instance:
    return pair_family(C.N_PAIR, m)


def ls_key(family: str, n: int, seed: int) -> tuple:
    return (1, FAMILY_NUMBER[family], n, seed)


def ls_key_pair(m: int) -> tuple:
    return (2, m)


def ls_key_planted(groups: int, flips: int, seed: int) -> tuple:
    return (3, groups, flips, seed)


def ls_key_disturbed(kind: str, eps: float, seed: int) -> tuple:
    return (4, C.KINDS.index(kind), int(round(eps * 1000)), seed)


def cell_key(kind: str, eps: float) -> str:
    return f"{kind}|{eps:g}"


def planted_key(groups: int, flips: int) -> str:
    return f"{groups}|{flips}"


def labels_from_text(text: str) -> list[int]:
    return [LABEL_CHARS.index(ch) for ch in text]


def encode_cover(n: int, x: dict) -> dict:
    """Ladung als Wertetabelle plus ein Zeichen je Paar in fester Reihenfolge."""
    values = ["0"] + sorted({str(v) for v in x.values() if v}, key=Fraction)
    return {"werte": values, "paare": "".join(LABEL_CHARS[values.index(str(x.get(p, 0)))] for p in combinations(range(n), 2))}


def decode_cover(n: int, encoded: dict) -> dict:
    values = [Fraction(v) for v in encoded["werte"]]
    return {p: values[LABEL_CHARS.index(ch)] for p, ch in zip(combinations(range(n), 2), encoded["paare"]) if ch != "0"}


def encode_packing(y: dict) -> list:
    return [[a, b, c, str(v)] for (a, b, c), v in sorted(y.items())]


def decode_packing(encoded: list) -> dict:
    return {(a, b, c): Fraction(v) for a, b, c, v in encoded}
