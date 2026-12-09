from PIL import Image

from conftest import FOOTBALL, PADEL
from core import flow
from core.engine import build_programme
from core.nutrition import build_nutrition
from render.card import render_programme_card
from render.pdf import export_pdf


def full(raw):
    r = {}
    for step in flow.STEPS:
        if step.when(r) and step.id in raw:
            r[step.id] = flow.parse_answer(step, r, raw[step.id])
    return r


def test_card_and_pdf_are_generated(tmp_path):
    for raw in (FOOTBALL, PADEL):
        r = full(raw)
        programme = build_programme(r)
        card = render_programme_card(programme, tmp_path / f"{raw['discipline']}.jpg")
        assert Image.open(card).size == (720, 1280)
        pdf = export_pdf(programme, build_nutrition(r, programme), tmp_path / "p.pdf")
        assert pdf.read_bytes().startswith(b"%PDF")
