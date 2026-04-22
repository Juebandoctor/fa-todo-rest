from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List, Tuple
from app.schemas.collaboration import CommentCreate, CommentUpdate
from app.models.comment import Comment
from app.models.activity import ActivityType
from app.repositories import comment as comment_repo
from app.repositories import todo as todo_repo
from app.repositories import activity as activity_repo


async def create_comment_service(
    todo_id: int,
    data: CommentCreate,
    session: AsyncSession
):
    todo = await todo_repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    
    comment_data = data.model_dump()
    comment_data["todo_id"] = todo_id
    model = Comment(**comment_data)
    comment = await comment_repo.create_comment(model, session)
    
    await activity_repo.create_activity(
        todo_id=todo_id,
        activity_type=ActivityType.COMMENT_ADDED,
        details={
            "comment_id": comment.id,
            "content_preview": comment.content[:100] if len(comment.content) > 100 else comment.content
        },
        session=session
    )
    
    return comment


async def get_comment_service(comment_id: int, session: AsyncSession):
    comment = await comment_repo.get_comment(comment_id, session)
    if not comment:
        raise HTTPException(404, detail="Comment not found")
    return comment


async def get_comments_by_todo_id_paginated_service(
    todo_id: int,
    session: AsyncSession,
    page: int = 1,
    size: int = 20
):
    todo = await todo_repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    
    if page < 1:
        page = 1
    if size < 1 or size > 100:
        size = 20
    
    return await comment_repo.get_comments_by_todo_id_paginated(todo_id, session, page, size)


async def update_comment_service(
    comment_id: int,
    update_data: CommentUpdate,
    session: AsyncSession
):
    comment = await comment_repo.get_comment(comment_id, session)
    if not comment:
        raise HTTPException(404, detail="Comment not found")
    
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        return comment
    
    updated_comment = await comment_repo.update_comment(comment, update_dict, session)
    
    await activity_repo.create_activity(
        todo_id=updated_comment.todo_id,
        activity_type=ActivityType.TODO_UPDATED,
        details={
            "action": "comment_updated",
            "comment_id": updated_comment.id,
            "content_preview": updated_comment.content[:100] if len(updated_comment.content) > 100 else updated_comment.content
        },
        session=session
    )
    
    return updated_comment


async def delete_comment_service(comment_id: int, session: AsyncSession):
    comment = await comment_repo.get_comment(comment_id, session)
    if not comment:
        raise HTTPException(404, detail="Comment not found")
    
    todo_id = comment.todo_id
    comment_id_to_delete = comment.id
    content_preview = comment.content[:100] if len(comment.content) > 100 else comment.content
    
    await comment_repo.delete_comment(comment, session)
    
    await activity_repo.create_activity(
        todo_id=todo_id,
        activity_type=ActivityType.COMMENT_DELETED,
        details={
            "comment_id": comment_id_to_delete,
            "content_preview": content_preview
        },
        session=session
    )
