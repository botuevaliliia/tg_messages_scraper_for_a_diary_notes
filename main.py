#!/usr/bin/env python3
"""Main application for Telegram Journal Scraper."""
import asyncio
from datetime import datetime, timedelta
import click
from rich.console import Console
from rich.table import Table
from rich.markdown import Markdown
import pytz

from config import validate_config, TIMEZONE, JOURNAL_DIR
from database import init_db, get_db, JournalEntry
from sqlalchemy import func
from telegram_client import JournalTelegramClient
from scraper import MessageScraper
from journal_generator import JournalGenerator
from export import JournalExporter

console = Console()


@click.group()
def cli():
    """Telegram Journal Scraper - Turn your messages into diary entries."""
    pass


@cli.command()
@click.option('--days', '-d', default=7, help='Number of days to scrape back')
@click.option('--all', 'scrape_all', is_flag=True, help='Scrape all available messages')
@click.option('--chat', '-c', help='Only scrape from specific chat (name or ID)')
def scrape(days, scrape_all, chat):
    """Scrape messages from Telegram."""
    try:
        validate_config()
        init_db()
        
        asyncio.run(_scrape_messages(days if not scrape_all else None, chat))
        
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
        console.print("\n[yellow]Please create a .env file based on .env.example[/yellow]")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


async def _scrape_messages(days, chat_filter=None):
    """Internal async function to scrape messages."""
    client = JournalTelegramClient()
    
    try:
        await client.start()
        scraper = MessageScraper(client)
        
        # If specific chat requested, show available chats first
        if chat_filter:
            console.print(f"[cyan]Filtering for chat: {chat_filter}[/cyan]")
        
        if days:
            count = await scraper.scrape_and_store(days_back=days, chat_filter=chat_filter)
        else:
            console.print("[yellow]Scraping all messages (this may take a while)...[/yellow]")
            count = await scraper.scrape_and_store(days_back=365 * 5, chat_filter=chat_filter)  # 5 years max
        
        console.print(f"\n[green]✓ Successfully scraped {count} messages[/green]")
        
    finally:
        await client.stop()


@cli.command()
@click.argument('date_str', required=False)
@click.option('--regenerate', '-r', is_flag=True, help='Regenerate existing entry')
@click.option('--save', '-s', is_flag=True, help='Save entry to markdown file')
@click.option('--export', '-e', type=click.Choice(['docx', 'pdf', 'html', 'all']), help='Export format (docx/pdf/html/all)')
def generate(date_str, regenerate, save, export):
    """
    Generate journal entry for a specific date.
    
    DATE_STR: Date in YYYY-MM-DD format (defaults to today)
    """
    try:
        validate_config()
        init_db()
        
        asyncio.run(_generate_entry(date_str, regenerate, save, export))
        
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


async def _generate_entry(date_str, regenerate, save, export):
    """Internal async function to generate journal entry."""
    timezone = pytz.timezone(TIMEZONE)
    
    # Parse date
    if date_str:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d")
            date = timezone.localize(date)
        except ValueError:
            console.print(f"[red]Invalid date format. Use YYYY-MM-DD[/red]")
            return
    else:
        date = datetime.now(timezone)
    
    client = JournalTelegramClient()
    
    try:
        await client.start()
        scraper = MessageScraper(client)
        generator = JournalGenerator()
        exporter = JournalExporter()
        
        # Get messages for the date
        messages = scraper.get_messages_for_date(date)
        
        if not messages:
            console.print(f"[yellow]No messages found for {date.date()}[/yellow]")
            console.print("[dim]Run 'scrape' command first to fetch messages[/dim]")
            return
        
        console.print(f"\n📝 Found {len(messages)} messages for {date.date()}")
        
        # Generate entry
        entry = generator.generate_journal_entry(messages, date, regenerate)
        
        # Display entry
        console.print("\n" + "="*60 + "\n")
        console.print(Markdown(entry))
        console.print("\n" + "="*60)
        
        # Export based on options
        if export:
            if export == 'all':
                exporter.export_all_formats(entry, date)
            elif export == 'docx':
                file = exporter.export_to_docx(entry, date)
                console.print(f"\n[green]✓ Exported to Word: {file}[/green]")
            elif export == 'pdf':
                file = exporter.export_to_pdf(entry, date)
                if file:
                    console.print(f"\n[green]✓ Exported to PDF: {file}[/green]")
            elif export == 'html':
                file = exporter.export_to_html(entry, date)
                console.print(f"\n[green]✓ Exported to HTML: {file}[/green]")
        elif save:
            # Legacy save option - markdown only
            filename = JOURNAL_DIR / f"{date.date()}.md"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(entry)
            console.print(f"\n[green]✓ Saved to {filename}[/green]")
    
    finally:
        await client.stop()


