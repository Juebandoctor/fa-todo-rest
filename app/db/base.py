from sqlmodel import SQLModel
from app.models.todo import ToDo
from app.models.comment import Comment
from app.models.activity import Activity


def get_metadata():
    return SQLModel.metadata
