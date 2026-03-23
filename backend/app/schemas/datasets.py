from typing import Optional
from pydantic import BaseModel


class DatasetCreate(BaseModel):
    name: str
    description: Optional[str] = None


class DatasetRead(DatasetCreate):
    id: str