@cli.command()
@click.option('--days', '-d', default=7, help='Number of recent days to generate')
@click.option('--regenerate', '-r', is_flag=True, help='Regenerate existing entries')
def batch(days, regenerate):
    """Generate journal entries for multiple days and combine into one TXT file."""
    try:
        validate_config()
        init_db()
        
        asyncio.run(_batch_generate(days, regenerate))
        
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


async def _batch_generate(days, regenerate):
    """Internal async function to batch generate entries."""
    timezone = pytz.timezone(TIMEZONE)
    client = JournalTelegramClient()
    
    try:
        await client.start()
        scraper = MessageScraper(client)
        generator = JournalGenerator()
        
        # Collect dates (oldest to newest for context building)
        dates = [datetime.now(timezone) - timedelta(days=i) for i in range(days-1, -1, -1)]
        
        all_entries = []
        previous_context = None
        
        # Generate entries with context from previous days
        for date in dates:
            messages = scraper.get_messages_for_date(date)
            
            if not messages:
                console.print(f"[dim]Skipping {date.date()} - no messages[/dim]")
                continue
            
            # Check if entry already exists
            db = get_db()
            target_date = date.date() if hasattr(date, 'date') else date
            existing = db.query(JournalEntry).filter(
                func.date(JournalEntry.date) == target_date
            ).first()
            
            if existing and not regenerate:
                console.print(f"[yellow]⊙ Entry for {date.date()} already exists (use --regenerate to update)[/yellow]")
                entry_content = existing.content
            else:
                # Generate with context from previous days
                entry_content = generator.generate_journal_entry(
                    messages, date, 
                    regenerate=regenerate,
                    previous_context=previous_context
                )
                console.print(f"[green]✓ Generated entry for {date.date()} ({len(messages)} messages)[/green]")
            
            all_entries.append(entry_content)
            
            # Use last 2 entries as context for next day (keep it manageable)
            if len(all_entries) >= 2:
                previous_context = "\n\n".join(all_entries[-2:])
            else:
                previous_context = entry_content
        
        # Combine all entries into a single TXT file
        if all_entries:
            combined_path = JOURNAL_DIR / "my_journal.txt"
            with open(combined_path, 'w', encoding='utf-8') as f:
                f.write("\n\n---\n\n".join(all_entries))
            
            console.print(f"\n[green]✓ Created combined journal: {combined_path}[/green]")
            console.print(f"[cyan]📖 {len(all_entries)} entries combined[/cyan]")
        
        console.print(f"\n[green]✓ Batch generation complete[/green]")
    
    finally:
        await client.stop()


@cli.command()
@click.option('--limit', '-l', default=20, help='Number of entries to show')
def list_entries(limit):
    """List all generated journal entries."""
    try:
        init_db()
        generator = JournalGenerator()
        entries = generator.list_entries()[:limit]
        
        if not entries:
            console.print("[yellow]No journal entries found. Run 'generate' first.[/yellow]")
            return
        
        table = Table(title="Journal Entries")
        table.add_column("Date", style="cyan")
        table.add_column("Messages", justify="right", style="magenta")
        table.add_column("Generated", style="green")
        
        for entry in entries:
            generated_at = entry.regenerated_at or entry.generated_at
            table.add_row(
                str(entry.date),
                str(entry.message_count),
                generated_at.strftime("%Y-%m-%d %H:%M")
            )
        
        console.print(table)
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


@cli.command()
def chats():
    """List all available chats."""
    try:
        validate_config()
        asyncio.run(_list_chats())
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


async def _list_chats():
    """Internal async function to list chats."""
    client = JournalTelegramClient()
    
    try:
        await client.start()
        chats = await client.get_chat_list()
        
        table = Table(title="Available Chats")
        table.add_column("Chat ID", style="cyan")
        table.add_column("Name", style="white")
        table.add_column("Type", style="magenta")
        table.add_column("Unread", justify="right", style="yellow")
        
        for chat in chats:
            table.add_row(
                str(chat['id']),
                chat['name'],
                chat['type'],
                str(chat['unread_count'])
            )
        
        console.print(table)
        
    finally:
        await client.stop()


@cli.command()
def init():
    """Initialize the database."""
    try:
        init_db()
        console.print("[green]✓ Database initialized successfully[/green]")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


