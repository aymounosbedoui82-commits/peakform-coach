"""Platform-independent questionnaire.

The same step list drives the Telegram bot and the ManyChat webhook
(Instagram, Messenger, WhatsApp). Each channel only renders the current
step and sends the answer back here, so the logic lives in one place.
"""
from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Callable, Optional

from core import content as C

Responses = dict


def _always(_: Responses) -> bool:
    return True


def _team(r: Responses) -> bool:
    return r.get("discipline") in ("football", "futsal")


def _not_fitness(r: Responses) -> bool:
    return r.get("discipline") != "fitness"


@dataclass(frozen=True)
class Step:
    id: str
    kind: str  # "choice", "multi" or "number"
    question: str  # may contain <b>…</b>
    options: Callable[[Responses], list[C.Option]] | None = None
    when: Callable[[Responses], bool] = _always
    minimum: float = 0
    maximum: float = 0
    unit: str = ""
    example: str = ""
    min_selected: int = 0
    hint: str = ""


def _fixed(options: list[C.Option]) -> Callable[[Responses], list[C.Option]]:
    return lambda _r: options


def _postes(r: Responses) -> list[C.Option]:
    return C.POSTES.get(r.get("discipline", ""), [])


def _styles(r: Responses) -> list[C.Option]:
    disc = r.get("discipline")
    if disc == "padel":
        return C.STYLES["padel"]
    if disc == "fitness":
        return C.STYLES["fitness"]
    return C.STYLES["team"]


def _free_days(r: Responses) -> list[C.Option]:
    """Days not already taken by club training or matches."""
    taken = set(r.get("jours_club") or []) | set(r.get("jours_match") or [])
    return [o for o in C.JOURS if o.key not in taken]


def _lateralite_question(r: Responses) -> str:
    return "pied fort" if _team(r) else "main forte"


STEPS: list[Step] = [
    Step("discipline", "choice", "🏅 <b>Quel sport pratiques-tu ?</b>", _fixed(C.DISCIPLINES)),
    Step("sexe", "choice", "👤 <b>Tu es…</b>", _fixed(C.SEXES)),
    Step("taille", "number", "📏 <b>Quelle est ta taille ?</b>", minimum=120, maximum=230,
         unit="cm", example="178"),
    Step("poids", "number", "⚖️ <b>Quel est ton poids ?</b>", minimum=35, maximum=200,
         unit="kg", example="75"),
    Step("age", "number", "🎂 <b>Quel âge as-tu ?</b>", minimum=14, maximum=80,
         unit="ans", example="27"),
    Step("lateralite", "choice", "🧭 <b>Quel est ton côté fort ?</b>", _fixed(C.LATERALITES),
         when=_not_fitness, hint="Utile pour équilibrer le travail gauche / droite."),
    Step("poste", "choice", "📍 <b>Quel est ton poste ?</b>", _postes, when=_not_fitness),
    Step("style", "choice", "🎭 <b>Quel profil te ressemble le plus ?</b>", _styles),
    Step("niveau", "choice", "📊 <b>Quel est ton niveau ?</b>", _fixed(C.NIVEAUX)),
    Step("objectif_cycle", "choice", "🚀 <b>Ta priorité pour les 4 prochaines semaines ?</b>",
         _fixed(C.OBJECTIFS_CYCLE)),
    Step("recuperation", "choice", "💤 <b>Comment te sens-tu au réveil en ce moment ?</b>",
         _fixed(C.RECUPERATION)),
    Step("ressenti", "choice", "🔋 <b>Et après tes séances ?</b>", _fixed(C.RESSENTI)),
    Step("blessure", "choice", "🩹 <b>As-tu eu une blessure ces 12 derniers mois ?</b>",
         _fixed(C.OUI_NON)),
    Step("zone_blessure", "choice", "📌 <b>Quelle zone était touchée ?</b>",
         _fixed(C.ZONES_BLESSURE), when=lambda r: r.get("blessure") == "oui"),
    Step("club", "choice", "🏟️ <b>Joues-tu en club ou en compétition ?</b>", _fixed(C.OUI_NON),
         when=_not_fitness),
    Step("jours_club", "multi", "🏟️ <b>Quels jours as-tu entraînement avec ton club ?</b>",
         _fixed(C.JOURS), when=lambda r: r.get("club") == "oui"),
    Step("jours_match", "multi", "🏆 <b>Quels jours joues-tu tes matchs ?</b>",
         _fixed(C.JOURS), when=lambda r: r.get("club") == "oui"),
    Step("jours_dispo", "multi", "📅 <b>Quels jours veux-tu t'entraîner avec PeakForm ?</b>",
         _free_days, when=lambda r: bool(_free_days(r)), min_selected=1),
    Step("lieu", "choice", "🏠 <b>Où t'entraînes-tu le plus souvent ?</b>", _fixed(C.LIEUX)),
    Step("machine", "choice", "🏃 <b>Sur quelle machine ?</b>", _fixed(C.MACHINES),
         when=lambda r: r.get("lieu") == "cardio"),
    Step("activite", "choice", "🚶 <b>En dehors du sport, ta journée est plutôt…</b>",
         _fixed(C.ACTIVITES)),
    Step("objectif_nutrition", "choice", "🍎 <b>Ton objectif côté nutrition ?</b>",
         _fixed(C.OBJECTIFS_NUTRITION)),
    Step("repas", "choice", "🍽️ <b>Combien de repas par jour te conviennent ?</b>", _fixed(C.REPAS)),
    Step("vegetarien", "choice", "🥦 <b>Es-tu végétarien ?</b>", _fixed(C.OUI_NON)),
]
STEP_BY_ID = {s.id: s for s in STEPS}


