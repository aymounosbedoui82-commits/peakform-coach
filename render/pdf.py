"""PDF export of the programme and the 7-day meal plan (fpdf2, bundled fonts)."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

from config import BASE_DIR, BRAND_HANDLE, BRAND_NAME, BRAND_SLOGAN
from core import content as C
from core.report import NUTRITION_GOAL_LABELS

FONTS = BASE_DIR / "assets" / "fonts"
DARK = (17, 24, 34)
MUTED = (100, 110, 125)

PLANNING_TEXT = {
    "match": "Match", "club": "Entraînement club", "seance": "Séance PeakForm",
    "activation": "Activation (veille de match)", "recuperation": "Récupération",
    "repos": "Repos",
}
LIEU_TEXT = {"salle": "Salle de musculation", "cardio": "Cardio en salle",
             "exterieur": "Extérieur / terrain", "maison": "À la maison"}
SPORT_TEXT = {"football": "Football", "futsal": "Futsal", "padel": "Padel", "fitness": "Fitness"}


class ProgrammePDF(FPDF):
    def __init__(self, accent):
        super().__init__(format="A4")
        self.accent = accent
        self.add_font("DejaVu", "", str(FONTS / "DejaVuSans.ttf"))
        self.add_font("DejaVu", "B", str(FONTS / "DejaVuSans-Bold.ttf"))
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(16, 16, 16)

    def header(self):
        self.set_fill_color(*DARK)
        self.rect(0, 0, self.w, 14, style="F")
        self.set_fill_color(*self.accent)
        self.rect(0, 14, self.w, 1.2, style="F")
        self.set_xy(16, 4)
        self.set_text_color(255, 255, 255)
        self.set_font("DejaVu", "B", 10)
        self.cell(0, 6, BRAND_NAME.upper())
        self.set_xy(16, 4)
        self.set_font("DejaVu", "", 8)
        self.cell(0, 6, BRAND_SLOGAN, align="R")
        self.set_y(22)

    def footer(self):
        self.set_y(-12)
        self.set_font("DejaVu", "", 7)
        self.set_text_color(*MUTED)
        self.cell(0, 5, f"{BRAND_HANDLE} · page {self.page_no()}", align="C")

    def section(self, title: str):
        self.ln(3)
        self.set_font("DejaVu", "B", 12)
        self.set_text_color(*self.accent)
        self.cell(0, 8, title.upper(), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(*DARK)

    def line_text(self, text: str, size: int = 9, bold: bool = False, color=DARK, h: float = 5.2):
        self.set_font("DejaVu", "B" if bold else "", size)
        self.set_text_color(*color)
        self.multi_cell(0, h, text, new_x="LMARGIN", new_y="NEXT")


def export_pdf(programme: dict, nutrition: dict, out_path: Path | str) -> Path:
    zone = programme["zone"]
    pdf = ProgrammePDF(C.ZONES[zone]["color"])
    pdf.add_page()

    pdf.set_font("DejaVu", "B", 20)
    pdf.set_text_color(*DARK)
    pdf.cell(0, 10, f"Ton programme {SPORT_TEXT.get(programme['discipline'], '')}",
             new_x="LMARGIN", new_y="NEXT")
    pdf.line_text(f"Créé le {date.today().strftime('%d/%m/%Y')} · "
                  f"{LIEU_TEXT.get(programme['lieu'], '')}", 9, color=MUTED)

    pdf.ln(3)
    pdf.set_fill_color(*C.ZONES[zone]["color"])
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("DejaVu", "B", 12)
    pdf.cell(0, 10, f"  ZONE {zone.upper()} — {programme['zone_focus']} (RPE {programme['rpe']})",
             fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(255, 255, 255)
    pdf.line_text(programme["zone_desc"], 9, color=MUTED)

    pdf.section("Ta semaine")
    pdf.set_font("DejaVu", "", 9)
    pdf.set_draw_color(220, 225, 232)
    with pdf.table(col_widths=(30, 148), text_align=("LEFT", "LEFT"), line_height=6.5,
                   first_row_as_headings=False, borders_layout="HORIZONTAL_LINES",
                   cell_fill_color=(246, 248, 251), cell_fill_mode="ROWS") as table:
        for p in programme["planning"]:
            row = table.row()
            row.cell(p["label"])
            row.cell(PLANNING_TEXT[p["type"]])

    pdf.section("Tes séances")
    for s in programme["sessions"]:
        pdf.line_text(f"{s['day_label']} — {s['title']}  ·  Zone {s['zone']}", 10, bold=True)
        pdf.line_text(f"Échauffement {s['warmup'].lower()}", 8, color=MUTED)
        for i, ex in enumerate(s["exercises"], 1):
            pdf.line_text(f"{i}. {ex['name']} — {ex['detail']}", 9)
        pdf.ln(2)
    for note in programme["notes"]:
        pdf.line_text(f"Note : {note}", 8, color=MUTED)

    pdf.section("Ta nutrition")
    pdf.line_text(f"Objectif : {NUTRITION_GOAL_LABELS.get(nutrition['goal'], '').split(' ', 1)[-1]}",
                  9)
    pdf.line_text(f"{nutrition['calories']} kcal / jour · Protéines {nutrition['proteins']} g · "
                  f"Glucides {nutrition['carbs']} g · Lipides {nutrition['fats']} g · "
                  f"Eau ≈ {nutrition['water_liters']} L", 10, bold=True)
    pdf.ln(2)
    slots = [m["slot"] for m in nutrition["week"][0]["meals"]]
    widths = (24,) + tuple((178 - 24) / len(slots) for _ in slots)
    pdf.set_font("DejaVu", "", 7.5)
    with pdf.table(col_widths=widths, line_height=4.6, text_align="LEFT",
                   borders_layout="HORIZONTAL_LINES", cell_fill_color=(246, 248, 251),
                   cell_fill_mode="ROWS",
                   headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255),
                                           fill_color=DARK)) as table:
        head = table.row()
        head.cell("Jour")
        for slot in slots:
            head.cell(slot)
        for day in nutrition["week"]:
            row = table.row()
            row.cell(day["label"])
            for meal in day["meals"]:
                row.cell(meal["meal"])
    pdf.ln(2)
    for note in nutrition["notes"]:
        pdf.line_text(note, 8, color=MUTED)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path
