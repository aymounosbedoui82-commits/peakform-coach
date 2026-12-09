"""Build docs/portfolio_screens.png from the Telegram screenshots in docs/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from core import content as C  # noqa: E402
from render.card import draw_logo, font  # noqa: E402

SHOTS = [("telegram_menu.jpg", "1. Welcome menu"), ("telegram_question.jpg", "2. Adaptive questions"),
         ("telegram_card.jpg", "3. Programme card"), ("telegram_plan.jpg", "4. Weekly plan")]


def main() -> None:
    W, H = 1600, 1200
    img = Image.new("RGB", (W, H), (11, 15, 22)).convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([500, 200, 1300, 1100], fill=(247, 127, 0, 45))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(200)))
    draw = ImageDraw.Draw(img)
    draw_logo(draw, 70, 58, 40, C.ZONES["Orange"]["color"])
    draw.text((128, 62), "PEAKFORM COACH", font=font("black", 28), fill="white")
    draw.text((70, 120), "From a few questions to a full training & nutrition plan",
              font=font("bold", 40), fill="white")

    shot_h = 780
    shots = []
    for name, _ in SHOTS:
        s = Image.open(ROOT / "docs" / name).convert("RGBA")
        shots.append(s.resize((int(s.width * shot_h / s.height), shot_h), Image.LANCZOS))
    gap = 34
    total = sum(s.width for s in shots) + gap * (len(shots) - 1)
    x, y = (W - total) // 2, 250
    for shot, (_, label) in zip(shots, SHOTS):
        mask = Image.new("L", shot.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, shot.width, shot.height], radius=28, fill=255)
        shadow = Image.new("RGBA", (shot.width + 80, shot.height + 80), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle([40, 50, shot.width + 40, shot.height + 50],
                                                 radius=30, fill=(0, 0, 0, 170))
        img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)), (x - 40, y - 40))
        shot.putalpha(mask)
        img.alpha_composite(shot, (x, y))
        lw = draw.textbbox((0, 0), label, font=font("semibold", 26))[2]
        draw.text((x + (shot.width - lw) // 2, y + shot_h + 30), label, font=font("semibold", 26),
                  fill=(200, 208, 220))
        x += shot.width + gap
    out = ROOT / "docs" / "portfolio_screens.png"
    img.convert("RGB").save(out)
    print(out)


if __name__ == "__main__":
    main()
