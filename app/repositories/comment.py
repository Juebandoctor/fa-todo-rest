from typing import Optional, List, Tuple
from datetime import datetime
from sqlmodel import select, func
from sqlmodel.ext.asyncio.session import AsyncSession
from math import ceil
from app.models.comment import Comment


async def create_comment(data: Comment, session: AsyncSession) -> Comment:
    session.add(data)
    await session.commit()
    await session.refresh(data)
    return data


async def get_comment(id: int, session: AsyncSession) -> Optional[Comment]:
    result = await session.execute(select(Comment).where(Comment.id == id))
    return result.scalar_one_or_none()


async def get_comments_by_todo_id_paginated(
    todo_id: int,
    session: AsyncSession,
    page: int = 1,
    size: int = 20
) -> Tuple[List[Comment], int, int]:
    count_stmt = select(func.count(Comment.id)).where(Comment.todo_id == todo_id)
    count_result = await session.execute(count_stmt)
    total = count_result.scalar() or 0
    
    offset = (page - 1) * size
    stmt = (
        select(Comment)
        .where(Comment.todo_id == todo_id)
        .order_by(Comment.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    result = await session.execute(stmt)
    items = result.scalars().all()
    
    pages = ceil(total / size) if size > 0 else 0
    
    return list(items), total, pages


async def get_latest_comment_by_todo_id(
    todo_id: int,
    session: AsyncSession
) -> Optional[Comment]:
    stmt = (
        select(Comment)
        .where(Comment.todo_id == todo_id)
        .order_by(Comment.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_comment(existing: Comment, data: dict, session: AsyncSession) -> Comment:
    for key, value in data.items():
        setattr(existing, key, value)
    existing.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(existing)
    return existing


async def delete_comment(comment: Comment, session: AsyncSession):
    await session.delete(comment)
    await session.commit()
