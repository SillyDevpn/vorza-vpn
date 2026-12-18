# VORZA VPN Telegram bot

Starter Telegram bot built with Python and aiogram 3.

## Files
- `main.py` — bot application
- `requirements.txt` — Python dependencies
- `Procfile` — worker start command for compatible hosts

## Required environment variables
Set these in your hosting provider's secret/environment variable settings:

- `BOT_TOKEN` — token from BotFather (keep secret; never commit it)
- `ADMIN_ID` — your numeric Telegram user ID
- `SUPPORT_USERNAME` — support account username without `@` (optional)
- `DB_PATH` — optional database file path; use a persistent mounted volume for durable SQLite storage

Start command: `python main.py`

## Important limitations
This is a bot interface starter, not a functioning VPN service. It does not create VPN tunnels, issue client configurations, collect payments, or activate subscriptions. Those require a separately deployed VPN backend, a supported provider integration, and payment-provider configuration. Do not accept payments until those parts and the legal documents are ready.

## Privacy
The starter stores Telegram user ID, username (if available), first-seen timestamp, and referral relationship. Publish a complete privacy notice and configure retention/deletion procedures before inviting real users. A private GitHub repository is not a substitute for secure secret management.
