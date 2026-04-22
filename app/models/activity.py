from typing import Optional
from datetime import datetime
from enum import Enum as PyEnum
from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from app.models.todo import ToDo


class ActivityType(str, PyEnum):
    TODO_CREATED = "todo_created"
    TODO_UPDATED = "todo_updated"
    TODO_COMPLETED = "todo_completed"
    TODO_REOPENED = "todo_reopened"
    COMMENT_ADDED = "comment_added"
    COMMENT_DELETED = "comment_deleted"


class Activity(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    todo_id: int = Field(foreign_key="todo.id", index=True)
    activity_type: ActivityType
    details: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    todo: Optional[ToDo] = Relationship(back_populates="activities")
