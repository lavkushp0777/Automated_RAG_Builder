"""Integration/BYOI models for user-connected infrastructure."""
import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Text, Column, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base


class Integration(Base):
    __tablename__ = "integrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False)  # aws_s3, gcs, azure_blob, pinecone, weaviate, etc.
    is_active = Column(Boolean, default=True)
    config = Column(JSONB, default=dict)  # Encrypted config stored by IntegrationCredential
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="integrations")
    credentials = relationship("IntegrationCredential", back_populates="integration", uselist=False)


class IntegrationCredential(Base):
    __tablename__ = "integration_credentials"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("integrations.id"), nullable=False)
    encrypted_credentials = Column(Text, nullable=False)  # AES-256 encrypted JSON
    encryption_iv = Column(String(64))  # IV for decryption
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    integration = relationship("Integration", back_populates="credentials")
