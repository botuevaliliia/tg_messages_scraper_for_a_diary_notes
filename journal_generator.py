"""AI-powered journal entry generator."""
from datetime import datetime
from typing import List, Optional
import pytz

from database import Message, JournalEntry, get_db
from config import AI_PROVIDER, AI_MODEL, OPENAI_API_KEY, ANTHROPIC_API_KEY, OLLAMA_HOST, TIMEZONE


class JournalGenerator:
    """Generates journal entries from messages using AI."""
    
    def __init__(self):
        self.timezone = pytz.timezone(TIMEZONE)
        
        if AI_PROVIDER == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=OPENAI_API_KEY)
            self.provider = "openai"
        elif AI_PROVIDER == "anthropic":
            from anthropic import Anthropic
            self.client = Anthropic(api_key=ANTHROPIC_API_KEY)
            self.provider = "anthropic"
        elif AI_PROVIDER == "ollama":
            import ollama
            self.client = ollama.Client(host=OLLAMA_HOST)
            self.provider = "ollama"
        else:
            raise ValueError(f"Unknown AI provider: {AI_PROVIDER}")
    
    def generate_journal_entry(
        self,
        messages: List[Message],
        date: datetime,
        regenerate: bool = False,
        previous_context: str = None
    ) -> str:
        """
        Generate a journal entry from messages.
        
        Args:
            messages: List of messages for the day
            date: Date for the journal entry
            regenerate: Whether to regenerate existing entry
            previous_context: Context from previous journal entries
        
        Returns:
            Generated journal entry text
        """
        if not messages:
            return f"# {date.strftime('%B %d, %Y')}\n\nNo messages for this day."
        
        # Check if entry already exists
        db = get_db()
        try:
            # Convert to date object for comparison
            target_date = date.date() if hasattr(date, 'date') else date
            
            existing = db.query(JournalEntry).filter(
                JournalEntry.date == target_date
            ).first()
            
            if existing and not regenerate:
                print(f"✓ Journal entry already exists for {target_date}")
                print(f"💡 Use --regenerate flag to overwrite: python main.py generate --regenerate")
                return existing.content
            
            # Prepare messages for AI
            messages_text = self._format_messages_for_ai(messages)
            
            # Generate entry
            if existing and regenerate:
                print(f"🔄 Regenerating journal entry for {target_date}...")
            else:
                print(f"🤖 Generating journal entry for {target_date}...")
            
            entry_content = self._call_ai(messages_text, date, previous_context)
            
            # Save to database - use merge to handle insert or update
            try:
                # Try to query again right before commit
                existing = db.query(JournalEntry).filter(
                    JournalEntry.date == target_date
                ).first()
                
                if existing:
                    # Update existing entry
                    existing.content = entry_content
                    existing.message_count = len(messages)
                    existing.regenerated_at = datetime.utcnow()
                    print(f"✓ Journal entry updated")
                else:
                    # Create new entry
                    entry = JournalEntry(
                        date=target_date,
                        content=entry_content,
                        message_count=len(messages)
                    )
                    db.add(entry)
                    print(f"✓ Journal entry created")
                
                db.commit()
            except Exception as e:
                db.rollback()
                # If failed due to duplicate, try updating instead
                if "UNIQUE constraint failed" in str(e):
                    existing = db.query(JournalEntry).filter(
                        JournalEntry.date == target_date
                    ).first()
                    if existing:
                        existing.content = entry_content
                        existing.message_count = len(messages)
                        existing.regenerated_at = datetime.utcnow()
                        db.commit()
                        print(f"✓ Journal entry updated (after retry)")
                    else:
                        raise
                else:
                    raise
            
            return entry_content
        
        finally:
            db.close()
    
    def _format_messages_for_ai(self, messages: List[Message]) -> str:
        """Format messages for AI processing - simple and clean."""
        formatted = []
        
        for msg in messages:
            # Just include the message text, no times or chat/user details
            if msg.text:
                formatted.append(msg.text)
            
            # Subtle note if there was media
            if msg.media_type and msg.media_type != 'text':
                formatted.append(f"[shared {msg.media_type}]")
        
        return "\n\n".join(formatted)
    
    def _call_ai(self, messages_text: str, date: datetime, previous_context: str = None) -> str:
        """Call AI API to generate journal entry."""
        date_str = date.strftime("%B %d, %Y")
        
        system_prompt = """You are a personal journal assistant. Your task is to transform raw messages into a natural, flowing diary entry.

Instructions:
1. Write in FIRST PERSON as if the user is writing their own personal diary
2. PRESERVE THEIR VOICE EXACTLY: Keep Russian, English, mix of languages, transliterations (English in Cyrillic), and ALL slang
3. Make it FLOW naturally - like a real diary, not a report
4. DO NOT mention times, chat names, usernames, or any technical details
5. Focus on thoughts, feelings, events, and conversations
6. Be concise but keep the authentic voice
7. If there's context from previous days, reference it naturally (like "still thinking about..." or "update on...")
8. Use simple markdown: # for date, ## for sections if needed
9. Write casually and personally - this is a DIARY, not a letter or document

CRITICAL: This is an intimate personal diary. Keep the user's exact way of speaking - their language mix, their slang, their vibe. Don't make it formal or clean. Make it feel like they wrote it themselves."""

        context_section = ""
        if previous_context:
            context_section = f"""

Previous entries context (for continuity):
{previous_context}

---"""

        user_prompt = f"""Create a diary entry for {date_str}.{context_section}

Today's messages:
{messages_text}

Remember: casual diary style, no times, no chat/user mentions, just natural flow."""
        
        if self.provider == "openai":
            response = self.client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            return response.choices[0].message.content
        
        elif self.provider == "anthropic":
            response = self.client.messages.create(
                model=AI_MODEL,
                max_tokens=2000,
                temperature=0.7,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            return response.content[0].text
        
        else:  # ollama
            response = self.client.chat(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={
                    "temperature": 0.7,
                }
            )
            return response['message']['content']
    
    def get_entry(self, date: datetime) -> Optional[str]:
        """Get existing journal entry for a date."""
        db = get_db()
        try:
            target_date = date.date() if hasattr(date, 'date') else date
            entry = db.query(JournalEntry).filter(
                JournalEntry.date == target_date
            ).first()
            return entry.content if entry else None
        finally:
            db.close()
    
    def list_entries(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> List[JournalEntry]:
        """List all journal entries in date range."""
        db = get_db()
        try:
            query = db.query(JournalEntry).order_by(JournalEntry.date.desc())
            
            if start_date:
                query = query.filter(JournalEntry.date >= start_date.date())
            if end_date:
                query = query.filter(JournalEntry.date <= end_date.date())
            
            return query.all()
        finally:
            db.close()
