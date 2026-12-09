"""Flask app: ManyChat webhook (Instagram / Messenger / WhatsApp) and a small REST API.

ManyChat setup (Instagram example):
  1. A Default Reply / keyword flow sends an External Request or Dynamic Block to
     POST {PUBLIC_BASE_URL}/manychat/webhook with the JSON body
     {"subscriber_id": "{{user_id}}", "text": "{{last_input_text}}", "first_name": "{{first_name}}"}
     and the header X-PeakForm-Secret: <MANYCHAT_SECRET>.
  2. Create a node named like MANYCHAT_REPLY_NODE ("PeakForm Input") that waits for the
     user's reply and calls the same Dynamic Block again. Quick replies point to it.
"""
from __future__ import annotations

import hmac
import secrets
import textwrap
from functools import wraps
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

from config import BRAND_NAME, Settings
from core import flow
from core.coach import Coach
from core.engine import build_programme
from core.nutrition import build_nutrition
from core.report import programme_messages, to_plain
from render.card import render_programme_card
from render.pdf import export_pdf
from storage.database import Database

RESTART_WORDS = {"start", "/start", "menu", "recommencer"}
MAX_TEXT = 900  # Instagram DMs are limited to 1000 characters


def _chunks(text: str, limit: int = MAX_TEXT) -> list[str]:
    parts, current = [], ""
    for paragraph in text.split("\n"):
        pieces = textwrap.wrap(paragraph, limit) or [""]
        for piece in pieces:
            if len(current) + len(piece) + 1 > limit:
                parts.append(current.rstrip())
                current = ""
            current += piece + "\n"
    if current.strip():
        parts.append(current.rstrip())
    return parts


def create_app(settings: Settings, db: Database | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False
    db = db or Database(settings.db_path)
    coach = Coach(db)
    files_dir = Path(settings.output_dir) / "public"
    files_dir.mkdir(parents=True, exist_ok=True)

    def check_secret(header: str, expected: str) -> None:
        if expected and not hmac.compare_digest(request.headers.get(header, ""), expected):
            abort(401)

    def api_key_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            check_secret("X-API-Key", settings.api_key)
            return view(*args, **kwargs)
        return wrapper

    def public_url(name: str) -> str:
        return f"{settings.public_base_url}/files/{name}"

    # ---------------------------------------------------------- ManyChat
    def manychat_response(texts: list[str], prompt: flow.Prompt | None = None,
                          image_url: str | None = None) -> dict:
        messages = []
        for text in texts:
            messages += [{"type": "text", "text": chunk} for chunk in _chunks(to_plain(text))]
        if image_url:
            messages.insert(0, {"type": "image", "url": image_url})
        quick_replies = []
        if prompt and prompt.step.kind == "choice" and settings.manychat_channel in ("instagram",
                                                                                     "facebook"):
            quick_replies = [{"type": "node", "caption": o.caption,
                              "target": settings.manychat_reply_node} for o in prompt.options[:11]]
        return {"version": "v2", "content": {
            "type": settings.manychat_channel,
            "messages": messages[:10],
            "actions": [],
            "quick_replies": quick_replies,
        }}

    def finished_payload(finished: dict) -> dict:
        programme, nutrition = finished["programme"], finished["nutrition"]
        texts = programme_messages(programme, nutrition)
        image_url = None
        if settings.public_base_url:
            token = secrets.token_urlsafe(12)
            if render_programme_card(programme, files_dir / f"{token}.jpg"):
                image_url = public_url(f"{token}.jpg")
            export_pdf(programme, nutrition, files_dir / f"{token}.pdf")
            texts.append(f"📄 Ton PDF complet : {public_url(token + '.pdf')}")
        texts.append("Écris « start » pour refaire le questionnaire.")
        return manychat_response(texts, image_url=image_url)

    @app.post("/manychat/webhook")
    def manychat_webhook():
        check_secret("X-PeakForm-Secret", settings.manychat_secret)
        data = request.get_json(silent=True) or {}
        subscriber = str(data.get("subscriber_id") or data.get("user_id") or "").strip()
        if not subscriber:
            return jsonify({"error": "subscriber_id is required"}), 400
        text = str(data.get("text") or data.get("last_input_text") or "").strip()
        key = f"mc:{subscriber}"
        db.ensure_user(key, "manychat", str(data.get("first_name") or ""))

        if text.lower() in RESTART_WORDS or not coach.in_progress(key):
            prompt = coach.start(key, numbered=True)
            intro = (f"🏔️ Bienvenue sur {BRAND_NAME} ! Réponds à quelques questions et je crée "
                     "ton programme d'entraînement et de nutrition. Réponds avec le numéro ou le texte.")
            return jsonify(manychat_response([intro, prompt.text], prompt))

        result = coach.answer_text(key, text, numbered=True)
        if result.finished:
            return jsonify(finished_payload(result.finished))
        texts = [f"⚠️ {result.error}"] if result.error else []
        texts.append(result.prompt.text)
        return jsonify(manychat_response(texts, result.prompt))

    # --------------------------------------------------------- REST API
    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": BRAND_NAME})

    @app.post("/api/programme")
    @api_key_required
    def api_generate():
        """Stateless generator: send all answers, get the programme and nutrition back."""
        responses = (request.get_json(silent=True) or {}).get("responses", {})
        missing = [s.id for s in flow.STEPS if s.when(responses) and s.id not in responses]
        if missing:
            return jsonify({"error": "missing answers", "missing": missing}), 422
        programme = build_programme(responses)
        return jsonify({"programme": programme, "nutrition": build_nutrition(responses, programme)})

    @app.get("/api/users/<user_key>/programme")
    @api_key_required
    def api_latest(user_key: str):
        latest = db.latest_programme(user_key)
        if not latest:
            return jsonify({"error": "not found"}), 404
        return jsonify(latest)

    @app.delete("/api/users/<user_key>")
    @api_key_required
    def api_delete(user_key: str):
        db.delete_user(user_key)
        return jsonify({"deleted": user_key})

    @app.get("/api/stats")
    @api_key_required
    def api_stats():
        return jsonify(db.stats())

    @app.get("/files/<path:name>")
    def files(name: str):
        return send_from_directory(files_dir, name)

    return app
