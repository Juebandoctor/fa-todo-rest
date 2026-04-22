from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List, Tuple
from app.schemas.collaboration import ActivityType
from app.repositories import activity as activity_repo
from app.repositories import todo as todo_repo
from app.models.activity import Activity


async def get_activity_service(activity_id: int, session: AsyncSession):
    activity = await activity_repo.get_activity(activity_id, session)
    if not activity:
        raise HTTPException(404, detail="Activity not found")
    return activity


async def get_activities_by_todo_id_paginated_service(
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
    
    return await activity_repo.get_activities_by_todo_id_paginated(todo_id, session, page, size)


async def get_recent_activities_by_todo_id_service(
    todo_id: int,
    session: AsyncSession,
    limit: int = 5
):
    return await activity_repo.get_recent_activities_by_todo_id(todo_id, session, limit)
