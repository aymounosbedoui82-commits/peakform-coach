# PeakForm Coach — Sports Coaching Bot (Telegram · Instagram · API)

A chatbot that builds a **personalised weekly training programme and nutrition plan** from a short adaptive questionnaire, then sends a **branded programme card** and a **PDF**.

The same conversation engine runs on **Telegram**, and on **Instagram / Messenger / WhatsApp through ManyChat**. A REST API exposes it to a website or a mobile app.

> Demo project for the fictional brand *PeakForm Coach*. It is based on a real coaching bot I built for a client, rebranded with generic content. The bot speaks French; all texts are in `core/content.py` and `core/flow.py`, so they are easy to translate.

![Cover](docs/cover.png)

## Demo (Telegram)

![Telegram screenshots](docs/portfolio_screens.png)

<p>
  <img src="docs/telegram_sessions.jpg" width="32%">
  <img src="docs/telegram_nutrition.jpg" width="32%">
</p>

## What it does

- **Adaptive questionnaire (up to 24 steps).** Questions change with the answers: sport, position, playing style, level, goal, fatigue, recent injuries, club and match days, training place, nutrition goal and diet. A football player is not asked the same questions as someone doing fitness at home.
- **5 intensity zones.** 🔴 power, 🟠 strength, 🟡 strength-endurance, 🟢 foundations, 🔵 recovery. The zone comes from recovery, fatigue, injuries, level and goal. Beginners are capped, and injuries switch the plan to recovery and add a prevention exercise.
- **Smart weekly planning.** Club days and match days are respected. The day before a match becomes *activation*, the day after becomes *recovery*. There are at most 4 sessions a week, and the exercises rotate between sessions.
- **Nutrition.** Calories (Mifflin-St Jeor), protein, carbs, fat and water, plus a 7-day meal plan with 3, 4 or 5 meals a day and a vegetarian option.
- **Branded outputs.** A story-format card (720×1280) drawn in code with Pillow, and an A4 PDF with the full week and meal plan. Fonts ship with the project, so the output looks the same on Windows and on Linux servers.
- **Data.**
  - SQLite storage.
  - Progress is saved after every answer, so a restart never loses a user's place.
  - Users can delete their data with one tap (GDPR-style).
  - Admins get a `/stats` command.

<p>
  <img src="docs/card_football.jpg" width="24%">
  <img src="docs/card_padel.jpg" width="24%">
  <img src="docs/card_fitness.jpg" width="24%">
  <img src="docs/card_futsal.jpg" width="24%">
</p>

## Architecture

```mermaid
flowchart LR
    TG[Telegram user] --> TB[channels/telegram_bot.py]
    IG[Instagram / Messenger / WhatsApp] --> MC[ManyChat] --> WEB[channels/web.py]
    APP[Website / mobile app] --> WEB
    TB --> COACH[core/coach.py<br/>conversation service]
    WEB --> COACH
    COACH --> FLOW[core/flow.py<br/>adaptive questionnaire]
    COACH --> ENG[core/engine.py<br/>zones + weekly plan]
    COACH --> NUT[core/nutrition.py]
    COACH --> DB[(SQLite)]
    TB --> CARD[render/card.py]
    TB --> PDF[render/pdf.py]
    WEB --> CARD
    WEB --> PDF
```

The questionnaire logic is written once (`core/`). Each channel only displays the current question and sends the answer back:
- Telegram shows the answers as inline buttons, with tick boxes for days.
- ManyChat shows them as quick replies and numbered answers.

## Run it

Requires Python 3.10+.

```bash
git clone https://github.com/aymounosbedoui82-commits/peakform-coach.git
cd peakform-coach
python -m venv venv
venv\Scripts\activate          # Windows  (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Linux/macOS: cp .env.example .env
```

Put your bot token from [@BotFather](https://t.me/BotFather) in `.env` (`TELEGRAM_BOT_TOKEN=...`), then:

```bash
python main.py                 # Telegram bot
python api.py                  # ManyChat webhook + REST API on port 8000
python -m pytest               # 45 tests
python scripts/make_samples.py # regenerate the images in docs/
```

## ManyChat (Instagram, Messenger, WhatsApp)

1. Deploy `api.py` behind HTTPS and set `PUBLIC_BASE_URL`, `MANYCHAT_SECRET` and `MANYCHAT_CHANNEL` in `.env`.
2. In ManyChat, add a **Dynamic Block** that calls `POST {PUBLIC_BASE_URL}/manychat/webhook`:
   - Header: `X-PeakForm-Secret: <MANYCHAT_SECRET>`
   - Body: `{"subscriber_id": "{{user_id}}", "text": "{{last_input_text}}", "first_name": "{{first_name}}"}`
3. Create a node named `PeakForm Input` (or the name in `MANYCHAT_REPLY_NODE`). It should wait for the user's reply and call the same Dynamic Block again. Quick replies point to this node.

The webhook answers in ManyChat's v2 format:
- texts split under Instagram's 1,000-character limit
- quick replies for choices
- the programme card as an image
- a link to the PDF

## REST API

All `/api/*` endpoints require the header `X-API-Key: <API_KEY>`.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/programme` | Send all answers as `{"responses": {...}}` and get the programme and nutrition back. Returns `422` with the missing answers if some are missing. |
| `GET` | `/api/users/<user_key>/programme` | Latest programme of a user (`tg:123`, `mc:456`) |
| `DELETE` | `/api/users/<user_key>` | Erase a user and all their data |
| `GET` | `/api/stats` | Users, programmes, programmes per zone |
| `GET` | `/health` | Health check |

## Project structure

```
core/       content, questionnaire flow, zone + programme engine, nutrition, text reports
channels/   Telegram bot, Flask app (ManyChat webhook + REST API)
render/     programme card (Pillow) and PDF (fpdf2)
storage/    SQLite database
deploy/     systemd services for a Linux VPS
tests/      45 pytest tests (every questionnaire path, engine, nutrition, rendering, webhook)
```

## Disclaimer

The training and nutrition advice is general. It does not replace a doctor, a physiotherapist or a dietitian.

## Author

**Aymen Bedoui** — Python & AI chatbot developer, Flutter developer.
Available for freelance projects on [Upwork](https://www.upwork.com/freelancers/~01bc657b95df9fccfb).

Licensed under the MIT License.
