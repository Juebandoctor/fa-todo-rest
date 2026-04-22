from typing import Optional, List, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class ToDoStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"


class ToDoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=300)
    external_id: Optional[str] = Field(None, max_length=100)


class ToDoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    external_id: Optional[str]
    title: str
    description: Optional[str]
    completed: bool
    created_at: datetime
    updated_at: datetime


class ToDoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None
    external_id: Optional[str] = None


class ImportItem(BaseModel):
    external_id: Optional[str] = Field(default=None)
    title: Optional[str] = Field(default=None)
    description: Optional[str] = Field(default=None)
    completed: Any = Field(default=False)


class ImportRowResult(BaseModel):
    row_index: int
    success: bool
    action: Optional[str]
    external_id: Optional[str]
    title: Optional[str]
    error: Optional[str]


class ImportSummary(BaseModel):
    total: int
    success: int
    created: int
    updated: int
    failed: int
    dry_run: bool
    details: List[ImportRowResult]


class ImportRequest(BaseModel):
    items: List[ImportItem]
