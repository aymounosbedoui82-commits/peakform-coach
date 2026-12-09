from core.coach import Coach


def test_progress_survives_a_restart(db):
    Coach(db).start("tg:9")
    Coach(db).answer_text("tg:9", "padel")
    restarted = Coach(db)  # new instance, same database
    assert restarted.current_prompt("tg:9").step.id == "sexe"


def test_buttons_toggle_and_confirm_days(db):
    coach = Coach(db)
    coach.start("tg:3")
    db.save_session("tg:3", "jours_dispo", {"discipline": "fitness"}, [])
    assert coach.confirm_multi("tg:3", "jours_dispo").error  # at least one day needed
    coach.toggle("tg:3", "jours_dispo", 0)
    coach.toggle("tg:3", "jours_dispo", 4)
    coach.toggle("tg:3", "jours_dispo", 0)  # untick monday
    result = coach.confirm_multi("tg:3", "jours_dispo")
    assert result.echo == "Vendredi"
    assert result.prompt.step.id == "lieu"


def test_old_buttons_are_ignored(db):
    coach = Coach(db)
    coach.start("tg:4")
    coach.choose("tg:4", "discipline", 0)
    result = coach.choose("tg:4", "discipline", 2)  # user taps an old message again
    assert result.error == "stale"
    assert result.prompt.step.id == "sexe"


def test_delete_user_removes_everything(db):
    coach = Coach(db)
    db.ensure_user("tg:5", "telegram")
    coach.start("tg:5")
    db.delete_user("tg:5")
    assert not coach.in_progress("tg:5")
    assert db.latest_programme("tg:5") is None
