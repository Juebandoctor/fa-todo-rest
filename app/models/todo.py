from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.activity import Activity


class ToDo(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    external_id: Optional[str] = Field(default=None, unique=True, index=True)
    title: str
    description: Optional[str]
    completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    comments: List["Comment"] = Relationship(back_populates="todo")
    activities: List["Activity"] = Relationship(back_populates="todo")
