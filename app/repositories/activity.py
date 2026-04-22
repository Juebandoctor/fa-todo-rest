from typing import Optional, List, Tuple
from datetime import datetime
from sqlmodel import select, func
from sqlmodel.ext.asyncio.session import AsyncSession
from math import ceil
from app.models.activity import Activity, ActivityType


async def create_activity(
    todo_id: int,
    activity_type: ActivityType,
    details: Optional[dict],
    session: AsyncSession
) -> Activity:
    activity = Activity(
        todo_id=todo_id,
        activity_type=activity_type,
        details=details
    )
    session.add(activity)
    await session.commit()
    await session.refresh(activity)
    return activity


async def get_activity(id: int, session: AsyncSession) -> Optional[Activity]:
    result = await session.execute(select(Activity).where(Activity.id == id))
    return result.scalar_one_or_none()


async def get_activities_by_todo_id_paginated(
    todo_id: int,
    session: AsyncSession,
    page: int = 1,
    size: int = 20
) -> Tuple[List[Activity], int, int]:
    count_stmt = select(func.count(Activity.id)).where(Activity.todo_id == todo_id)
    count_result = await session.execute(count_stmt)
    total = count_result.scalar() or 0
    
    offset = (page - 1) * size
    stmt = (
        select(Activity)
        .where(Activity.todo_id == todo_id)
        .order_by(Activity.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    result = await session.execute(stmt)
    items = result.scalars().all()
    
    pages = ceil(total / size) if size > 0 else 0
    
    return list(items), total, pages


async def get_recent_activities_by_todo_id(
    todo_id: int,
    session: AsyncSession,
    limit: int = 5
) -> List[Activity]:
    stmt = (
        select(Activity)
        .where(Activity.todo_id == todo_id)
        .order_by(Activity.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
