#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate || exit 1
if [ ! -f .token ]; then
  read -r -p "Paste BOT_TOKEN from BotFather: " T
  echo "$T" > .token && chmod 600 .token
fi
export BOT_TOKEN="$(cat .token)"
curl -s http://localhost:11434 >/dev/null || echo "WARNING: Ollama is not running - the bot will use rules only"
python bot.py
