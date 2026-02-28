"""Configuration management for the journal scraper."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
JOURNAL_DIR = BASE_DIR / "journal_entries"

# Create directories
DATA_DIR.mkdir(exist_ok=True)
JOURNAL_DIR.mkdir(exist_ok=True)

# Telegram Configuration
TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID")
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH")
TELEGRAM_PHONE = os.getenv("TELEGRAM_PHONE")
SESSION_NAME = str(DATA_DIR / "telegram_session")

# AI Configuration
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama")
AI_MODEL = os.getenv("AI_MODEL", "llama3.1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'journal.db'}")

# Journal Settings
TIMEZONE = os.getenv("TIMEZONE", "UTC")
INCLUDED_CHATS = [c.strip() for c in os.getenv("INCLUDED_CHATS", "").split(",") if c.strip()]
EXCLUDED_CHATS = [c.strip() for c in os.getenv("EXCLUDED_CHATS", "").split(",") if c.strip()]


def validate_config():
    """Validate that required configuration is present."""
    errors = []
    
    if not TELEGRAM_API_ID:
        errors.append("TELEGRAM_API_ID is required")
    if not TELEGRAM_API_HASH:
        errors.append("TELEGRAM_API_HASH is required")
    if not TELEGRAM_PHONE:
        errors.append("TELEGRAM_PHONE is required")
    
    if AI_PROVIDER == "openai" and not OPENAI_API_KEY:
        errors.append("OPENAI_API_KEY is required when using OpenAI")
    elif AI_PROVIDER == "anthropic" and not ANTHROPIC_API_KEY:
        errors.append("ANTHROPIC_API_KEY is required when using Anthropic")
    elif AI_PROVIDER == "ollama":
        # Ollama doesn't require API key, just needs to be running locally
        pass
    
    if errors:
        raise ValueError(f"Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))
    
    return True
