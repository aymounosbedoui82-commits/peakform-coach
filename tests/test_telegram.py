from channels.telegram_bot import menu_keyboard, prompt_keyboard
from core import flow


def test_multi_choice_keyboard_marks_selected_days():
    prompt = flow.build_prompt(flow.STEP_BY_ID["jours_dispo"], {}, ["mardi"])
    rows = prompt_keyboard(prompt).inline_keyboard
    labels = [b.text for row in rows for b in row]
    assert "✅ Mardi" in labels and "Lundi" in labels
    assert rows[-1][0].callback_data == "d:jours_dispo"


def test_number_question_has_no_keyboard():
    prompt = flow.build_prompt(flow.STEP_BY_ID["taille"], {})
    assert prompt_keyboard(prompt) is None


def test_menu_shows_programme_buttons_only_when_available():
    without = [b.callback_data for r in menu_keyboard(False).inline_keyboard for b in r]
    with_prog = [b.callback_data for r in menu_keyboard(True).inline_keyboard for b in r]
    assert "m:pdf" not in without and "m:pdf" in with_prog


def test_prompts_are_valid_telegram_html():
    """Every '&' or '<' coming from content must be escaped for parse_mode=HTML."""
    import re
    for disc in ("football", "padel", "fitness"):
        r = {"discipline": disc, "blessure": "oui", "club": "oui", "lieu": "cardio"}
        for step in flow.STEPS:
            text = flow.build_prompt(step, r).text
            stripped = re.sub(r"</?(b|i)>", "", text)
            assert "<" not in stripped and not re.search(r"&(?!amp;|lt;|gt;)", stripped), text
