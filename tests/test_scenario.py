"""Erzeuger: feste Zufalls-Seeds, zugesicherte Eigenschaften, Kopie des Zufallsgenerators."""

from itertools import combinations
from pathlib import Path

import pytest

import zpv_constants as C
import zpv_scenario as S
from zpv_rng import SplitMix64


def test_paarfamilie_hat_genau_die_stoerenden_paare():
    inst = S.pair_family(20, 3)
    assert inst.minus_pairs() == [(0, 1), (2, 3), (4, 5)]
    with pytest.raises(ValueError):
        S.pair_family(6, 4)
    with pytest.raises(ValueError):
        S.from_minus(3, [(1, 1)])
    with pytest.raises(ValueError):
        S.from_minus(3, [(0, 3)])


def test_zufallsurteile_sind_wiederholbar_und_dichte_stimmt_grob():
    assert S.random_signs(16, 30, 5) == S.random_signs(16, 30, 5)
    assert S.random_signs(16, 30, 5) != S.random_signs(16, 30, 6)
    anteile = [1 - len(S.random_signs(40, 30, s).minus_pairs()) / 780 for s in range(30)]
    assert abs(sum(anteile) / 30 - 0.30) < 0.01


@pytest.mark.parametrize("gruppen, f", [(2, 1), (4, 8), (4, 64), (2, 0)])
def test_gepflanzt_dreht_genau_f_urteile(gruppen, f):
    inst = S.planted(40, gruppen, f, 7)
    wahr = {(u, v) for u, v in combinations(range(40), 2) if u % gruppen != v % gruppen}
    assert len(set(inst.minus_pairs()).symmetric_difference(wahr)) == f


def test_stoerung_dreht_nur_die_erlaubten_paare_und_waechst_verschachtelt():
    basis = set(S.pair_family_minus(10))
    for seed in range(40):
        for art in C.KINDS:
            vorher: set = set()
            for eps in C.EPS_OPTIONS:
                inst, gedreht = S.disturbed(20, 10, art, eps, seed)
                assert set(inst.minus_pairs()) == basis.symmetric_difference(gedreht)
                if art == "zu_plus":
                    assert set(gedreht) <= basis
                if art == "zu_minus":
                    assert not set(gedreht) & basis
                assert vorher <= set(gedreht)         # größere Rate: zusätzlich weitere Urteile
                vorher = set(gedreht)


def test_stoerung_rate_wird_im_mittel_getroffen():
    gesamt = sum(len(S.disturbed(20, 10, "alle", 0.05, s)[1]) for s in range(200))
    assert abs(gesamt / (200 * 190) - 0.05) < 0.003


def test_zweig_test_arten_unterscheiden_sich():
    """„nur passt nicht wird passt“ kann Personen ohne „passt nicht“ erzeugen, „nur passt wird passt nicht“ nie."""
    import zpv_pivot as P

    frei = {art: sum(P.free_nodes(S.disturbed(20, 10, art, 0.10, s)[0]) > 0 for s in range(200)) for art in C.KINDS}
    assert frei["zu_minus"] == 0 and frei["zu_plus"] > 100 and 0 < frei["alle"] < frei["zu_plus"]


def test_genau_ein_urteil_fall_a_und_b():
    a, paar_a = S.single_flip(20, 10, "A")
    b, paar_b = S.single_flip(20, 10, "B")
    assert paar_a == (18, 19) and len(a.minus_pairs()) == 9
    assert paar_b == (1, 2) and len(b.minus_pairs()) == 11


def test_umnummerieren_erhaelt_die_zahl_der_urteile():
    inst = S.random_signs(10, 50, 1)
    perm = list(range(10))
    SplitMix64(4).shuffle(perm)
    neu = S.relabel(inst, perm)
    assert sorted(tuple(sorted((perm[u], perm[v]))) for u, v in inst.minus_pairs()) == neu.minus_pairs()


def test_abgeleitete_seeds_sind_verschieden():
    werte = {S.derive_seed(a, b, c) for a in range(5) for b in range(5) for c in range(40)}
    assert len(werte) == 5 * 5 * 40


def test_rng_ist_die_unveraenderte_kopie_der_vorlage_falls_vorhanden():
    vorlage = Path(__file__).resolve().parents[2] / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if not vorlage.exists():
        pytest.skip("Vorlage nur im Projektordner vorhanden")
    eigene = Path(__file__).resolve().parent.parent / "zpv_rng.py"
    assert eigene.read_bytes().replace(b"\r\n", b"\n") == vorlage.read_bytes().replace(b"\r\n", b"\n")


def test_rng_feste_werte():
    """Erste Ausgaben von SplitMix64 mit Startwert 0 (Referenzfolge des Verfahrens)."""
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
