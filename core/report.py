"""Human-readable summaries shared by every channel (Telegram HTML or plain text)."""
from __future__ import annotations

import html
import re

from config import BRAND_NAME
from core import content as C
from core.engine import PLANNING_LABELS

OBJECTIF_LABELS = {o.key: o.label for o in C.OBJECTIFS_CYCLE}
LIEU_LABELS = {o.key: o.label for o in C.LIEUX}
NUTRITION_GOAL_LABELS = {o.key: o.label for o in C.OBJECTIFS_NUTRITION}


def e(text) -> str:
    return html.escape(str(text), quote=False)


def programme_messages(programme: dict, nutrition: dict) -> list[str]:
    """Return Telegram-ready HTML messages (each under Telegram's 4096 limit)."""
    head = [
        f"{programme['zone_emoji']} <b>{BRAND_NAME} — Zone {e(programme['zone'])}</b>",
        f"<i>{e(programme['zone_focus'])}</i> · RPE {e(programme['rpe'])}",
        e(programme["zone_desc"]),
        "",
        f"<b>Sport :</b> {e(C.DISCIPLINE_LABELS.get(programme['discipline'], ''))}",
        f"<b>Lieu :</b> {e(LIEU_LABELS.get(programme['lieu'], ''))}",
        f"<b>Priorité :</b> {e(OBJECTIF_LABELS.get(programme['objectif_cycle'], ''))}",
        "",
        "📅 <b>Ta semaine</b>",
    ]
    for p in programme["planning"]:
        head.append(f"• {e(p['label'])} : {e(PLANNING_LABELS[p['type']])}")
    for note in programme["notes"]:
        head.append(f"\nℹ️ {e(note)}")

    sessions = ["🏋️ <b>Tes séances</b>"]
    for s in programme["sessions"]:
        z = C.ZONES[s["zone"]]
        sessions.append(f"\n{z['emoji']} <b>{e(s['day_label'])} — {e(s['title'])}</b>")
        sessions.append(f"<i>Échauffement {e(s['warmup'].lower())}</i>")
        for i, ex in enumerate(s["exercises"], 1):
            sessions.append(f"{i}. <b>{e(ex['name'])}</b> — {e(ex['detail'])}")

    food = [
        "🍎 <b>Ta nutrition</b>",
        f"Objectif : {e(NUTRITION_GOAL_LABELS.get(nutrition['goal'], ''))}",
        f"🔥 {nutrition['calories']} kcal / jour",
        f"💪 Protéines {nutrition['proteins']} g · 🍞 Glucides {nutrition['carbs']} g · "
        f"🥑 Lipides {nutrition['fats']} g",
        f"💧 Eau : environ {nutrition['water_liters']} L / jour",
        "",
        "<b>Exemple de journée</b>",
    ]
    for meal in nutrition["week"][0]["meals"]:
        food.append(f"• {e(meal['slot'])} : {e(meal['meal'])}")
    food.append("\nLe plan complet sur 7 jours est dans le PDF.")
    for note in nutrition["notes"]:
        food.append(f"ℹ️ <i>{e(note)}</i>")

    return ["\n".join(head), "\n".join(sessions), "\n".join(food)]


def to_plain(text: str) -> str:
    """Strip the small HTML subset we use, for channels without formatting."""
    return html.unescape(re.sub(r"</?(b|i)>", "", text))