@cli.command()
@click.option('--yes', '-y', is_flag=True, help='Skip confirmation')
def clean(yes):
    """Delete all data and start fresh."""
    import os
    from pathlib import Path
    
    if not yes:
        console.print("[yellow]⚠️  This will delete:[/yellow]")
        console.print("  - All scraped messages")
        console.print("  - All generated journal entries")
        console.print("  - Database file")
        console.print()
        
        confirm = click.confirm("Are you sure?", default=False)
        if not confirm:
            console.print("[dim]Cancelled[/dim]")
            return
    
    try:
        # Delete database
        if os.path.exists('journal.db'):
            os.remove('journal.db')
            console.print("[green]✓ Deleted database[/green]")
        
        # Delete data folder
        data_dir = Path('data')
        if data_dir.exists():
            for file in data_dir.glob('*.db'):
                file.unlink()
            console.print("[green]✓ Cleaned data directory[/green]")
        
        # Reinitialize
        init_db()
        console.print("[green]✓ Fresh database initialized[/green]")
        console.print()
        console.print("[cyan]Ready to start fresh! Run:[/cyan]")
        console.print("  python main.py scrape --days 7")
        console.print("  python main.py generate")
        
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


@cli.command()
@click.option('--days', '-d', default=7, help='Number of days to scrape')
@click.option('--chat', '-c', help='Only scrape from specific chat')
@click.option('--export', '-e', type=click.Choice(['docx', 'pdf', 'html', 'all']), default='docx', help='Export format')
def pipeline(days, chat, export):
    """Run full pipeline: scrape → generate → export (all in one!)"""
    try:
        validate_config()
        init_db()
        
        asyncio.run(_run_pipeline(days, chat, export))
        
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


async def _run_pipeline(days, chat_filter, export_format):
    """Internal async function for full pipeline."""
    import pytz
    
    console.print("[bold cyan]🚀 Running Full Pipeline[/bold cyan]")
    console.print()
    
    client = JournalTelegramClient()
    
    try:
        # Step 1: Scrape
        console.print("[bold]Step 1: Scraping messages[/bold]")
        await client.start()
        scraper = MessageScraper(client)
        
        if chat_filter:
            console.print(f"[cyan]Filtering for chat: {chat_filter}[/cyan]")
        
        count = await scraper.scrape_and_store(days_back=days, chat_filter=chat_filter)
        console.print(f"[green]✓ Scraped {count} messages[/green]")
        console.print()
        
        # Step 2: Generate
        console.print("[bold]Step 2: Generating journal entry[/bold]")
        timezone = pytz.timezone(TIMEZONE)
        date = datetime.now(timezone)
        
        generator = JournalGenerator()
        messages = scraper.get_messages_for_date(date)
        
        if not messages:
            console.print(f"[yellow]No messages found for today[/yellow]")
            return
        
        console.print(f"[cyan]Found {len(messages)} messages for today[/cyan]")
        entry = generator.generate_journal_entry(messages, date, regenerate=True)
        
        console.print("[green]✓ Journal entry generated[/green]")
        console.print()
        
        # Step 3: Export
        console.print("[bold]Step 3: Exporting[/bold]")
        exporter = JournalExporter()
        
        if export_format == 'all':
            results = exporter.export_all_formats(entry, date)
            console.print(f"[green]✓ Exported to {len(results)} formats[/green]")
        else:
            if export_format == 'docx':
                file = exporter.export_to_docx(entry, date)
            elif export_format == 'pdf':
                file = exporter.export_to_pdf(entry, date)
            elif export_format == 'html':
                file = exporter.export_to_html(entry, date)
            
            console.print(f"[green]✓ Exported to {export_format.upper()}: {file}[/green]")
        
        console.print()
        console.print("[bold green]🎉 Pipeline Complete![/bold green]")
        console.print(f"[dim]Location: journal_entries/exports/[/dim]")
        
    finally:
        await client.stop()


@cli.command()
@click.argument('date_str', required=False)
@click.option('--save', '-s', is_flag=True, help='Save entry to file')
def view(date_str, save):
    """
    View journal entry for a specific date.
    
    DATE_STR: Date in YYYY-MM-DD format (defaults to today)
    """
    try:
        init_db()
        timezone = pytz.timezone(TIMEZONE)
        
        # Parse date
        if date_str:
            date = datetime.strptime(date_str, "%Y-%m-%d")
            date = timezone.localize(date)
        else:
            date = datetime.now(timezone)
        
        generator = JournalGenerator()
        entry = generator.get_entry(date)
        
        if not entry:
            console.print(f"[yellow]No journal entry found for {date.date()}[/yellow]")
            console.print("[dim]Run 'generate' command to create one[/dim]")
            return
        
        console.print(Markdown(entry))
        
        if save:
            filename = JOURNAL_DIR / f"{date.date()}.md"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(entry)
            console.print(f"\n[green]✓ Saved to {filename}[/green]")
    
    except ValueError as e:
        console.print(f"[red]Invalid date format. Use YYYY-MM-DD[/red]")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise


if __name__ == '__main__':
    cli()