# ------------------------------------------------------------- navigation
def first_step() -> Step:
    return STEPS[0]


def next_step(responses: Responses, current_id: Optional[str]) -> Optional[Step]:
    start = 0 if current_id is None else [s.id for s in STEPS].index(current_id) + 1
    for step in STEPS[start:]:
        if step.when(responses):
            return step
    return None


def progress(responses: Responses, step_id: str) -> tuple[int, int]:
    """Return (position, total) of the step among the steps that apply."""
    applicable = [s.id for s in STEPS if s.when(responses) or s.id == step_id]
    return applicable.index(step_id) + 1, len(applicable)


def options_for(step: Step, responses: Responses) -> list[C.Option]:
    return step.options(responses) if step.options else []


# --------------------------------------------------------------- prompts
@dataclass
class Prompt:
    step: Step
    text: str
    options: list[C.Option] = field(default_factory=list)
    selected: list[str] = field(default_factory=list)


def build_prompt(step: Step, responses: Responses, selected: Optional[list[str]] = None,
                 numbered: bool = False) -> Prompt:
    pos, total = progress(responses, step.id)
    question = step.question
    if step.id == "lateralite":
        question = f"🧭 <b>Quel est ton côté fort ({_lateralite_question(responses)}) ?</b>"
    lines = [f"<i>Question {pos}/{total}</i>", "", question]
    if step.hint:
        lines.append(step.hint)
    options = options_for(step, responses)
    if step.kind == "number":
        lines.append(f"Réponds par un nombre en {step.unit}. Exemple : {step.example}")
    elif step.kind == "multi":
        lines.append("Coche un ou plusieurs jours, puis valide." if not numbered else
                     "Écris les jours séparés par des virgules (ex : lundi, jeudi)"
                     + (" ou « aucun »." if step.min_selected == 0 else "."))
    if numbered and options and step.kind == "choice":
        lines.append("")
        for i, opt in enumerate(options, 1):
            lines.append(f"{i}. {html.escape(opt.label, quote=False)}"
                         + (f" — {html.escape(opt.desc, quote=False)}" if opt.desc else ""))
    elif options and step.kind == "choice" and any(o.desc for o in options):
        lines.append("")
        for opt in options:
            if opt.desc:
                lines.append(f"{html.escape(opt.label, quote=False)} : "
                             f"{html.escape(opt.desc, quote=False)}")
    return Prompt(step, "\n".join(lines), options, list(selected or []))


# --------------------------------------------------------------- answers
def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^\w\s/-]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


class AnswerError(ValueError):
    pass


def match_option(options: list[C.Option], text: str) -> Optional[C.Option]:
    raw = text.strip()
    if raw.isdigit() and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1]
    wanted = _norm(raw)
    if not wanted:
        return None
    for opt in options:
        if wanted in (_norm(opt.key), _norm(opt.label), _norm(opt.short), _norm(opt.caption)):
            return opt
    if len(wanted) < 3:
        return None
    for opt in options:  # tolerate truncated captions or extra words
        caption = _norm(opt.caption)
        if _norm(opt.label).startswith(wanted) or (caption and wanted.startswith(caption)):
            return opt
    return None


def parse_number(step: Step, text: str) -> float:
    cleaned = text.strip().lower().replace(",", ".")
    cleaned = re.sub(r"[a-z\s]", "", cleaned)
    try:
        value = float(cleaned)
    except ValueError:
        raise AnswerError(f"Merci d'écrire un nombre (exemple : {step.example}).")
    if step.id == "taille" and value < 3:  # "1.78" meters
        value *= 100
    if not step.minimum <= value <= step.maximum:
        raise AnswerError(
            f"La valeur doit être entre {step.minimum:g} et {step.maximum:g} {step.unit}."
        )
    return round(value) if step.id == "age" else round(value, 1)


def parse_days(text: str) -> list[str]:
    norm = _norm(text)
    if norm in ("aucun", "aucune", "rien", "0", "non"):
        return []
    found: list[str] = []
    for token in re.split(r"[\s,;/]+", norm):
        if token.isdigit() and 1 <= int(token) <= 7:
            key = C.JOUR_KEYS[int(token) - 1]
        else:
            key = next((k for k in C.JOUR_KEYS if token and k.startswith(token[:3])), None)
        if key and key not in found:
            found.append(key)
    if not found:
        raise AnswerError("Je n'ai pas reconnu les jours. Exemple : lundi, mercredi, samedi")
    return sorted(found, key=C.JOUR_KEYS.index)


def parse_answer(step: Step, responses: Responses, text: str):
    """Turn a free-text answer into a stored value, or raise AnswerError."""
    if step.kind == "number":
        return parse_number(step, text)
    if step.kind == "multi":
        allowed = {o.key for o in options_for(step, responses)}
        days = [d for d in parse_days(text) if d in allowed]
        if len(days) < step.min_selected:
            raise AnswerError("Choisis au moins un jour libre (hors club et matchs).")
        return days
    option = match_option(options_for(step, responses), text)
    if option is None:
        raise AnswerError("Choisis une des réponses proposées.")
    return option.key


def apply_answer(responses: Responses, step: Step, value) -> Responses:
    updated = dict(responses)
    updated[step.id] = value
    # Answers that no longer apply (user went back and changed a branch) are dropped.
    for s in STEPS:
        if s.id in updated and not s.when(updated):
            updated.pop(s.id)
    return updated


def is_complete(responses: Responses) -> bool:
    return all(s.id in responses for s in STEPS if s.when(responses))
