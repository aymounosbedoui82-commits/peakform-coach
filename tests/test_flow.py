import pytest

from conftest import FITNESS, FOOTBALL, PADEL
from core import flow
from core.coach import Coach


@pytest.mark.parametrize("answers", [FOOTBALL, PADEL, FITNESS], ids=["football", "padel", "fitness"])
def test_every_path_reaches_a_programme(db, answers):
    coach = Coach(db)
    prompt = coach.start("tg:1")
    asked = []
    result = None
    while prompt is not None:
        asked.append(prompt.step.id)
        result = coach.answer_text("tg:1", answers[prompt.step.id])
        assert result.error is None, (prompt.step.id, result.error)
        prompt = result.prompt
    assert result.finished
    assert set(asked) == set(answers)  # exactly the questions that apply, no more
    assert db.latest_programme("tg:1")["programme"]["discipline"] == answers["discipline"]


def test_fitness_skips_team_questions(db):
    coach = Coach(db)
    prompt = coach.start("tg:2")
    seen = []
    while prompt:
        seen.append(prompt.step.id)
        prompt = coach.answer_text("tg:2", FITNESS[prompt.step.id]).prompt
    assert not {"lateralite", "poste", "club", "jours_club", "jours_match"} & set(seen)


def test_callback_data_fits_telegram_limit():
    responses_by_disc = [{"discipline": d, "blessure": "oui", "club": "oui", "lieu": "cardio"}
                         for d in ("football", "futsal", "padel", "fitness")]
    for responses in responses_by_disc:
        for step in flow.STEPS:
            for i, _ in enumerate(flow.options_for(step, responses)):
                assert len(f"a:{step.id}:{i}".encode()) <= 64
                assert len(f"t:{step.id}:{i}".encode()) <= 64


def test_captions_fit_manychat_limit():
    for disc in ("football", "futsal", "padel", "fitness"):
        for step in flow.STEPS:
            for opt in flow.options_for(step, {"discipline": disc}):
                assert 0 < len(opt.caption) <= 20


@pytest.mark.parametrize("text,expected", [("178", 178), ("1,78", 178), ("1.80 m", 180),
                                           ("175 cm", 175)])
def test_height_parsing(text, expected):
    assert flow.parse_number(flow.STEP_BY_ID["taille"], text) == expected


@pytest.mark.parametrize("text", ["abc", "300", "50"])
def test_height_rejects_bad_values(text):
    with pytest.raises(flow.AnswerError):
        flow.parse_number(flow.STEP_BY_ID["taille"], text)


def test_day_parsing():
    assert flow.parse_days("Samedi, lundi") == ["lundi", "samedi"]
    assert flow.parse_days("1 3 7") == ["lundi", "mercredi", "dimanche"]
    assert flow.parse_days("aucun") == []
    with pytest.raises(flow.AnswerError):
        flow.parse_days("demain")


def test_option_matching_accepts_number_label_and_caption():
    options = flow.options_for(flow.STEP_BY_ID["objectif_nutrition"], {})
    assert flow.match_option(options, "2").key == "maintien"
    assert flow.match_option(options, "Prendre du muscle").key == "prise"
    assert flow.match_option(options, "🔥 Perdre du poids").key == "perte"
    assert flow.match_option(options, "xyz") is None
    assert flow.match_option(options, "p") is None  # too short to guess


def test_changing_a_branch_drops_answers_that_no_longer_apply():
    r = {"discipline": "football", "club": "oui", "jours_club": ["mardi"], "poste": "milieu"}
    r = flow.apply_answer(r, flow.STEP_BY_ID["discipline"], "fitness")
    assert "jours_club" not in r and "poste" not in r


def test_progress_counts_only_applicable_steps():
    pos, total = flow.progress({"discipline": "fitness"}, "style")
    assert total < len(flow.STEPS)
    assert pos == 6


def test_training_days_exclude_club_and_match_days():
    r = {"discipline": "football", "club": "oui", "jours_club": ["mardi", "jeudi"],
         "jours_match": ["samedi"]}
    step = flow.STEP_BY_ID["jours_dispo"]
    keys = [o.key for o in flow.options_for(step, r)]
    assert "mardi" not in keys and "samedi" not in keys and "lundi" in keys
    assert flow.parse_answer(step, r, "mardi, lundi") == ["lundi"]
    with pytest.raises(flow.AnswerError):
        flow.parse_answer(step, r, "mardi, jeudi")
