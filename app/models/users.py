import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(Text, unique=True, nullable=False, index=True)
    name = Column(Text)
    avatar_url = Column(Text)
    is_member = Column(Boolean, default=False)
    plan = Column(Text)  # 'free', 'pro', 'team'
    member_since = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    oauth_accounts = relationship("OAuthAccount", back_populates="user", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="user")
    audio_files = relationship("AudioFile", back_populates="user")
    usage_events = relationship("UsageEvent", back_populates="user")


class OAuthAccount(Base):
    __tablename__ = "oauth_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(Text, nullable=False)  # 'google'
    provider_uid = Column(Text, nullable=False)
    access_token = Column(Text)
    refresh_token = Column(Text)
    expires_at = Column(DateTime(timezone=True))

    # Relationships
    user = relationship("User", back_populates="oauth_accounts")