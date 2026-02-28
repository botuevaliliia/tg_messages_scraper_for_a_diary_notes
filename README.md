# Telegram Journal Scraper

I share my news, thoughts, and random updates with friends in Telegram chats all the time. One day I realized those scattered messages are basically my diary — just spread across different conversations. So I built this tool to scrape my chats and turn those messages into proper diary-style journal entries using AI.

The best part: it runs entirely locally with [Ollama](https://ollama.com/), so none of my personal messages ever leave my machine.

## How it works

1. **Scrape** — connects to your Telegram account and pulls messages from the chats you pick
2. **Generate** — feeds those messages to a local AI model that writes them up as a natural diary entry, preserving your voice, slang, and language mix
3. **Export** — saves entries as DOCX, PDF, HTML, or plain text

## Setup

```bash
# Clone and enter the project
git clone <repo-url>
cd journal-tg-scraper

# Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set up your config
cp .env.example .env
# Edit .env with your Telegram API credentials (get them from https://my.telegram.org/apps)

# Install and start Ollama (for local AI)
# https://ollama.com/download
ollama pull qwen2.5:7b
ollama serve &

# Initialize the database
python main.py init
```

## Usage

```bash
# Scrape last 7 days of messages
python main.py scrape --days 7

# Generate today's journal entry
python main.py generate

# Generate entries for the past week and combine into one file
python main.py batch --days 7

# Full pipeline: scrape → generate → export (one command)
python main.py pipeline --days 7 --export docx

# List your Telegram chats (to pick which ones to include)
python main.py chats

# View an existing entry
python main.py view 2026-02-22
```

You can also use `./run.sh` for quick shortcuts (`./run.sh scrape`, `./run.sh today`, etc.)

## Privacy

All processing happens locally:
- **Ollama** runs AI models on your machine — no API calls to the cloud
- Messages are stored in a local SQLite database
- Journal outputs stay in local files
- Nothing is sent anywhere

You *can* use cloud providers (OpenAI, Anthropic) if you want — just change `AI_PROVIDER` in `.env`.

## License

MIT
