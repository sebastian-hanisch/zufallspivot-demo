"""PDF-Export: gültige Datei, Umlaute bleiben, Zeichen außerhalb der Standardschrift stürzen nicht ab."""

import zpv_evaluation as E
import zpv_pdf_export as PDF


def test_pdf_aus_der_hauptansicht():
    a = E.analyse_main(10, 10, 1)
    verdikt = E.verdict_main(a.m, a.k, a.opt, a.dist, a.share_opt, a.best_k, a.runs_needed)[1]
    lauf = E.verdict_run(1, a.run.cost, a.opt, a.run.merged_cost, True)[1]
    zeilen = PDF.main_lines(a, verdikt, lauf)
    assert any("10 störende Paare" in z for z in zeilen) and any("Optimum 10 Widersprüche" in z for z in zeilen)
    daten = PDF.build_pdf([("Experiment 1", zeilen)])
    assert daten.startswith(b"%PDF") and len(daten) > 800


def test_reinigung_der_zeichen():
    text = PDF.clean("**Fett** – „Zitat“ − 3 ≤ 4 → Σ ∩ 🧩 Größe")
    assert text == 'Fett - "Zitat" - 3 <= 4 -> Summe  und   Größe'
    assert PDF.build_pdf([("Test – „1“", ["≥ ≠ … 🧭 übrig"])]).startswith(b"%PDF")
