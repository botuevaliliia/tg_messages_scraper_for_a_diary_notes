"""Telegram client wrapper using Telethon."""
from datetime import datetime, timedelta
from typing import List, Optional, AsyncIterator
from telethon import TelegramClient
from telethon.tl.types import User, Chat, Channel, PeerUser, PeerChat, PeerChannel
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import InputPeerEmpty
import pytz

from config import TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_PHONE, SESSION_NAME, TIMEZONE, INCLUDED_CHATS, EXCLUDED_CHATS
from database import Message, get_db


class JournalTelegramClient:
    """Wrapper around Telethon client for journal scraping."""
    
    def __init__(self):
        self.client = TelegramClient(SESSION_NAME, TELEGRAM_API_ID, TELEGRAM_API_HASH)
        self.timezone = pytz.timezone(TIMEZONE)
        self.me = None
    
    async def start(self):
        """Start the Telegram client."""
        await self.client.start(phone=TELEGRAM_PHONE)
        self.me = await self.client.get_me()
        print(f"✓ Logged in as {self.me.first_name} (@{self.me.username})")
        return self
    
    async def stop(self):
        """Stop the Telegram client."""
        await self.client.disconnect()
    
    async def get_dialogs(self):
        """Get all dialogs (chats)."""
        dialogs = await self.client.get_dialogs()
        return dialogs
    
    async def scrape_messages(
        self, 
        chat_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: Optional[int] = None,
        chat_filter: Optional[str] = None
    ) -> AsyncIterator[dict]:
        """
        Scrape messages from Telegram.
        
        Args:
            chat_id: Specific chat to scrape (None for all chats)
            start_date: Only get messages after this date
            end_date: Only get messages before this date
            limit: Maximum number of messages to fetch per chat
            chat_filter: Filter by chat name or ID (string)
        
        Yields:
            Message dictionaries
        """
        dialogs = await self.get_dialogs()
        
        for dialog in dialogs:
            # Skip channels and large groups if needed
            if hasattr(dialog.entity, 'broadcast') and dialog.entity.broadcast:
                continue
            
            chat = dialog.entity
            chat_entity_id = dialog.id
            
            # If specific chat_id is provided, skip others
            if chat_id and chat_entity_id != chat_id:
                continue
            
            # Get chat information
            chat_name = self._get_chat_name(chat)
            chat_type = self._get_chat_type(chat)
            
            # Apply filters
            # 1. Command-line filter (--chat option)
            if chat_filter:
                # Match by ID or name (case-insensitive)
                if str(chat_entity_id) != str(chat_filter) and \
                   chat_filter.lower() not in chat_name.lower():
                    continue
            
            # 2. Config file filters (INCLUDED_CHATS / EXCLUDED_CHATS)
            if INCLUDED_CHATS:
                # If INCLUDED_CHATS is set, only process chats in the list
                chat_matched = False
                for included in INCLUDED_CHATS:
                    if included.lower() in chat_name.lower() or str(chat_entity_id) == str(included):
                        chat_matched = True
                        break
                if not chat_matched:
                    continue
            
            if EXCLUDED_CHATS:
                # If EXCLUDED_CHATS is set, skip chats in the list
                chat_excluded = False
                for excluded in EXCLUDED_CHATS:
                    if excluded.lower() in chat_name.lower() or str(chat_entity_id) == str(excluded):
                        chat_excluded = True
                        break
                if chat_excluded:
                    continue
            
            print(f"Scraping messages from: {chat_name} ({chat_type})")
            
            # Fetch messages
            message_count = 0
            async for message in self.client.iter_messages(
                chat,
                offset_date=end_date,
                reverse=False,
                limit=limit
            ):
                # Skip if before start_date
                if start_date and message.date < start_date.replace(tzinfo=pytz.UTC):
                    break
                
                # Skip empty messages
                if not message.text and not message.media:
                    continue
                
                message_count += 1
                
                yield {
                    'message_id': message.id,
                    'chat_id': chat_entity_id,
                    'chat_name': chat_name,
                    'chat_type': chat_type,
                    'sender_id': message.sender_id,
                    'sender_name': await self._get_sender_name(message),
                    'date': message.date,
                    'text': message.text or '',
                    'media_type': self._get_media_type(message),
                    'reply_to_id': message.reply_to.reply_to_msg_id if message.reply_to else None,
                    'is_outgoing': message.out
                }
            
            print(f"  → Scraped {message_count} messages")
    
    def _get_chat_name(self, chat) -> str:
        """Get readable chat name."""
        if isinstance(chat, User):
            if chat.id == self.me.id:
                return "Saved Messages"
            return f"{chat.first_name or ''} {chat.last_name or ''}".strip() or f"User{chat.id}"
        elif isinstance(chat, Chat):
            return chat.title
        elif isinstance(chat, Channel):
            return chat.title
        return "Unknown"
    
    def _get_chat_type(self, chat) -> str:
        """Get chat type."""
        if isinstance(chat, User):
            if chat.id == self.me.id:
                return "saved"
            return "private"
        elif isinstance(chat, Chat):
            return "group"
        elif isinstance(chat, Channel):
            return "channel"
        return "unknown"
    
    async def _get_sender_name(self, message) -> str:
        """Get sender name."""
        if message.sender:
            if isinstance(message.sender, User):
                return f"{message.sender.first_name or ''} {message.sender.last_name or ''}".strip()
            return getattr(message.sender, 'title', 'Unknown')
        return "Unknown"
    
    def _get_media_type(self, message) -> Optional[str]:
        """Get media type if message has media."""
        if not message.media:
            return None
        
        media_type = type(message.media).__name__
        return media_type.replace('MessageMedia', '').lower()
    
    async def get_chat_list(self) -> List[dict]:
        """Get list of all chats with metadata."""
        dialogs = await self.get_dialogs()
        chats = []
        
        for dialog in dialogs:
            chat = dialog.entity
            chats.append({
                'id': dialog.id,
                'name': self._get_chat_name(chat),
                'type': self._get_chat_type(chat),
                'unread_count': dialog.unread_count,
            })
        
        return chats
