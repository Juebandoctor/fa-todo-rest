from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Dict, Any
from app.schemas.todo import ToDoCreate, ToDoUpdate
from app.schemas.collaboration import ToDoDetail
from app.models.todo import ToDo
from app.models.activity import ActivityType
from app.repositories import todo as repo
from app.repositories import activity as activity_repo
from app.repositories import comment as comment_repo


async def create_todo_service(data: ToDoCreate, session: AsyncSession):
    todo_data = data.model_dump()
    model = ToDo(**todo_data)
    todo = await repo.create_todo(model, session)
    
    await activity_repo.create_activity(
        todo_id=todo.id,
        activity_type=ActivityType.TODO_CREATED,
        details={
            "title": todo.title,
            "description": todo.description
        },
        session=session
    )
    
    return todo


async def get_todo_service(todo_id: int, session: AsyncSession):
    todo = await repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    return todo


async def get_todo_detail_service(todo_id: int, session: AsyncSession) -> Dict[str, Any]:
    todo = await repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    
    latest_comment = await comment_repo.get_latest_comment_by_todo_id(todo_id, session)
    recent_activities = await activity_repo.get_recent_activities_by_todo_id(todo_id, session, limit=5)
    
    result = {
        "id": todo.id,
        "external_id": todo.external_id,
        "title": todo.title,
        "description": todo.description,
        "completed": todo.completed,
        "created_at": todo.created_at,
        "updated_at": todo.updated_at,
        "latest_comment": latest_comment,
        "recent_activities": recent_activities
    }
    
    return result


async def get_all_todos_service(session: AsyncSession):
    return await repo.get_all_todos(session)


async def update_todo_service(
    todo_id: int, update_data: ToDoUpdate, session: AsyncSession
):
    todo = await repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        return todo
    
    old_title = todo.title
    old_description = todo.description
    old_completed = todo.completed
    
    updated_todo = await repo.update_todo(todo, update_dict, session)
    
    title_changed = "title" in update_dict and update_dict["title"] != old_title
    description_changed = "description" in update_dict and update_dict["description"] != old_description
    completed_changed = "completed" in update_dict and update_dict["completed"] != old_completed
    
    if title_changed or description_changed:
        details = {}
        if title_changed:
            details["old_title"] = old_title
            details["new_title"] = updated_todo.title
        if description_changed:
            details["old_description"] = old_description
            details["new_description"] = updated_todo.description
        
        await activity_repo.create_activity(
            todo_id=todo_id,
            activity_type=ActivityType.TODO_UPDATED,
            details=details,
            session=session
        )
    
    if completed_changed:
        new_completed = update_dict["completed"]
        activity_type = ActivityType.TODO_COMPLETED if new_completed else ActivityType.TODO_REOPENED
        await activity_repo.create_activity(
            todo_id=todo_id,
            activity_type=activity_type,
            details={},
            session=session
        )
    
    return updated_todo


async def delete_todo_service(todo_id: int, session: AsyncSession):
    todo = await repo.get_todo(todo_id, session)
    if not todo:
        raise HTTPException(404, detail="ToDo not found")
    await repo.delete_todo(todo, session)
