"""Generate the sample cards, PDF and cover image shown in the README.

    python scripts/make_samples.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from config import BRAND_NAME  # noqa: E402
from core import content as C  # noqa: E402
from core import flow  # noqa: E402
from core.engine import build_programme  # noqa: E402
from core.nutrition import build_nutrition  # noqa: E402
from render.card import draw_logo, font, render_programme_card  # noqa: E402
from render.pdf import export_pdf  # noqa: E402

DOCS = ROOT / "docs"

COMMON = {"sexe": "homme", "taille": "178", "poids": "75", "age": "26", "lateralite": "droitier",
          "activite": "moderee", "objectif_nutrition": "maintien", "repas": "4",
          "vegetarien": "non", "club": "non", "blessure": "non", "recuperation": "bonne",
          "ressenti": "frais", "niveau": "intermediaire"}

SAMPLES = {
    "football": COMMON | {"discipline": "football", "poste": "milieu", "style": "endurant",
                          "objectif_cycle": "performance", "jours_dispo": "lundi, mercredi",
                          "lieu": "salle"},
    "padel": COMMON | {"discipline": "padel", "poste": "gauche", "style": "attaquant",
                       "niveau": "avance", "objectif_cycle": "progression",
                       "jours_dispo": "mardi, jeudi", "lieu": "salle"},
    "fitness": COMMON | {"discipline": "fitness", "style": "tonique", "sexe": "femme",
                         "objectif_cycle": "sante", "jours_dispo": "lundi, jeudi",
                         "lieu": "maison"},
    "futsal": COMMON | {"discipline": "futsal", "poste": "attaquant", "style": "explosif",
                        "ressenti": "lourd", "objectif_cycle": "performance",
                        "jours_dispo": "mardi, vendredi", "lieu": "exterieur"},
}


def answers(raw: dict) -> dict:
    r = {}
    for step in flow.STEPS:
        if step.when(r) and step.id in raw:
            r[step.id] = flow.parse_answer(step, r, raw[step.id])
    return r


def make_cover(cards: list[Path]) -> Path:
    W, H = 1600, 1200
    cover = Image.new("RGB", (W, H), (11, 15, 22))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([900, -300, 1900, 700], fill=(247, 127, 0, 70))
    gd.ellipse([-300, 700, 600, 1500], fill=(42, 157, 143, 60))
    cover = Image.alpha_composite(cover.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(160)))

    draw = ImageDraw.Draw(cover)
    top = 150
    draw_logo(draw, 90, top, 54, C.ZONES["Orange"]["color"])
    draw.text((166, top + 8), BRAND_NAME.upper(), font=font("black", 34), fill="white")
    draw.text((86, top + 120), "SPORTS", font=font("display", 130), fill="white")
    draw.text((86, top + 270), "COACH BOT", font=font("display", 130),
              fill=C.ZONES["Orange"]["color"])
    lines = [
        "Personalised training & nutrition",
        "plans from an adaptive questionnaire",
    ]
    for i, line in enumerate(lines):
        draw.text((90, top + 450 + i * 44), line, font=font("semibold", 32), fill=(200, 208, 220))
    chips = ["Telegram", "Instagram (ManyChat)", "REST API", "PDF export", "Python"]
    x, y = 90, top + 580
    for chip in chips:
        w = draw.textbbox((0, 0), chip, font=font("bold", 24))[2] + 40
        if x + w > 760:
            x, y = 90, y + 66
        draw.rounded_rectangle([x, y, x + w, y + 48], radius=24, outline=(90, 100, 120), width=2)
        draw.text((x + 20, y + 10), chip, font=font("bold", 24), fill="white")
        x += w + 14

    positions = [(830, 300, -5), (1035, 250, 2), (1235, 330, 7)]
    for path, (px, py, angle) in zip(cards, positions):
        card = Image.open(path).convert("RGBA").resize((300, 533), Image.LANCZOS)
        shadow = Image.new("RGBA", (card.width + 60, card.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle([30, 40, card.width + 30, card.height + 40],
                                                 radius=24, fill=(0, 0, 0, 160))
        shadow = shadow.filter(ImageFilter.GaussianBlur(18)).rotate(angle, expand=True)
        mask = Image.new("L", card.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width, card.height], radius=22, fill=255)
        card.putalpha(mask)
        card = card.rotate(angle, expand=True, resample=Image.BICUBIC)
        cover.alpha_composite(shadow, (px - 30, py - 20))
        cover.alpha_composite(card, (px, py))

    draw = ImageDraw.Draw(cover)
    draw.text((90, 1080), "Demo project · fictional brand", font=font("regular", 24),
              fill=(130, 140, 155))
    out = DOCS / "cover.png"
    cover.convert("RGB").save(out)
    return out


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    cards = []
    for name, raw in SAMPLES.items():
        r = answers(raw)
        programme = build_programme(r)
        cards.append(render_programme_card(programme, DOCS / f"card_{name}.jpg"))
        if name == "football":
            export_pdf(programme, build_nutrition(r, programme), DOCS / "sample_programme.pdf")
    print("cover:", make_cover(cards[:3]))
    print("cards:", *cards, sep="\n  ")


if __name__ == "__main__":
    main()
