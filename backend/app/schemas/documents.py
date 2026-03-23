from pydantic import BaseModel
from typing import Optional


class DocumentCreate(BaseModel):
    dataset_id: str
    content: str


class DocumentRead(BaseModel):
    id: str
    dataset_id: str
    content: str
    created_at: Optional[str] = None
