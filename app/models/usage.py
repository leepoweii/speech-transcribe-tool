from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Integer, Numeric, Text, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class UsageEvent(Base):
    __tablename__ = "usage_events"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), index=True)
    kind = Column(Text, nullable=False)  # 'upload', 'transcribe', 'summary'
    audio_id = Column(UUID(as_uuid=True))
    chunk_index = Column(Integer)
    input_seconds = Column(Numeric)
    output_tokens = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="usage_events")