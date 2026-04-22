from typing import Optional, List
from datetime import datetime
from sqlmodel import select, and_
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.todo import ToDo


async def create_todo(data: ToDo, session: AsyncSession) -> ToDo:
    session.add(data)
    await session.commit()
    await session.refresh(data)
    return data


async def get_todo(id: int, session: AsyncSession) -> ToDo:
    result = await session.execute(select(ToDo).where(ToDo.id == id))
    return result.scalar_one_or_none()


async def get_todo_by_external_id(external_id: str, session: AsyncSession) -> Optional[ToDo]:
    result = await session.execute(select(ToDo).where(ToDo.external_id == external_id))
    return result.scalar_one_or_none()


async def get_all_todos(session: AsyncSession):
    result = await session.execute(select(ToDo))
    return result.scalars().all()


async def get_todos_by_filters(
    session: AsyncSession,
    completed: Optional[bool] = None,
    keyword: Optional[str] = None,
    created_after: Optional[datetime] = None,
    created_before: Optional[datetime] = None,
) -> List[ToDo]:
    query = select(ToDo)
    conditions = []
    
    if completed is not None:
        conditions.append(ToDo.completed == completed)
    
    if keyword:
        keyword_pattern = f"%{keyword}%"
        conditions.append(ToDo.title.ilike(keyword_pattern))
    
    if created_after:
        conditions.append(ToDo.created_at >= created_after)
    
    if created_before:
        conditions.append(ToDo.created_at <= created_before)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    result = await session.execute(query)
    return result.scalars().all()


async def update_todo(existing: ToDo, data: dict, session: AsyncSession) -> ToDo:
    for key, value in data.items():
        setattr(existing, key, value)
    existing.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(existing)
    return existing


async def delete_todo(todo: ToDo, session: AsyncSession):
    await session.delete(todo)
    await session.commit()


async def upsert_todo_by_external_id(
    external_id: Optional[str],
    data: dict,
    session: AsyncSession
) -> tuple[ToDo, str]:
    if external_id:
        existing = await get_todo_by_external_id(external_id, session)
        if existing:
            return await update_todo(existing, data, session), "updated"
    
    data["external_id"] = external_id
    todo = ToDo(**data)
    return await create_todo(todo, session), "created"
