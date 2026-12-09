"""Daily calorie target, macros and a simple weekly meal plan."""
from __future__ import annotations

from core import content as C

ACTIVITY_BASE = {"sedentaire": 1.3, "moderee": 1.45, "active": 1.6}
GOAL_FACTOR = {"perte": 0.85, "maintien": 1.0, "prise": 1.1}
PROTEIN_PER_KG = {"perte": 2.0, "maintien": 1.6, "prise": 1.8}
FAT_SHARE = 0.27


def bmr_mifflin(weight: float, height: float, age: int, sex: str) -> float:
    """Mifflin-St Jeor basal metabolic rate (kcal/day)."""
    base = 10 * weight + 6.25 * height - 5 * age
    return base - 161 if sex == "femme" else base + 5


def weekly_training_count(r: dict, programme: dict | None) -> int:
    if programme:
        return sum(1 for p in programme["planning"] if p["type"] != "repos")
    return len(r.get("jours_dispo") or [])


def build_nutrition(r: dict, programme: dict | None = None) -> dict:
    weight = float(r.get("poids", 75))
    height = float(r.get("taille", 175))
    age = int(r.get("age", 25))
    sex = r.get("sexe", "homme")
    goal = r.get("objectif_nutrition", "maintien")
    notes = []

    bmi = weight / (height / 100) ** 2
    if goal == "perte" and bmi < 18.5:
        goal = "maintien"
        notes.append("Ton IMC est déjà bas : le plan vise le maintien plutôt que la perte de poids.")

    trainings = weekly_training_count(r, programme)
    activity = ACTIVITY_BASE.get(r.get("activite", "moderee"), 1.45) + min(0.25, 0.05 * trainings)

    bmr = bmr_mifflin(weight, height, age, sex)
    calories = round(bmr * activity * GOAL_FACTOR[goal] / 10) * 10

    protein = round(PROTEIN_PER_KG[goal] * weight)
    fat = round(calories * FAT_SHARE / 9)
    carbs = max(0, round((calories - protein * 4 - fat * 9) / 4))

    meals_per_day = int(r.get("repas", 4))
    diet = "vegetarien" if r.get("vegetarien") == "oui" else "standard"
    slots = C.MEAL_ORDER.get(meals_per_day, C.MEAL_ORDER[4])
    week = []
    for d_index, day in enumerate(C.JOUR_KEYS):
        meals = []
        for s_index, slot in enumerate(slots):
            choices = C.MEALS[slot][diet]
            meals.append({
                "slot": C.MEALS[slot]["label"],
                "meal": choices[(d_index + s_index) % len(choices)],
            })
        week.append({"day": day, "label": C.JOUR_LABELS[day], "meals": meals})

    notes.append("Conseils généraux : ils ne remplacent pas l'avis d'un médecin ou d'un diététicien.")
    return {
        "calories": calories,
        "proteins": protein,
        "carbs": carbs,
        "fats": fat,
        "water_liters": round(weight * 0.035, 1),
        "bmr": round(bmr),
        "goal": goal,
        "meals_per_day": meals_per_day,
        "week": week,
        "notes": notes,
    }
