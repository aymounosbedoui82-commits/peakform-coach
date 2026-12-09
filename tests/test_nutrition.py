from core.nutrition import bmr_mifflin, build_nutrition

BASE = {"poids": 75, "taille": 178, "age": 24, "sexe": "homme", "activite": "moderee",
        "objectif_nutrition": "maintien", "repas": "4", "vegetarien": "non",
        "jours_dispo": ["lundi", "mercredi", "vendredi"]}


def test_mifflin_reference_values():
    assert bmr_mifflin(75, 178, 24, "homme") == 1747.5
    assert bmr_mifflin(60, 165, 30, "femme") == 1320.25


def test_macros_add_up_to_calories():
    n = build_nutrition(BASE)
    total = n["proteins"] * 4 + n["carbs"] * 4 + n["fats"] * 9
    assert abs(total - n["calories"]) < 25


def test_goals_change_calories():
    loss = build_nutrition(BASE | {"objectif_nutrition": "perte"})["calories"]
    keep = build_nutrition(BASE)["calories"]
    gain = build_nutrition(BASE | {"objectif_nutrition": "prise"})["calories"]
    assert loss < keep < gain


def test_vegetarian_week_has_no_meat_or_fish():
    n = build_nutrition(BASE | {"vegetarien": "oui", "repas": "5"})
    meals = " ".join(m["meal"].lower() for day in n["week"] for m in day["meals"])
    for word in ("poulet", "bœuf", "dinde", "saumon", "thon", "cabillaud"):
        assert word not in meals
    assert len(n["week"]) == 7 and len(n["week"][0]["meals"]) == 5


def test_no_weight_loss_plan_when_underweight():
    n = build_nutrition(BASE | {"poids": 52, "objectif_nutrition": "perte"})
    assert n["goal"] == "maintien"
