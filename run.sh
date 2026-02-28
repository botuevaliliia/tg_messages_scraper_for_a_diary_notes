#!/bin/bash
# Quick run script for common commands

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "❌ Virtual environment not found. Run ./setup.sh first"
    exit 1
fi

# Show menu if no arguments
if [ $# -eq 0 ]; then
    echo "📔 Telegram Journal Scraper"
    echo "=========================="
    echo ""
    echo "Quick commands:"
    echo "  ./run.sh scrape       - Scrape last 7 days of messages"
    echo "  ./run.sh today        - Generate today's journal entry"
    echo "  ./run.sh week         - Generate entries for the whole week"
    echo "  ./run.sh view         - View today's entry"
    echo "  ./run.sh list         - List all journal entries"
    echo "  ./run.sh chats        - Show all your chats"
    echo ""
    echo "Or use: python main.py --help"
    exit 0
fi

# Handle commands
case "$1" in
    scrape)
        python main.py scrape --days 7
        ;;
    today)
        python main.py generate --save
        ;;
    week)
        python main.py batch --days 7 --save
        ;;
    view)
        python main.py view
        ;;
    list)
        python main.py list-entries
        ;;
    chats)
        python main.py chats
        ;;
    *)
        echo "Unknown command: $1"
        echo "Run ./run.sh for help"
        exit 1
        ;;
esac
