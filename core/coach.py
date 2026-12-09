"""Conversation service shared by all channels.

Channels (Telegram, ManyChat…) call these methods with a user key such as
"tg:123" or "mc:456" and only take care of displaying the result.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core import flow
from core.engine import build_programme
from core.nutrition import build_nutrition
from storage.database import Database


@dataclass
class Result:
    prompt: Optional[flow.Prompt] = None
    error: Optional[str] = None
    finished: Optional[dict] = None  # {"programme": …, "nutrition": …, "responses": …}
    echo: Optional[str] = None  # short confirmation of the answer just given


class Coach:
    def __init__(self, db: Database):
        self.db = db

    # -------------------------------------------------------------- state
    def start(self, user_key: str, numbered: bool = False) -> flow.Prompt:
        step = flow.first_step()
        self.db.save_session(user_key, step.id, {}, [])
        return flow.build_prompt(step, {}, numbered=numbered)

    def current_prompt(self, user_key: str, numbered: bool = False) -> Optional[flow.Prompt]:
        s = self.db.get_session(user_key)
        if not s["step"]:
            return None
        step = flow.STEP_BY_ID[s["step"]]
        return flow.build_prompt(step, s["responses"], s["selection"], numbered=numbered)

    def in_progress(self, user_key: str) -> bool:
        return self.db.get_session(user_key)["step"] is not None

    # ------------------------------------------------------------ answers
    def answer_text(self, user_key: str, text: str, numbered: bool = False) -> Result:
        s = self.db.get_session(user_key)
        if not s["step"]:
            return Result(error="no_session")
        step = flow.STEP_BY_ID[s["step"]]
        try:
            value = flow.parse_answer(step, s["responses"], text)
        except flow.AnswerError as exc:
            return Result(prompt=flow.build_prompt(step, s["responses"], s["selection"], numbered),
                          error=str(exc))
        return self._advance(user_key, step, s["responses"], value, numbered)

    def choose(self, user_key: str, step_id: str, index: int) -> Result:
        """A button press on a single-choice question."""
        s = self.db.get_session(user_key)
        if s["step"] != step_id:
            return Result(prompt=self.current_prompt(user_key), error="stale")
        step = flow.STEP_BY_ID[step_id]
        options = flow.options_for(step, s["responses"])
        if not 0 <= index < len(options):
            return Result(prompt=self.current_prompt(user_key), error="stale")
        return self._advance(user_key, step, s["responses"], options[index].key)

    def toggle(self, user_key: str, step_id: str, index: int) -> Result:
        """Tick or untick a day on a multi-choice question."""
        s = self.db.get_session(user_key)
        if s["step"] != step_id:
            return Result(prompt=self.current_prompt(user_key), error="stale")
        step = flow.STEP_BY_ID[step_id]
        options = flow.options_for(step, s["responses"])
        if not 0 <= index < len(options):
            return Result(prompt=self.current_prompt(user_key), error="stale")
        key = options[index].key
        selection = list(s["selection"])
        selection.remove(key) if key in selection else selection.append(key)
        self.db.save_session(user_key, step_id, s["responses"], selection)
        return Result(prompt=flow.build_prompt(step, s["responses"], selection))

    def confirm_multi(self, user_key: str, step_id: str) -> Result:
        s = self.db.get_session(user_key)
        if s["step"] != step_id:
            return Result(prompt=self.current_prompt(user_key), error="stale")
        step = flow.STEP_BY_ID[step_id]
        if len(s["selection"]) < step.min_selected:
            return Result(prompt=flow.build_prompt(step, s["responses"], s["selection"]),
                          error="Choisis au moins un jour.")
        days = sorted(s["selection"], key=flow.C.JOUR_KEYS.index)
        return self._advance(user_key, step, s["responses"], days)

    # ----------------------------------------------------------- internal
    def _advance(self, user_key: str, step: flow.Step, responses: dict, value,
                 numbered: bool = False) -> Result:
        responses = flow.apply_answer(responses, step, value)
        echo = self._echo(step, responses, value)
        nxt = flow.next_step(responses, step.id)
        if nxt is None:
            programme = build_programme(responses)
            nutrition = build_nutrition(responses, programme)
            self.db.save_programme(user_key, responses, programme, nutrition)
            self.db.clear_session(user_key)
            return Result(echo=echo, finished={
                "programme": programme, "nutrition": nutrition, "responses": responses})
        self.db.save_session(user_key, nxt.id, responses, [])
        return Result(prompt=flow.build_prompt(nxt, responses, numbered=numbered), echo=echo)

    @staticmethod
    def _echo(step: flow.Step, responses: dict, value) -> str:
        if step.kind == "number":
            return f"{value:g} {step.unit}"
        if step.kind == "multi":
            return ", ".join(flow.C.JOUR_LABELS[d] for d in value) or "Aucun"
        option = next((o for o in flow.options_for(step, responses) if o.key == value), None)
        return option.label if option else str(value)
