"""Instanzen: vollständige Eingabe, jedes Paar hat genau ein Urteil „+“ (passt) oder „−“ (passt nicht).

Eine Instanz ist die Zahl der Knoten und je Knoten eine Bitmaske seiner „+“-Partner; jedes andere Paar ist „−“. Alle Erzeuger sind
deterministisch (SplitMix64, zpv_rng.py) und damit auf jeder Plattform gleich."""

from dataclasses import dataclass
from itertools import combinations

from zpv_rng import SplitMix64

BASIS_SEED = 20261130   # Grundwert aller abgeleiteten Zufalls-Seeds

# Zufallsströme: je Zweck eine eigene Nummer, damit sich Ströme nicht überschneiden
STROM_ZUFALL = 1      # Zufallsvorzeichen
STROM_GEPFLANZT = 2   # gepflanzte Gruppen
STROM_STOERUNG = 3    # gestörte Paarfamilie
STROM_NACHBESSERN = 4  # Reihenfolgen der Starts und der Nachbesserung


@dataclass(frozen=True)
class Instance:
    n: int
    plus: tuple[int, ...]   # plus[u] = Bitmaske der „+“-Partner von u (ohne u selbst)

    def is_plus(self, u: int, v: int) -> bool:
        return bool(self.plus[u] >> v & 1)

    def minus_pairs(self) -> list[tuple[int, int]]:
        return [(u, v) for u, v in combinations(range(self.n), 2) if not self.plus[u] >> v & 1]


def derive_seed(*teile: int) -> int:
    """Aus ganzen Zahlen (Zweck, Zelle, Nummer) einen Zufalls-Seed ableiten."""
    wert = BASIS_SEED
    for teil in teile:
        wert = SplitMix64(wert ^ (int(teil) * 0xD1342543DE82EF95 + 1)).next_u64()
    return wert


def from_minus(n: int, minus) -> Instance:
    """Instanz aus der Liste der „−“-Paare; alle anderen Paare sind „+“."""
    full = (1 << n) - 1
    masks = [full & ~(1 << u) for u in range(n)]
    for u, v in minus:
        if u == v or not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"ungültiges Paar ({u}, {v}) bei n = {n}")
        masks[u] &= ~(1 << v)
        masks[v] &= ~(1 << u)
    return Instance(n, tuple(masks))


def pair_family_minus(m: int) -> list[tuple[int, int]]:
    """Die m störenden Paare (0,1), (2,3), …: kein Knoten gehört zu zweien."""
    return [(2 * i, 2 * i + 1) for i in range(m)]


def pair_family(n: int, m: int) -> Instance:
    if not 0 <= 2 * m <= n:
        raise ValueError(f"m' = {m} passt nicht zu n = {n}")
    return from_minus(n, pair_family_minus(m))


def random_signs(n: int, plus_percent: int, seed: int) -> Instance:
    """Jedes Paar ist unabhängig mit plus_percent Prozent „+“."""
    rng = SplitMix64(derive_seed(STROM_ZUFALL, n, plus_percent, seed))
    schwelle = plus_percent / 100
    return from_minus(n, [p for p in combinations(range(n), 2) if rng.random() >= schwelle])


def planted(n: int, groups: int, flips: int, seed: int) -> Instance:
    """Knoten i gehört zur Gruppe i % groups; innerhalb „+“, dazwischen „−“; dann werden genau `flips` zufällige Paare umgedreht."""
    pairs = list(combinations(range(n), 2))
    rng = SplitMix64(derive_seed(STROM_GEPFLANZT, n, groups, flips, seed))
    ziehung = list(pairs)
    rng.shuffle(ziehung)
    umgedreht = set(ziehung[:flips])
    return from_minus(n, [(u, v) for u, v in pairs if (u % groups != v % groups) != ((u, v) in umgedreht)])


def disturbed(n: int, m: int, kind: str, eps: float, seed: int) -> tuple[Instance, list[tuple[int, int]]]:
    """Paarfamilie, in der jedes betroffene Paar unabhängig mit Wahrscheinlichkeit eps umgedreht wird.

    kind: "alle" (jedes Paar), "zu_plus" (nur die „−“-Paare, sie werden „+“), "zu_minus" (nur die „+“-Paare, sie werden „−“).
    Der Zufallsstrom hängt nur an Art und Seed: größeres eps dreht zusätzlich zu den schon umgedrehten Paaren weitere um."""
    base = set(pair_family_minus(m))
    nummer = {"alle": 0, "zu_plus": 1, "zu_minus": 2}[kind]
    rng = SplitMix64(derive_seed(STROM_STOERUNG, n, m, nummer, seed))
    umgedreht = []
    for p in combinations(range(n), 2):
        if (kind == "zu_plus" and p not in base) or (kind == "zu_minus" and p in base):
            continue
        if rng.random() < eps:
            umgedreht.append(p)
    return from_minus(n, sorted(base.symmetric_difference(umgedreht))), umgedreht


def single_flip(n: int, m: int, case: str) -> tuple[Instance, tuple[int, int]]:
    """Genau ein umgedrehtes Paar: Fall „A“ ein „−“ wird „+“, Fall „B“ ein „+“ wird „−“ (zwischen zwei Streitpaaren)."""
    base = set(pair_family_minus(m))
    paar = (2 * m - 2, 2 * m - 1) if case == "A" else (1, 2)
    return from_minus(n, sorted(base.symmetric_difference([paar]))), paar


def relabel(inst: Instance, perm: list[int]) -> Instance:
    """Dieselbe Instanz mit neuer Nummerierung: alter Knoten u heißt perm[u]."""
    return from_minus(inst.n, [tuple(sorted((perm[u], perm[v]))) for u, v in inst.minus_pairs()])
