from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class ToDo(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    external_id: Optional[str] = Field(default=None, unique=True, index=True)
    title: str
    description: Optional[str]
    completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
