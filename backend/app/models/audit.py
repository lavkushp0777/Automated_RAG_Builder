import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import enum


class AuditAction(str, enum.Enum):
    UPLOAD = "upload"
    INGEST = "ingest"
    DOWNLOAD = "download"
    EXPORT = "export"
    CHAT = "chat"
    AUTH = "auth"
    ADMIN = "admin"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=True)
    action = Column(Enum(AuditAction), nullable=False)
    target_type = Column(String(50))
    target_id = Column(String(100))
    detail = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
