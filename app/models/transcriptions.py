import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Text, UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audio_id = Column(UUID(as_uuid=True), ForeignKey("audio_files.id"), nullable=False, index=True)
    model = Column(Text)
    language = Column(Text)
    text = Column(Text)  # Full merged text
    tokens = Column(Integer)
    segments = Column(JSONB)  # [{start,end,text,confidence,words:[{w,ts,te}]}]
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    audio_file = relationship("AudioFile", back_populates="transcriptions")
    summaries = relationship("Summary", back_populates="transcription", cascade="all, delete-orphan")