"""Ergebnisblatt als PDF (fpdf2, Standardschriften). Zeichen außerhalb von Latin-1 werden vorher ersetzt oder gestrichen: Gedankenstrich,
Minuszeichen, typografische Anführungszeichen, Pfeile und Emoji stürzen die Standardschriften sonst ab (DEMO-PLAYBOOK, fpdf2-Falle)."""

from fpdf import FPDF

import zpv_constants as C
from zpv_format import num, share_text

_REPLACE = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "→": "->", "≤": "<=", "≥": ">=",
            "≠": "!=", "…": "...", "∩": " und ", "Σ": "Summe", "ε": "Rate", "**": ""}


def clean(text: str) -> str:
    for old, new in _REPLACE.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "ignore").decode("latin-1")


def main_lines(main, verdict_text: str, run_text: str) -> list[str]:
    return [
        f"Paarfamilie: {C.N_PAIR} Personen, {main.m} störende Paare, alle anderen Paare passen. Bester von k = {main.k}. Zufalls-Seed {main.seed}.",
        f"Optimum {main.opt} Widersprüche; ein Lauf im Mittel {num(main.mean, 2, True)} (das {num(main.mean / main.opt, 2)}-Fache).",
        f"Anteil optimaler Läufe: {share_text(main.share_opt)}. Bester von {main.k} im Mittel: {num(main.best_k, 3)} Widersprüche.",
        f"Dieser Lauf: {main.run.cost} Widersprüche, nach dem Nachbessern {main.run.improved_cost}.",
        verdict_text,
        run_text,
    ]


def build_pdf(sections: list) -> bytes:
    """`sections`: Liste aus (Überschrift, Liste von Absätzen)."""
    pdf = FPDF()
    pdf.set_creator("Streamlit-Demo")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, clean("Gleicher Erwartungswert, anderes Verhalten"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, clean("Zufälliger Pivot beim Korrelationsclustering. Alle Eingaben sind ausgedacht. Kosten = Zahl der Widersprüche."),
                   new_x="LMARGIN", new_y="NEXT")
    for title, lines in sections:
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(0, 6, clean(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for line in lines:
            pdf.multi_cell(0, 5, clean(line), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
