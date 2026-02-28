"""Database models and session management."""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import DATABASE_URL

Base = declarative_base()


class Message(Base):
    """Represents a Telegram message."""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(BigInteger, nullable=False)
    chat_id = Column(BigInteger, nullable=False)
    chat_name = Column(String(255))
    chat_type = Column(String(50))  # 'private', 'group', 'channel', 'saved'
    sender_id = Column(BigInteger)
    sender_name = Column(String(255))
    date = Column(DateTime, nullable=False, index=True)
    text = Column(Text)
    media_type = Column(String(50))  # 'photo', 'video', 'document', etc.
    reply_to_id = Column(BigInteger)
    is_outgoing = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Message {self.message_id} from {self.chat_name} at {self.date}>"


class JournalEntry(Base):
    """Represents a generated journal entry."""
    __tablename__ = "journal_entries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, nullable=False, unique=True, index=True)
    content = Column(Text, nullable=False)
    message_count = Column(Integer, default=0)
    generated_at = Column(DateTime, default=datetime.utcnow)
    regenerated_at = Column(DateTime)
    
    def __repr__(self):
        return f"<JournalEntry for {self.date.date()}>"


# Database setup
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Initialize the database."""
    Base.metadata.create_all(engine)
    print("✓ Database initialized")


def get_db():
    """Get a database session."""
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.close()
        raise e
