"""User settings for API keys and model preferences."""
import uuid
import base64
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Text, Column
from app.core.database import Base
from sqlalchemy.dialects.postgresql import UUID


class UserSetting(Base):
    __tablename__ = "user_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    key = Column(String(100), nullable=False)
    value = Column(Text, nullable=False)  # base64 encoded for API keys
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
