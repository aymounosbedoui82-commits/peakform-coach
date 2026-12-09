"""Turns questionnaire answers into an intensity zone and a weekly programme."""
from __future__ import annotations

from core import content as C

MAX_SESSIONS = 4


# ------------------------------------------------------------------ zone
def compute_zone(r: dict) -> str:
    """Pick one of the five intensity zones from fatigue, injuries and goals."""
    if r.get("blessure") == "oui":
        return "Bleu"
    if r.get("ressenti") == "epuise" or r.get("recuperation") == "mauvaise":
        return "Bleu"
    if r.get("ressenti") == "lourd" or r.get("recuperation") == "moyenne":
        return "Vert"

    goal, level = r.get("objectif_cycle"), r.get("niveau")
    if goal == "sante":
        zone = "Vert" if level == "debutant" else "Jaune"
    elif goal == "progression":
        zone = "Rouge" if level == "avance" else "Orange"
    else:  # performance
        zone = "Orange"

    if level == "debutant" and C.ZONE_ORDER.index(zone) > C.ZONE_ORDER.index("Jaune"):
        zone = "Jaune"  # beginners never start with maximal loads
    return zone


# --------------------------------------------------------------- helpers
def category(discipline: str) -> str:
    if discipline in ("football", "futsal"):
        return "team"
    return discipline if discipline in ("padel", "fitness") else "team"


def exercise_pool(lieu: str, discipline: str) -> list[str]:
    if lieu == "maison":
        return C.EXERCISES[("maison", "all")]
    key = ("exterieur" if lieu == "exterieur" else "salle", category(discipline))
    return C.EXERCISES[key]


def _sets_for(zone: str, level: str) -> int:
    sets = C.ZONES[zone]["sets"]
    if level == "debutant":
        sets -= 1
    elif level == "avance" and zone in ("Orange", "Rouge"):
        sets += 1
    return max(2, sets)


def _strength_items(pool: list[str], offset: int, count: int, zone: str, level: str) -> list[dict]:
    z = C.ZONES[zone]
    sets = _sets_for(zone, level)
    picked = [pool[(offset + i) % len(pool)] for i in range(count)]
    return [{"name": name, "detail": f"{sets} séries × {z['reps']} | Repos {z['rest']}"}
            for name in picked]


def _cardio_items(machine: str, zone: str) -> list[dict]:
    title, protocol = C.CARDIO_PROTOCOLS[zone]
    machine_label = C.MACHINE_LABELS.get(machine, "Tapis")
    return [
        {"name": f"{machine_label} — {title}", "detail": f"{protocol} | {C.ZONES[zone]['cardio']}"},
        {"name": "Gainage planche", "detail": "3 séries × 40 sec | Repos 20 sec"},
        {"name": "Pont fessier", "detail": "3 séries × 15 reps | Repos 30 sec"},
        {"name": "Retour au calme", "detail": "5 min très facile + étirements"},
    ]


# ---------------------------------------------------------------- planning
def build_planning(r: dict) -> dict[str, str]:
    """Return {day: type} with type in match, club, seance, activation, recuperation, repos."""
    matches = set(r.get("jours_match") or [])
    club = set(r.get("jours_club") or []) - matches
    wanted = [d for d in (r.get("jours_dispo") or []) if d not in matches | club]

    planning = {d: "repos" for d in C.JOUR_KEYS}
    for d in club:
        planning[d] = "club"
    for d in matches:
        planning[d] = "match"

    for d in wanted[:MAX_SESSIONS]:
        i = C.JOUR_KEYS.index(d)
        before_match = C.JOUR_KEYS[(i + 1) % 7] in matches
        after_match = C.JOUR_KEYS[(i - 1) % 7] in matches
        if before_match:
            planning[d] = "activation"
        elif after_match:
            planning[d] = "recuperation"
        else:
            planning[d] = "seance"
    return planning


PLANNING_LABELS = {
    "match": "⚽ Match",
    "club": "🏟️ Club",
    "seance": "💪 Séance PeakForm",
    "activation": "⚡ Activation (veille de match)",
    "recuperation": "🧘 Récupération (lendemain de match)",
    "repos": "😴 Repos",
}


# --------------------------------------------------------------- programme
def build_session(r: dict, day: str, kind: str, zone: str, index: int) -> dict:
    lieu, level = r.get("lieu", "salle"), r.get("niveau", "intermediaire")
    discipline = r.get("discipline", "football")

    if kind == "activation":
        session_zone, count = "Vert", 3
        title = "Activation"
    elif kind == "recuperation":
        session_zone, count = "Bleu", 4
        title = "Récupération"
    else:
        session_zone, count = zone, 5
        title = C.ZONES[zone]["focus"]

    if session_zone == "Bleu":
        items = [{"name": name, "detail": C.RECOVERY_DETAILS[name]}
                 for name in C.RECOVERY_EXERCISES[:count]]
        if lieu == "cardio":
            machine = C.MACHINE_LABELS.get(r.get("machine", "tapis"), "Tapis")
            items[0] = {"name": f"{machine} — Récupération active",
                        "detail": C.CARDIO_PROTOCOLS["Bleu"][1]}
    elif lieu == "cardio":
        items = _cardio_items(r.get("machine", "tapis"), session_zone)[: count if count < 4 else 4]
    else:
        items = _strength_items(exercise_pool(lieu, discipline), index * count, count, session_zone, level)

    injury = r.get("zone_blessure")
    if injury:
        items = items[:-1] + [{"name": "Prévention", "detail": C.PREVENTION[injury]}]

    return {
        "day": day,
        "day_label": C.JOUR_LABELS[day],
        "kind": kind,
        "title": title,
        "zone": session_zone,
        "warmup": C.WARMUP[session_zone],
        "exercises": items,
    }


def build_programme(r: dict) -> dict:
    zone = compute_zone(r)
    planning = build_planning(r)
    training = [d for d in C.JOUR_KEYS if planning[d] in ("seance", "activation", "recuperation")]
    sessions = [build_session(r, d, planning[d], zone, i) for i, d in enumerate(training)]

    notes = []
    if not sessions:
        notes.append("Ta semaine est déjà remplie par le club et les matchs : pas de séance "
                     "en plus, garde ces jours libres pour récupérer.")
    if r.get("zone_blessure"):
        notes.append("Blessure récente : charges réduites et exercice de prévention ajouté. "
                     "Consulte un professionnel de santé si la douleur revient.")
    if len([d for d in r.get("jours_dispo", []) if planning.get(d) == "repos"]) > 0:
        notes.append(f"Maximum {MAX_SESSIONS} séances par semaine pour garder du temps de récupération.")

    z = C.ZONES[zone]
    return {
        "zone": zone,
        "zone_emoji": z["emoji"],
        "zone_focus": z["focus"],
        "zone_desc": z["desc"],
        "rpe": z["rpe"],
        "discipline": r.get("discipline"),
        "lieu": r.get("lieu"),
        "objectif_cycle": r.get("objectif_cycle"),
        "planning": [{"day": d, "label": C.JOUR_LABELS[d], "type": planning[d]} for d in C.JOUR_KEYS],
        "sessions": sessions,
        "notes": notes,
    }
