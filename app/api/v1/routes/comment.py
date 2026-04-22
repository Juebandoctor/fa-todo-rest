from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.schemas.collaboration import (
    CommentCreate,
    CommentRead,
    CommentUpdate,
    PaginatedComments,
)
from app.db.session import get_session
from app.services import comment as comment_service

router = APIRouter(prefix="/comments", tags=["Comments"])


@router.post("/", response_model=CommentRead)
async def create(
    todo_id: int = Query(..., description="任务ID"),
    comment: CommentCreate = ...,
    session: AsyncSession = Depends(get_session),
):
    return await comment_service.create_comment_service(todo_id, comment, session)


@router.get("/{comment_id}", response_model=CommentRead)
async def read_one(comment_id: int, session: AsyncSession = Depends(get_session)):
    return await comment_service.get_comment_service(comment_id, session)


@router.get("/", response_model=PaginatedComments)
async def read_by_todo(
    todo_id: int = Query(..., description="任务ID"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    session: AsyncSession = Depends(get_session),
):
    items, total, pages = await comment_service.get_comments_by_todo_id_paginated_service(
        todo_id=todo_id,
        session=session,
        page=page,
        size=size
    )
    return PaginatedComments(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=pages
    )


@router.put("/{comment_id}", response_model=CommentRead)
async def update(
    comment_id: int,
    comment: CommentUpdate,
    session: AsyncSession = Depends(get_session),
):
    return await comment_service.update_comment_service(comment_id, comment, session)


@router.delete("/{comment_id}")
async def delete(comment_id: int, session: AsyncSession = Depends(get_session)):
    await comment_service.delete_comment_service(comment_id, session)
    return {"message": "Deleted"}
