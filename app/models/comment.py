from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship
from app.models.todo import ToDo


class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    todo_id: int = Field(foreign_key="todo.id", index=True)
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    todo: Optional[ToDo] = Relationship(back_populates="comments")
