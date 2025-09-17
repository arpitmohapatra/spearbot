from sqlalchemy import Column, String, Text, DateTime, Boolean, Integer, Float, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

Base = declarative_base()


class ConfigurationModel(Base):
    """Database model for storing configuration"""
    __tablename__ = "configurations"
    
    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def set_json_value(self, data: dict):
        """Set value as JSON string"""
        self.value = json.dumps(data)
    
    def get_json_value(self) -> dict:
        """Get value as parsed JSON"""
        return json.loads(self.value)


class DocumentModel(Base):
    """Database model for storing document metadata"""
    __tablename__ = "documents"
    
    id = Column(String(100), primary_key=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    size = Column(Integer, nullable=False)
    upload_date = Column(DateTime, default=datetime.now)
    chunk_count = Column(Integer, default=0)
    status = Column(String(50), default="processing")  # processing, ready, error
    error_message = Column(Text, nullable=True)
    doc_metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    def set_metadata(self, data: dict):
        """Set metadata as JSON string"""
        self.doc_metadata = json.dumps(data) if data else None
    
    def get_metadata(self) -> dict:
        """Get metadata as parsed JSON"""
        return json.loads(self.doc_metadata) if self.doc_metadata else {}


class ConversationModel(Base):
    """Database model for storing conversation metadata"""
    __tablename__ = "conversations"
    
    id = Column(String(100), primary_key=True)
    mode = Column(String(20), nullable=False)  # ask, rag, agent
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    message_count = Column(Integer, default=0)
    last_message = Column(Text, nullable=True)


class MessageModel(Base):
    """Database model for storing chat messages"""
    __tablename__ = "messages"
    
    id = Column(String(100), primary_key=True)
    conversation_id = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)
    mode = Column(String(20), nullable=False)  # ask, rag, agent
    message_metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    def set_metadata(self, data: dict):
        """Set metadata as JSON string"""
        self.message_metadata = json.dumps(data) if data else None
    
    def get_metadata(self) -> dict:
        """Get metadata as parsed JSON"""
        return json.loads(self.message_metadata) if self.message_metadata else {}


# Database setup
DATABASE_URL = "sqlite:///./llm_chat_agent.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)