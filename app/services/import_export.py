import csv
import io
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlmodel.ext.asyncio.session import AsyncSession
from app.schemas.todo import (
    ImportItem,
    ImportRowResult,
    ImportSummary,
)
from app.repositories import todo as repo


def parse_boolean(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ("true", "1", "yes", "on")
    return False


def validate_item(item: Dict[str, Any], index: int) -> Optional[str]:
    title = item.get("title")
    if not title or not str(title).strip():
        return f"标题不能为空"
    if len(str(title)) > 100:
        return f"标题长度不能超过100字符"
    
    description = item.get("description")
    if description and len(str(description)) > 300:
        return f"描述长度不能超过300字符"
    
    external_id = item.get("external_id")
    if external_id and len(str(external_id)) > 100:
        return f"external_id长度不能超过100字符"
    
    return None


def check_duplicate_external_ids(items: List[Dict[str, Any]]) -> Dict[str, List[int]]:
    external_id_indices: Dict[str, List[int]] = {}
    for idx, item in enumerate(items):
        external_id = item.get("external_id")
        if external_id:
            external_id_str = str(external_id).strip()
            if external_id_str:
                if external_id_str not in external_id_indices:
                    external_id_indices[external_id_str] = []
                external_id_indices[external_id_str].append(idx)
    
    duplicates = {eid: indices for eid, indices in external_id_indices.items() if len(indices) > 1}
    return duplicates


def parse_json_data(data: str) -> List[Dict[str, Any]]:
    try:
        parsed = json.loads(data)
        if isinstance(parsed, list):
            return parsed
        elif isinstance(parsed, dict):
            if "items" in parsed:
                items = parsed.get("items", [])
                if isinstance(items, list):
                    return items
            return [parsed]
        else:
            raise ValueError("无效的JSON格式，需要数组或包含items的对象")
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON解析错误: {str(e)}")


def parse_csv_data(data: str) -> List[Dict[str, Any]]:
    try:
        csv_file = io.StringIO(data)
        reader = csv.DictReader(csv_file)
        items = []
        for row in reader:
            item = {}
            for key, value in row.items():
                item[key.strip()] = value.strip() if value else None
            items.append(item)
        return items
    except Exception as e:
        raise ValueError(f"CSV解析错误: {str(e)}")


def convert_to_import_item(data: Dict[str, Any]) -> ImportItem:
    external_id = data.get("external_id")
    if external_id is not None:
        external_id = str(external_id).strip()
        if not external_id:
            external_id = None
    
    title = str(data.get("title", "")).strip()
    description = data.get("description")
    if description is not None:
        description = str(description).strip()
        if not description:
            description = None
    
    completed = parse_boolean(data.get("completed", False))
    
    return ImportItem(
        external_id=external_id,
        title=title,
        description=description,
        completed=completed,
    )


async def process_batch_import(
    items: List[ImportItem],
    session: AsyncSession,
    dry_run: bool = False
) -> ImportSummary:
    results: List[ImportRowResult] = []
    success_count = 0
    created_count = 0
    updated_count = 0
    failed_count = 0
    
    items_list = [item.model_dump() for item in items]
    duplicates = check_duplicate_external_ids(items_list)
    duplicate_indices = set()
    for eid, indices in duplicates.items():
        for idx in indices:
            duplicate_indices.add(idx)
    
    for idx, item in enumerate(items):
        item_dict = item.model_dump()
        row_result = ImportRowResult(
            row_index=idx,
            success=False,
            action=None,
            external_id=item.external_id,
            title=item.title,
            error=None,
        )
        
        if idx in duplicate_indices:
            row_result.error = f"重复的external_id: {item.external_id}"
            failed_count += 1
            results.append(row_result)
            continue
        
        validation_error = validate_item(item_dict, idx)
        if validation_error:
            row_result.error = validation_error
            failed_count += 1
            results.append(row_result)
            continue
        
        try:
            if dry_run:
                if item.external_id:
                    existing = await repo.get_todo_by_external_id(item.external_id, session)
                    if existing:
                        row_result.action = "updated"
                    else:
                        row_result.action = "created"
                else:
                    row_result.action = "created"
                row_result.success = True
                success_count += 1
            else:
                data = {
                    "title": item.title,
                    "description": item.description,
                    "completed": item.completed,
                }
                _, action = await repo.upsert_todo_by_external_id(
                    item.external_id, data, session
                )
                row_result.action = action
                row_result.success = True
                success_count += 1
                if action == "created":
                    created_count += 1
                elif action == "updated":
                    updated_count += 1
        except Exception as e:
            row_result.error = f"处理失败: {str(e)}"
            failed_count += 1
        
        results.append(row_result)
    
    return ImportSummary(
        total=len(items),
        success=success_count,
        created=created_count,
        updated=updated_count,
        failed=failed_count,
        dry_run=dry_run,
        details=results,
    )


async def export_todos_to_json(
    session: AsyncSession,
    completed: Optional[bool] = None,
    keyword: Optional[str] = None,
    created_after: Optional[datetime] = None,
    created_before: Optional[datetime] = None,
) -> str:
    todos = await repo.get_todos_by_filters(
        session,
        completed=completed,
        keyword=keyword,
        created_after=created_after,
        created_before=created_before,
    )
    
    result = []
    for todo in todos:
        result.append({
            "id": todo.id,
            "external_id": todo.external_id,
            "title": todo.title,
            "description": todo.description,
            "completed": todo.completed,
            "created_at": todo.created_at.isoformat() if todo.created_at else None,
            "updated_at": todo.updated_at.isoformat() if todo.updated_at else None,
        })
    
    return json.dumps(result, ensure_ascii=False, indent=2)


async def export_todos_to_csv(
    session: AsyncSession,
    completed: Optional[bool] = None,
    keyword: Optional[str] = None,
    created_after: Optional[datetime] = None,
    created_before: Optional[datetime] = None,
) -> str:
    todos = await repo.get_todos_by_filters(
        session,
        completed=completed,
        keyword=keyword,
        created_after=created_after,
        created_before=created_before,
    )
    
    output = io.StringIO()
    fieldnames = [
        "id", "external_id", "title", "description",
        "completed", "created_at", "updated_at"
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    
    for todo in todos:
        writer.writerow({
            "id": todo.id,
            "external_id": todo.external_id or "",
            "title": todo.title,
            "description": todo.description or "",
            "completed": str(todo.completed).lower(),
            "created_at": todo.created_at.isoformat() if todo.created_at else "",
            "updated_at": todo.updated_at.isoformat() if todo.updated_at else "",
        })
    
    return output.getvalue()
