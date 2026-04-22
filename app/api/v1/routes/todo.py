from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime
import io

from app.schemas.todo import (
    ToDoCreate,
    ToDoRead,
    ToDoUpdate,
    ImportRequest,
    ImportSummary,
)
from app.schemas.collaboration import (
    ToDoDetail,
    PaginatedActivities,
    ActivityRead,
)
from app.db.session import get_session
from app.services import todo as service
from app.services import import_export as ie_service
from app.services import activity as activity_service

router = APIRouter(prefix="/todos", tags=["ToDos"])


@router.post("/", response_model=ToDoRead)
async def create(todo: ToDoCreate, session: AsyncSession = Depends(get_session)):
    return await service.create_todo_service(todo, session)


@router.get("/", response_model=List[ToDoRead])
async def read_all(session: AsyncSession = Depends(get_session)):
    return await service.get_all_todos_service(session)


@router.get("/{todo_id}", response_model=ToDoRead)
async def read_one(todo_id: int, session: AsyncSession = Depends(get_session)):
    return await service.get_todo_service(todo_id, session)


@router.get("/{todo_id}/detail", response_model=ToDoDetail)
async def read_detail(todo_id: int, session: AsyncSession = Depends(get_session)):
    return await service.get_todo_detail_service(todo_id, session)


@router.get("/{todo_id}/activities", response_model=PaginatedActivities)
async def read_activities(
    todo_id: int,
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    session: AsyncSession = Depends(get_session),
):
    items, total, pages = await activity_service.get_activities_by_todo_id_paginated_service(
        todo_id=todo_id,
        session=session,
        page=page,
        size=size
    )
    return PaginatedActivities(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=pages
    )


@router.put("/{todo_id}", response_model=ToDoRead)
async def update(
    todo_id: int, todo: ToDoUpdate, session: AsyncSession = Depends(get_session)
):
    return await service.update_todo_service(todo_id, todo, session)


@router.delete("/{todo_id}")
async def delete(todo_id: int, session: AsyncSession = Depends(get_session)):
    await service.delete_todo_service(todo_id, session)
    return {"message": "Deleted"}


@router.post("/import/json", response_model=ImportSummary)
async def import_json(
    request: ImportRequest,
    dry_run: bool = Query(False, description="仅校验，不写入数据库"),
    session: AsyncSession = Depends(get_session),
):
    return await ie_service.process_batch_import(
        items=request.items,
        session=session,
        dry_run=dry_run,
    )


@router.post("/import/csv", response_model=ImportSummary)
async def import_csv(
    file: UploadFile = File(..., description="CSV文件"),
    dry_run: bool = Query(False, description="仅校验，不写入数据库"),
    session: AsyncSession = Depends(get_session),
):
    if not file.filename or not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="必须上传CSV文件")
    
    try:
        content = await file.read()
        text_content = content.decode('utf-8')
        items_data = ie_service.parse_csv_data(text_content)
        items = [ie_service.convert_to_import_item(item) for item in items_data]
        
        return await ie_service.process_batch_import(
            items=items,
            session=session,
            dry_run=dry_run,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")


@router.get("/export/json")
async def export_json(
    completed: Optional[bool] = Query(None, description="按完成状态筛选"),
    keyword: Optional[str] = Query(None, description="按标题关键词搜索"),
    created_after: Optional[datetime] = Query(None, description="创建时间之后"),
    created_before: Optional[datetime] = Query(None, description="创建时间之前"),
    session: AsyncSession = Depends(get_session),
):
    json_data = await ie_service.export_todos_to_json(
        session=session,
        completed=completed,
        keyword=keyword,
        created_after=created_after,
        created_before=created_before,
    )
    
    return StreamingResponse(
        io.StringIO(json_data),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=todos_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        },
    )


@router.get("/export/csv")
async def export_csv(
    completed: Optional[bool] = Query(None, description="按完成状态筛选"),
    keyword: Optional[str] = Query(None, description="按标题关键词搜索"),
    created_after: Optional[datetime] = Query(None, description="创建时间之后"),
    created_before: Optional[datetime] = Query(None, description="创建时间之前"),
    session: AsyncSession = Depends(get_session),
):
    csv_data = await ie_service.export_todos_to_csv(
        session=session,
        completed=completed,
        keyword=keyword,
        created_after=created_after,
        created_before=created_before,
    )
    
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=todos_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        },
    )
