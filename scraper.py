"""Message scraping logic."""
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
import pytz
from sqlalchemy import and_

from telegram_client import JournalTelegramClient
from database import Message, get_db
from config import TIMEZONE, INCLUDED_CHATS, EXCLUDED_CHATS


class MessageScraper:
    """Handles scraping and storing messages."""
    
    def __init__(self, telegram_client: JournalTelegramClient):
        self.client = telegram_client
        self.timezone = pytz.timezone(TIMEZONE)
    
    async def scrape_and_store(
        self,
        days_back: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        chat_filter: Optional[str] = None
    ) -> int:
        """
        Scrape messages and store them in the database.
        
        Args:
            days_back: Number of days to go back (if start_date not provided)
            start_date: Start date for scraping
            end_date: End date for scraping
        
        Returns:
            Number of messages scraped
        """
        # Calculate date range
        if not end_date:
            end_date = datetime.now(self.timezone)
        
        if not start_date:
            if days_back:
                start_date = end_date - timedelta(days=days_back)
            else:
                # Default to last 7 days
                start_date = end_date - timedelta(days=7)
        
        print(f"\n📥 Scraping messages from {start_date.date()} to {end_date.date()}")
        
        db = get_db()
        messages_scraped = 0
        
        try:
            async for msg_data in self.client.scrape_messages(
                start_date=start_date,
                end_date=end_date,
                chat_filter=chat_filter
            ):
                # Check if message already exists
                existing = db.query(Message).filter(
                    and_(
                        Message.message_id == msg_data['message_id'],
                        Message.chat_id == msg_data['chat_id']
                    )
                ).first()
                
                if existing:
                    # Update existing message
                    for key, value in msg_data.items():
                        setattr(existing, key, value)
                else:
                    # Create new message
                    message = Message(**msg_data)
                    db.add(message)
                
                messages_scraped += 1
                
                # Commit in batches
                if messages_scraped % 100 == 0:
                    db.commit()
                    print(f"  → {messages_scraped} messages processed...")
            
            db.commit()
            print(f"\n✓ Total messages scraped: {messages_scraped}")
            return messages_scraped
        
        finally:
            db.close()
    
    def get_messages_for_date(self, date: datetime) -> List[Message]:
        """Get all messages for a specific date."""
        db = get_db()
        
        try:
            # Get start and end of day in timezone
            start_of_day = self.timezone.localize(
                datetime.combine(date.date(), datetime.min.time())
            )
            end_of_day = start_of_day + timedelta(days=1)
            
            # Convert to UTC for database query
            start_utc = start_of_day.astimezone(pytz.UTC)
            end_utc = end_of_day.astimezone(pytz.UTC)
            
            messages = db.query(Message).filter(
                and_(
                    Message.date >= start_utc,
                    Message.date < end_utc
                )
            ).order_by(Message.date).all()
            
            return messages
        
        finally:
            db.close()
    
    def get_date_range_with_messages(self) -> Tuple[Optional[datetime], Optional[datetime]]:
        """Get the date range of messages in the database."""
        db = get_db()
        
        try:
            first_message = db.query(Message).order_by(Message.date.asc()).first()
            last_message = db.query(Message).order_by(Message.date.desc()).first()
            
            if not first_message or not last_message:
                return None, None
            
            return first_message.date, last_message.date
        
        finally:
            db.close()
