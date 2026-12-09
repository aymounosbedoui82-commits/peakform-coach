from conftest import FOOTBALL
from core import flow
from core.engine import build_planning, build_programme, compute_zone


def answers(**overrides):
    base = {"objectif_cycle": "performance", "niveau": "intermediaire", "recuperation": "bonne",
            "ressenti": "frais", "blessure": "non"}
    base.update(overrides)
    return base


def test_zones():
    assert compute_zone(answers()) == "Orange"
    assert compute_zone(answers(objectif_cycle="progression", niveau="avance")) == "Rouge"
    assert compute_zone(answers(objectif_cycle="progression", niveau="debutant")) == "Jaune"
    assert compute_zone(answers(objectif_cycle="sante")) == "Jaune"
    assert compute_zone(answers(ressenti="lourd")) == "Vert"
    assert compute_zone(answers(recuperation="mauvaise")) == "Bleu"
    assert compute_zone(answers(blessure="oui")) == "Bleu"


def full(raw):
    r = {}
    for step in flow.STEPS:
        if step.when(r) and step.id in raw:
            r[step.id] = flow.parse_answer(step, r, raw[step.id])
    return r


def test_match_week_gets_activation_and_recovery():
    r = full(FOOTBALL) | {"jours_dispo": ["vendredi", "dimanche", "mercredi"]}
    plan = build_planning(r)
    assert plan["samedi"] == "match"
    assert plan["vendredi"] == "activation"
    assert plan["dimanche"] == "recuperation"
    assert plan["mercredi"] == "seance"
    assert plan["mardi"] == "club"


def test_at_most_four_sessions():
    r = full(FOOTBALL) | {"club": "non", "jours_dispo": ["lundi", "mardi", "mercredi", "jeudi",
                                                       "vendredi", "samedi", "dimanche"]}
    r.pop("jours_club"), r.pop("jours_match")
    programme = build_programme(r)
    assert len(programme["sessions"]) == 4
    assert programme["notes"]


def test_injury_adds_prevention_exercise():
    r = full(FOOTBALL) | {"blessure": "oui", "zone_blessure": "genou"}
    programme = build_programme(r)
    assert programme["zone"] == "Bleu"
    for session in programme["sessions"]:
        assert session["exercises"][-1]["name"] == "Prévention"


def test_cardio_uses_chosen_machine():
    r = full(FOOTBALL) | {"lieu": "cardio", "machine": "velo"}
    session = build_programme(r)["sessions"][0]
    assert session["exercises"][0]["name"].startswith("Vélo")


def test_sessions_rotate_exercises():
    r = full(FOOTBALL) | {"club": "non", "jours_dispo": ["lundi", "mercredi"]}
    r.pop("jours_club"), r.pop("jours_match")
    a, b = build_programme(r)["sessions"]
    assert {e["name"] for e in a["exercises"]}.isdisjoint({e["name"] for e in b["exercises"]})


def test_recovery_sessions_use_gentle_exercises():
    r = full(FOOTBALL) | {"ressenti": "epuise", "lieu": "exterieur"}
    programme = build_programme(r)
    assert programme["zone"] == "Bleu"
    names = {e["name"] for s in programme["sessions"] if s["zone"] == "Bleu" for e in s["exercises"]}
    assert not names & {"Burpees", "Sprints 20 m", "Squat sauté", "Fentes sautées"}
    assert "Mobilité des hanches" in names


def test_week_full_of_club_and_matches_still_works(tmp_path):
    from render.card import render_programme_card
    from render.pdf import export_pdf
    from core.nutrition import build_nutrition
    r = full(FOOTBALL) | {"jours_club": ["lundi", "mardi", "mercredi", "jeudi"],
                          "jours_match": ["vendredi", "samedi", "dimanche"]}
    r.pop("jours_dispo")
    assert not flow.STEP_BY_ID["jours_dispo"].when(r)  # question skipped: no free day
    programme = build_programme(r)
    assert programme["sessions"] == [] and programme["notes"]
    assert render_programme_card(programme, tmp_path / "c.jpg") is None
    export_pdf(programme, build_nutrition(r, programme), tmp_path / "p.pdf")
