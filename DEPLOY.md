# Visa bot — server setup

## 1. Requirements
- Python 3.11+ and git
- Ollama (https://ollama.com) running, with the model: `ollama pull qwen2.5`
- 8+ GB free RAM for qwen2.5 (16 GB recommended)

## 2. Install
```bash
git clone https://github.com/<OWNER>/visabot.git
cd visabot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Run
```bash
./run.sh
```
The first run asks for the BOT_TOKEN and saves it to `.token` (never commit it).

## Important
- Run the bot on ONE machine only. The same token on two machines gives a Telegram `Conflict` error.
- `visa.db` holds users' names and phone numbers. Do not share or commit it.
- The machine must not sleep. On macOS: `caffeinate -i ./run.sh`
