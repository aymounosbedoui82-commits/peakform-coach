"""Branded programme card (story format, 720×1280) drawn entirely in code.

No background photo is needed: the gradient, stripes and logo are generated,
and the fonts ship with the project, so the result is identical on Windows,
Linux servers and Docker.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from config import BASE_DIR, BRAND_HANDLE, BRAND_NAME, BRAND_SLOGAN
from core import content as C

FONTS = BASE_DIR / "assets" / "fonts"
W, H = 720, 1280
MARGIN = 56
WHITE = (255, 255, 255)
MUTED = (170, 180, 195)
BG_TOP = (11, 15, 22)
BG_BOTTOM = (22, 30, 44)

SPORT_TITLES = {"football": "FOOTBALL", "futsal": "FUTSAL", "padel": "PADEL", "fitness": "FITNESS"}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    files = {
        "display": "Anton-Regular.ttf",
        "regular": "Inter-Regular.otf",
        "semibold": "Inter-SemiBold.otf",
        "bold": "Inter-Bold.otf",
        "black": "Inter-ExtraBold.otf",
    }
    return ImageFont.truetype(str(FONTS / files[name]), size)


def _background(accent: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (W, H), BG_TOP)
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)))

    # Soft glow of the zone colour in the top-right corner
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W - 420, -260, W + 260, 420], fill=accent + (90,))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.alpha_composite(img.convert("RGBA"), glow)

    # Diagonal speed stripes
    stripes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripes)
    for i, x in enumerate(range(-H, W, 46)):
        alpha = 18 if i % 3 else 34
        sd.line([(x, H), (x + H * 0.55, 0)], fill=accent + (alpha,), width=3)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([(W * 0.45, 0), (W, 0), (W, H * 0.42), (W * 0.2, H * 0.42)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(40))
    stripes.putalpha(ImageChops.multiply(stripes.getchannel("A"), mask))
    return Image.alpha_composite(img, stripes)


def draw_logo(draw: ImageDraw.ImageDraw, x: int, y: int, size: int, accent) -> None:
    """Two overlapping peaks: the PeakForm mark."""
    draw.polygon([(x, y + size), (x + size * 0.42, y + size * 0.18), (x + size * 0.84, y + size)],
                 fill=WHITE)
    draw.polygon([(x + size * 0.38, y + size), (x + size * 0.72, y),
                  (x + size * 1.06, y + size)], fill=accent)


def _text_width(draw, text, fnt) -> int:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def _wrap(draw, text: str, fnt, max_width: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        test = f"{line} {word}".strip()
        if _text_width(draw, test, fnt) <= max_width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _spaced(draw, xy, text, fnt, fill, spacing=4) -> None:
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += _text_width(draw, ch, fnt) + spacing


def render_session_card(programme: dict, session: dict, out_path: Path | str) -> Path:
    zone = session["zone"]
    accent = C.ZONES[zone]["color"]
    img = _background(accent)
    draw = ImageDraw.Draw(img)

    # Header ------------------------------------------------------------
    draw_logo(draw, MARGIN, 64, 34, accent)
    draw.text((MARGIN + 46, 66), BRAND_NAME.upper(), font=font("black", 22), fill=WHITE)

    _spaced(draw, (MARGIN, 150), "PROGRAMME", font("semibold", 22), MUTED, spacing=6)
    title = SPORT_TITLES.get(programme.get("discipline"), "TRAINING")
    draw.text((MARGIN - 4, 178), title, font=font("display", 120), fill=WHITE)

    tag = C.LIEU_TAGS.get(programme.get("lieu"), "")
    tag_font = font("bold", 20)
    tw = _text_width(draw, tag, tag_font)
    draw.rounded_rectangle([MARGIN, 342, MARGIN + tw + 36, 382], radius=20, fill=accent)
    draw.text((MARGIN + 18, 350), tag, font=tag_font, fill=(15, 15, 15))
    day = session["day_label"].upper()
    draw.text((MARGIN + tw + 54, 350), day, font=font("bold", 20), fill=MUTED)

    # Zone banner -----------------------------------------------------
    draw.rectangle([MARGIN, 420, MARGIN + 8, 488], fill=accent)
    draw.text((MARGIN + 26, 414), f"ZONE {zone.upper()}", font=font("display", 40), fill=accent)
    draw.text((MARGIN + 26, 464), session["title"].upper(), font=font("bold", 22), fill=WHITE)

    draw.text((MARGIN, 530), f"ÉCHAUFFEMENT {session['warmup']}", font=font("semibold", 20),
              fill=MUTED)

    # Exercises -------------------------------------------------------
    name_font, detail_font = font("bold", 27), font("regular", 20)
    text_x, max_w = MARGIN + 66, W - MARGIN - (MARGIN + 66)
    blocks = []
    for ex in session["exercises"]:
        name_lines = _wrap(draw, ex["name"].upper(), name_font, max_w)
        detail_lines = _wrap(draw, ex["detail"], detail_font, max_w)
        blocks.append((name_lines, detail_lines, len(name_lines) * 34 + len(detail_lines) * 27))

    top, bottom = 590, 1105
    used = sum(b[2] for b in blocks)
    gap = min(48, max(18, (bottom - top - used) // max(1, len(blocks) - 1))) if len(blocks) > 1 else 0
    y = top
    for i, (name_lines, detail_lines, height) in enumerate(blocks, 1):
        draw.ellipse([MARGIN, y - 2, MARGIN + 44, y + 42], outline=accent, width=3)
        num = str(i)
        draw.text((MARGIN + 22 - _text_width(draw, num, font("black", 22)) / 2, y + 6), num,
                  font=font("black", 22), fill=WHITE)
        yy = y
        for line in name_lines:
            draw.text((text_x, yy), line, font=name_font, fill=WHITE)
            yy += 34
        for line in detail_lines:
            draw.text((text_x, yy + 2), line, font=detail_font, fill=MUTED)
            yy += 27
        y += height + gap

    # Footer ----------------------------------------------------------
    draw.line([(MARGIN, 1150), (W - MARGIN, 1150)], fill=(60, 70, 85), width=2)
    draw.text((MARGIN, 1172), BRAND_SLOGAN, font=font("display", 38), fill=WHITE)
    handle_font = font("semibold", 20)
    draw.text((W - MARGIN - _text_width(draw, BRAND_HANDLE, handle_font), 1188), BRAND_HANDLE,
              font=handle_font, fill=accent)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, quality=92)
    return out_path


def render_programme_card(programme: dict, out_path: Path | str) -> Path | None:
    """Card for the first main session of the week (or the first session).

    Returns None when the week has no PeakForm session (only club and matches).
    """
    sessions = programme["sessions"]
    if not sessions:
        return None
    main = next((s for s in sessions if s["kind"] == "seance"), sessions[0])
    return render_session_card(programme, main, out_path)
