import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Text, UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transcription_id = Column(UUID(as_uuid=True), ForeignKey("transcriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    model = Column(Text)
    summary_md = Column(Text)
    extract_json = Column(JSONB)  # Machine-readable structure
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    transcription = relationship("Transcription", back_populates="summaries")