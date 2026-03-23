"""Dataset and document models."""
import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Text, Column, Integer, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base
import enum


class DocumentStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentType(str, enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    CSV = "csv"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    TEXT = "text"
    URL = "url"
    DATABASE = "database"
    API = "api"
    UNKNOWN = "unknown"


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    chunk_size = Column(Integer, default=512)
    chunk_overlap = Column(Integer, default=50)
    chunking_strategy = Column(String(50), default="recursive")  # fixed, recursive, semantic
    embedding_model = Column(String(100), default="text-embedding-3-small")
    vector_namespace = Column(String(255))  # For namespace isolation in vector DB
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata_ = Column("metadata", JSONB, default=dict)

    workspace = relationship("Workspace", back_populates="datasets")
    documents = relationship("Document", back_populates="dataset", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="dataset")


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(50))
    document_type = Column(Enum(DocumentType), default=DocumentType.UNKNOWN)
    storage_path = Column(String(1000))  # S3 key, GCS path, or local path
    status = Column(Enum(DocumentStatus), default=DocumentStatus.PENDING)
    page_count = Column(Integer)
    extracted_text = Column(Text)
    metadata_ = Column("metadata", JSONB, default=dict)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    start_char = Column(Integer)
    end_char = Column(Integer)
    page_number = Column(Integer)
    metadata_ = Column("metadata", JSONB, default=dict)
    vector_id = Column(String(255))  # ID in vector DB
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")
