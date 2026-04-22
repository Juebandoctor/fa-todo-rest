from typing import Optional, List, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class ActivityType(str, Enum):
    TODO_CREATED = "todo_created"
    TODO_UPDATED = "todo_updated"
    TODO_COMPLETED = "todo_completed"
    TODO_REOPENED = "todo_reopened"
    COMMENT_ADDED = "comment_added"
    COMMENT_DELETED = "comment_deleted"


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    todo_id: int
    content: str
    created_at: datetime
    updated_at: datetime


class CommentUpdate(BaseModel):
    content: Optional[str] = Field(None, min_length=1, max_length=1000)


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    todo_id: int
    activity_type: ActivityType
    details: Optional[dict]
    created_at: datetime


class PaginatedComments(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    items: List[CommentRead]
    total: int
    page: int
    size: int
    pages: int


class PaginatedActivities(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    items: List[ActivityRead]
    total: int
    page: int
    size: int
    pages: int


class ToDoDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    external_id: Optional[str]
    title: str
    description: Optional[str]
    completed: bool
    created_at: datetime
    updated_at: datetime
    latest_comment: Optional[CommentRead] = None
    recent_activities: List[ActivityRead] = []
