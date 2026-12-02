# Reminder Bot

A small Telegram bot built with **aiogram 3** that sends you reminders in DMs.

- Create reminders with `/remind` using relative times (`10m`, `2h 30m`, `1d`)
  or absolute dates/times (`24.12.2026 18:00`, `tomorrow 09:00`).
- View upcoming reminders with `/view` and delete them from inline buttons,
  with `/delete`, or directly with `/delete <id>`.
- Reminders are stored in **SQLite**, so they survive bot restarts.
- Commands are split into individual routers under `routers/`.
- Reminder creation uses aiogram **FSM states** with in-memory storage.
- The bot token is loaded from `.env` with **python-dotenv**.

## Project structure

```
.
├── main.py               # Entry point: bot, dispatcher, router registration
├── config.py             # .env loading and settings
├── database.py           # SQLite schema and queries
├── scheduler.py          # Background loop that delivers due reminders
├── routers/
│   ├── start.py          # /start, /help
│   ├── remind.py         # /remind, /cancel and the FSM conversation
│   ├── view.py           # /view and list pagination
│   └── delete.py         # /delete and inline delete buttons
├── utils/
│   ├── formatting.py     # Time formatting, escaping, relative times
│   ├── timeparse.py      # Duration and date/time parsing
│   └── ui.py             # Shared reminder-list rendering
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

1. **Create a bot** with [@BotFather](https://t.me/BotFather) and copy the token.

2. **Create a virtual environment and install dependencies:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure the bot:**

   ```bash
   cp .env.example .env
   ```

   Then edit `.env`:

   ```dotenv
   BOT_TOKEN=123456789:AAExampleTokenGoesHere
   TIMEZONE=Europe/Berlin
   DB_PATH=reminders.db
   CHECK_INTERVAL=10
   ```

   `TIMEZONE` controls how dates/times you type are interpreted and displayed.
   Use any IANA timezone name, e.g. `UTC`, `Europe/Berlin`, `America/New_York`,
   or `Asia/Tokyo`.

4. **Run the bot:**

   ```bash
   python main.py
   ```

5. Open a DM with your bot and send `/start`.

## Commands

| Command | Description |
| --- | --- |
| `/remind` | Start creating a reminder (the bot asks for the message, then the time) |
| `/view` | Show upcoming reminders with delete buttons |
| `/delete` | Show reminders and pick one to delete |
| `/delete <id>` | Delete a specific reminder by its number |
| `/cancel` | Abort the current reminder creation |
| `/help` | Show help and time examples |

## Accepted time formats

Relative durations:

- `10m`, `30 minutes`, `2h`, `1d`, `1w`
- Combined: `1h 30m`, `2 days 4 hours`
- Prefixes/suffixes: `in 10 minutes`, `2 hours from now`

Absolute times (interpreted in `TIMEZONE`):

- `18:00` — today at 18:00, or tomorrow if that time has already passed
- `tomorrow 09:00`, `today at 15:30`
- `24.12.2026 18:00`, `24.12.2026`, `24.12 18:00`
- `2026-12-24 18:00`, `2026-12-24T18:00`, `2026-12-24`

A date without a time is treated as **09:00** that day. Times in the past are
rejected.

## How delivery works

A background task (`scheduler.py`) checks SQLite every `CHECK_INTERVAL` seconds
for reminders whose time has arrived and sends them via Telegram. Because the
schedule lives in the database, shutting down and restarting the bot never
loses a pending reminder; overdue ones are delivered on the next check.

Deleting a reminder removes it from SQLite, so it will not be sent.

## Notes

- FSM state is kept in memory, so a restart in the middle of creating a
  reminder cancels that draft. Saved reminders are unaffected.
- `reminders.db` and `.env` are ignored by git.
