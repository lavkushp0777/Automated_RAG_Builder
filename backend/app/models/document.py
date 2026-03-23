from datetime import datetime
from typing import List, Optional

from sqlmodel import SQLModel, Field
import uuid


class Document(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True, index=True)
    dataset_id: str = Field(index=True, foreign_key="dataset.id")
    content: str
    embedding: Optional[str] = None  # JSON-encoded list for simplicity
    created_at: datetime = Field(default_factory=datetime.utcnow)

