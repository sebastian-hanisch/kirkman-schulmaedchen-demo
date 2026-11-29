"""PDF-Bericht zum Rundenplan aus Experiment 1 (fpdf2, Kernschrift Helvetica): alle Runden, Verdikt. Wird erst auf Klick erzeugt."""

from __future__ import annotations

from fpdf import FPDF

# Zeichen außerhalb von Latin-1, die die Kernschriften nicht können
REPLACEMENTS = {"„": '"', "“": '"', "”": '"', "–": "-", "—": "-", "−": "-", "…": "...", "→": "->", "≤": "<=", "≡": "=", "∞": "M", "×": "x",
                "€": "EUR"}


def latin1(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def round_lines(plan, names) -> list[str]:
    """Eine Zeile je Runde: die Gruppen mit den Namen der Personen."""
    return [f"Runde {i + 1}: " + "   ".join("{" + ", ".join(names[p] for p in g) + "}" for g in rnd) for i, rnd in enumerate(plan)]


def build_pdf(title: str, subtitle: str, plan, names, verdict: str, note: str) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1(subtitle), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, latin1(verdict.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    for line in round_lines(plan, names):
        pdf.multi_cell(0, 6, latin1(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, latin1(note), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
