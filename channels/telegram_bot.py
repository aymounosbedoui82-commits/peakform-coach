"""Telegram channel: inline-keyboard questionnaire, programme card, PDF export."""
from __future__ import annotations

import asyncio
import html
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction, ParseMode
from telegram.error import BadRequest, NetworkError
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from config import BRAND_NAME, Settings
from core.coach import Coach, Result
from core.flow import Prompt
from core.report import programme_messages
from render.card import render_programme_card
from render.pdf import export_pdf
from storage.database import Database

log = logging.getLogger(__name__)
TIMEOUT = 30.0

WELCOME = (
    f"🏔️ <b>Bienvenue sur {BRAND_NAME}, {{name}} !</b>\n\n"
    "Je crée ton programme d'entraînement et de nutrition personnalisé "
    "en quelques questions :\n"
    "• 🏋️ séances adaptées à ton sport, ton poste et ta fatigue\n"
    "• 🍎 calories, macros et menus sur 7 jours\n"
    "• 🖼️ une fiche séance à partager et un PDF complet\n\n"
    "⚡ <b>On commence ?</b>"
)
ABOUT = (
    f"🏔️ <b>{BRAND_NAME}</b>\n\n"
    "Tes réponses placent chaque séance dans une des 5 zones d'intensité :\n"
    "🔴 Rouge — puissance &amp; vitesse\n"
    "🟠 Orange — force &amp; densité\n"
    "🟡 Jaune — endurance de force\n"
    "🟢 Vert — fondations &amp; technique\n"
    "🔵 Bleu — récupération &amp; prévention\n\n"
    "Fatigue, blessures récentes, niveau et jours de match sont pris en compte "
    "pour éviter le surentraînement.\n\n"
    "<i>Projet de démonstration — les conseils sont généraux et ne remplacent pas "
    "un professionnel de santé.</i>"
)


def user_key(update: Update) -> str:
    return f"tg:{update.effective_user.id}"


def menu_keyboard(has_programme: bool) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton("🚀 Créer mon programme", callback_data="m:start")]]
    if has_programme:
        rows += [
            [InlineKeyboardButton("📊 Mon programme", callback_data="m:prog"),
             InlineKeyboardButton("📄 PDF", callback_data="m:pdf")],
            [InlineKeyboardButton("🖼️ Ma fiche séance", callback_data="m:card")],
        ]
    rows += [
        [InlineKeyboardButton("ℹ️ Les 5 zones", callback_data="m:about")],
        [InlineKeyboardButton("🗑️ Supprimer mes données", callback_data="m:delete")],
    ]
    return InlineKeyboardMarkup(rows)


def prompt_keyboard(prompt: Prompt) -> InlineKeyboardMarkup | None:
    step = prompt.step
    if step.kind == "number":
        return None
    if step.kind == "multi":
        rows, row = [], []
        for i, opt in enumerate(prompt.options):
            mark = "✅ " if opt.key in prompt.selected else ""
            row.append(InlineKeyboardButton(f"{mark}{opt.label}", callback_data=f"t:{step.id}:{i}"))
            if len(row) == 2:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        label = "✔️ Valider" if prompt.selected or step.min_selected else "✔️ Aucun / Valider"
        rows.append([InlineKeyboardButton(label, callback_data=f"d:{step.id}")])
        return InlineKeyboardMarkup(rows)
    per_row = 2 if all(len(o.label) <= 16 for o in prompt.options) else 1
    buttons = [InlineKeyboardButton(o.label, callback_data=f"a:{step.id}:{i}")
               for i, o in enumerate(prompt.options)]
    return InlineKeyboardMarkup([buttons[i:i + per_row] for i in range(0, len(buttons), per_row)])


