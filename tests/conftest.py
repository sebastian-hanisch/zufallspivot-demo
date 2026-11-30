"""Gemeinsame Mini-Instanzen: sechs Personen mit 1, 2 oder 3 störenden Paaren (DEMO-PLAYBOOK §1b)."""

import sys
from itertools import combinations, permutations
from pathlib import Path
from fractions import Fraction

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from zpv_scenario import pair_family   # noqa: E402


@pytest.fixture
def sechs_eins():
    """Sechs Personen, nur 0 und 1 passen nicht zusammen."""
    return pair_family(6, 1)


@pytest.fixture
def sechs_drei():
    """Sechs Personen, die Paare (0,1), (2,3), (4,5) passen nicht."""
    return pair_family(6, 3)
