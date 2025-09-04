import uuid
from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Integer, LargeBinary, Numeric, Text, UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class AudioFile(Base):
    __tablename__ = "audio_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # Store filename instead of URL for database storage
    filename = Column(Text, nullable=False)
    
    # Store original file data as binary
    original_data = Column(LargeBinary, nullable=False)
    
    duration_sec = Column(Numeric)
    original_format = Column(Text)
    sample_rate = Column(Integer)
    channels = Column(Integer)
    size_bytes = Column(BigInteger)
    quality_score = Column(Numeric)  # 0~10 rough quality score
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    project = relationship("Project", back_populates="audio_files")
    user = relationship("User", back_populates="audio_files")
    versions = relationship("AudioVersion", back_populates="audio_file", cascade="all, delete-orphan")
    transcriptions = relationship("Transcription", back_populates="audio_file")


class AudioVersion(Base):
    __tablename__ = "audio_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audio_id = Column(UUID(as_uuid=True), ForeignKey("audio_files.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(Text, nullable=False)  # 'original', 'converted', 'silence_annotated', 'normalized'
    
    # Store processed audio data as binary
    data = Column(LargeBinary, nullable=False)
    
    # Store format and metadata
    format = Column(Text)  # 'wav', 'mp3', etc.
    content_type = Column(Text)  # 'audio/wav', 'audio/mpeg', etc.
    
    info = Column(JSONB)  # Parameters and silence annotations
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    audio_file = relationship("AudioFile", back_populates="versions")