class TelegramChannel:
    def __init__(self, settings: Settings, db: Database):
        self.settings = settings
        self.db = db
        self.coach = Coach(db)

    # ----------------------------------------------------------- helpers
    async def send_prompt(self, message, prompt: Prompt, error: str | None = None) -> None:
        text = prompt.text if not error else f"⚠️ {error}\n\n{prompt.text}"
        await message.reply_text(text, parse_mode=ParseMode.HTML,
                                 reply_markup=prompt_keyboard(prompt))

    async def handle_result(self, update: Update, context, result: Result) -> None:
        message = update.effective_message
        if result.error == "stale":
            if result.prompt:
                await self.send_prompt(message, result.prompt)
            return
        if result.finished:
            await self.deliver_programme(update, context, result.finished)
        elif result.prompt:
            await self.send_prompt(message, result.prompt, result.error)

    async def deliver_programme(self, update: Update, context, finished: dict) -> None:
        chat_id = update.effective_chat.id
        await self._typing(context, chat_id, ChatAction.UPLOAD_PHOTO)
        programme, nutrition = finished["programme"], finished["nutrition"]
        path = await asyncio.to_thread(render_programme_card, programme,
                                       self.settings.output_dir / f"card_{chat_id}.jpg")
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📄 Recevoir le PDF", callback_data="m:pdf")],
            [InlineKeyboardButton("🏠 Menu", callback_data="m:menu")],
        ])
        caption = (f"✅ <b>Ton programme est prêt !</b>\n{programme['zone_emoji']} "
                   f"Zone {programme['zone']} — {html.escape(programme['zone_focus'])}")
        if path:
            with open(path, "rb") as photo:
                await context.bot.send_photo(chat_id, photo, caption=caption,
                                             parse_mode=ParseMode.HTML)
            path.unlink(missing_ok=True)
        else:
            await context.bot.send_message(chat_id, caption, parse_mode=ParseMode.HTML)
        messages = programme_messages(programme, nutrition)
        for i, text in enumerate(messages):
            await context.bot.send_message(
                chat_id, text, parse_mode=ParseMode.HTML,
                reply_markup=keyboard if i == len(messages) - 1 else None)

    @staticmethod
    async def _typing(context, chat_id, action=ChatAction.TYPING) -> None:
        try:
            await context.bot.send_chat_action(chat_id, action)
        except NetworkError:
            pass

    @staticmethod
    async def _close_question(query, answer: str) -> None:
        """Replace the buttons of an answered question with the chosen answer."""
        try:
            await query.edit_message_text(
                f"{query.message.text_html}\n\n➡️ <b>{html.escape(answer, quote=False)}</b>",
                                          parse_mode=ParseMode.HTML)
        except BadRequest:
            pass

    # ---------------------------------------------------------- commands
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        self.db.ensure_user(user_key(update), "telegram", user.first_name or "")
        has_programme = self.db.latest_programme(user_key(update)) is not None
        await update.message.reply_text(
            WELCOME.format(name=user.first_name or "champion"), parse_mode=ParseMode.HTML,
            reply_markup=menu_keyboard(has_programme))

    async def cmd_cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        self.db.clear_session(user_key(update))
        has_programme = self.db.latest_programme(user_key(update)) is not None
        await update.message.reply_text("Questionnaire annulé.", reply_markup=menu_keyboard(has_programme))

    async def cmd_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_user.id not in self.settings.admin_ids:
            return
        s = self.db.stats()
        zones = ", ".join(f"{k}: {v}" for k, v in s["zones"].items()) or "—"
        await update.message.reply_text(
            f"👥 Utilisateurs : {s['users']}\n📊 Programmes : {s['programmes']}\n🎨 Zones : {zones}")

    # ---------------------------------------------------------- callbacks
    async def on_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        key = user_key(update)
        self.db.ensure_user(key, "telegram", update.effective_user.first_name or "")
        kind, _, rest = query.data.partition(":")
        if kind != "d":
            await query.answer()

        if kind == "m":
            await self.on_menu(update, context, rest)
        elif kind == "a":
            step_id, _, index = rest.partition(":")
            result = self.coach.choose(key, step_id, int(index))
            if result.echo:
                await self._close_question(query, result.echo)
            await self.handle_result(update, context, result)
        elif kind == "t":
            step_id, _, index = rest.partition(":")
            result = self.coach.toggle(key, step_id, int(index))
            if result.error == "stale":
                await self.handle_result(update, context, result)
            elif result.prompt:
                try:
                    await query.edit_message_reply_markup(prompt_keyboard(result.prompt))
                except BadRequest:
                    pass
        elif kind == "d":
            result = self.coach.confirm_multi(key, rest)
            if result.error and result.error != "stale":
                await query.answer(result.error, show_alert=True)
                return
            await query.answer()
            if result.echo:
                await self._close_question(query, result.echo)
            await self.handle_result(update, context, result)

    async def on_menu(self, update: Update, context, action: str) -> None:
        key = user_key(update)
        message = update.effective_message
        latest = self.db.latest_programme(key)
        if action == "start":
            await self.send_prompt(message, self.coach.start(key))
        elif action == "menu":
            await message.reply_text("🏠 <b>Menu</b>", parse_mode=ParseMode.HTML,
                                     reply_markup=menu_keyboard(latest is not None))
        elif action == "about":
            await message.reply_text(ABOUT, parse_mode=ParseMode.HTML,
                                     reply_markup=menu_keyboard(latest is not None))
        elif action in ("prog", "pdf", "card") and not latest:
            await message.reply_text("Tu n'as pas encore de programme.",
                                     reply_markup=menu_keyboard(False))
        elif action == "prog":
            for text in programme_messages(latest["programme"], latest["nutrition"]):
                await message.reply_text(text, parse_mode=ParseMode.HTML)
        elif action == "card":
            path = await asyncio.to_thread(
                render_programme_card, latest["programme"],
                self.settings.output_dir / f"card_{update.effective_chat.id}.jpg")
            if not path:
                await message.reply_text("Pas de séance PeakForm cette semaine : "
                                         "tes jours sont pris par le club et les matchs.")
                return
            with open(path, "rb") as photo:
                await message.reply_photo(photo)
            path.unlink(missing_ok=True)
        elif action == "pdf":
            await self._typing(context, update.effective_chat.id, ChatAction.UPLOAD_DOCUMENT)
            path = self.settings.output_dir / f"programme_{update.effective_chat.id}.pdf"
            await asyncio.to_thread(export_pdf, latest["programme"], latest["nutrition"], path)
            with open(path, "rb") as doc:
                await message.reply_document(doc, filename="Programme_PeakForm.pdf",
                                             caption="📄 Ton programme complet")
            path.unlink(missing_ok=True)
        elif action == "delete":
            await message.reply_text(
                "Supprimer ton profil, tes réponses et tes programmes ?",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🗑️ Oui, supprimer", callback_data="m:delete_ok"),
                    InlineKeyboardButton("Annuler", callback_data="m:menu")]]))
        elif action == "delete_ok":
            self.db.delete_user(key)
            await message.reply_text("✅ Toutes tes données ont été supprimées.",
                                     reply_markup=menu_keyboard(False))

    # --------------------------------------------------------------- text
    async def on_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        key = user_key(update)
        if not self.coach.in_progress(key):
            await self.cmd_start(update, context)
            return
        result = self.coach.answer_text(key, update.message.text)
        await self.handle_result(update, context, result)

    @staticmethod
    async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        if isinstance(context.error, NetworkError):
            log.warning("Network error: %s", context.error)
            return
        log.exception("Unhandled error", exc_info=context.error)

    # ---------------------------------------------------------------- app
    def build_application(self) -> Application:
        app = (Application.builder().token(self.settings.telegram_token)
               .connect_timeout(TIMEOUT).read_timeout(TIMEOUT).write_timeout(TIMEOUT)
               .pool_timeout(TIMEOUT).get_updates_connect_timeout(TIMEOUT)
               .get_updates_read_timeout(TIMEOUT).get_updates_write_timeout(TIMEOUT)
               .get_updates_pool_timeout(TIMEOUT).build())
        app.add_handler(CommandHandler("start", self.cmd_start))
        app.add_handler(CommandHandler(["cancel", "reset"], self.cmd_cancel))
        app.add_handler(CommandHandler("stats", self.cmd_stats))
        app.add_handler(CallbackQueryHandler(self.on_callback))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.on_text))
        app.add_error_handler(self.on_error)
        return app
