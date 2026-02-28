#!/bin/bash
# Quick setup script for Telegram Journal Scraper

echo "📔 Telegram Journal Scraper Setup"
echo "================================"
echo ""

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install it first."
    exit 1
fi

echo "✓ Python 3 found"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "⚠️  Please edit .env file with your credentials:"
    echo "   - Telegram API ID and Hash from https://my.telegram.org/apps"
    echo "   - AI API Key (Anthropic or OpenAI)"
    echo "   - Your timezone"
else
    echo "✓ .env file already exists"
fi

# Initialize database
echo "🗄️  Initializing database..."
python main.py init

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env file with your credentials"
echo "  2. Run: python main.py scrape"
echo "  3. Run: python main.py generate"
echo ""
echo "For help: python main.py --help"
