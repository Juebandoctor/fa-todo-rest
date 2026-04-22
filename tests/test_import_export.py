import pytest
import json
import io
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.asyncio
class TestDryRun:
    async def test_dry_run_does_not_write_to_db(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_001",
                    "title": "Test Dry Run",
                    "description": "This should not be saved",
                    "completed": False
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=true",
            json=import_data
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["dry_run"] is True
        assert result["total"] == 1
        assert result["success"] == 1
        assert result["created"] == 0
        assert result["updated"] == 0
        assert result["failed"] == 0
        assert result["details"][0]["action"] == "created"
        
        get_response = await client.get("/todos/")
        todos = get_response.json()
        assert len(todos) == 0

    async def test_dry_run_reports_validation_errors(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_001",
                    "title": "",
                    "description": "Empty title",
                    "completed": False
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=true",
            json=import_data
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["dry_run"] is True
        assert result["total"] == 1
        assert result["success"] == 0
        assert result["failed"] == 1
        assert "标题不能为空" in result["details"][0]["error"]


@pytest.mark.asyncio
class TestUpsert:
    async def test_create_new_todo_when_external_id_not_exists(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_100",
                    "title": "New Task",
                    "description": "First task",
                    "completed": False
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["total"] == 1
        assert result["success"] == 1
        assert result["created"] == 1
        assert result["updated"] == 0
        assert result["details"][0]["action"] == "created"
        
        get_response = await client.get("/todos/")
        todos = get_response.json()
        assert len(todos) == 1
        assert todos[0]["external_id"] == "ext_100"
        assert todos[0]["title"] == "New Task"

    async def test_update_existing_todo_when_external_id_exists(self, client: AsyncClient):
        import_data_1 = {
            "items": [
                {
                    "external_id": "ext_200",
                    "title": "Original Title",
                    "description": "Original description",
                    "completed": False
                }
            ]
        }
        
        response1 = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data_1
        )
        assert response1.status_code == 200
        result1 = response1.json()
        assert result1["created"] == 1
        
        import_data_2 = {
            "items": [
                {
                    "external_id": "ext_200",
                    "title": "Updated Title",
                    "description": "Updated description",
                    "completed": True
                }
            ]
        }
        
        response2 = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data_2
        )
        assert response2.status_code == 200
        result2 = response2.json()
        
        assert result2["total"] == 1
        assert result2["success"] == 1
        assert result2["created"] == 0
        assert result2["updated"] == 1
        assert result2["details"][0]["action"] == "updated"
        
        get_response = await client.get("/todos/")
        todos = get_response.json()
        assert len(todos) == 1
        assert todos[0]["external_id"] == "ext_200"
        assert todos[0]["title"] == "Updated Title"
        assert todos[0]["description"] == "Updated description"
        assert todos[0]["completed"] is True

    async def test_duplicate_import_does_not_create_duplicates(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_300",
                    "title": "Test Task",
                    "completed": False
                }
            ]
        }
        
        for _ in range(3):
            response = await client.post(
                "/todos/import/json?dry_run=false",
                json=import_data
            )
            assert response.status_code == 200
        
        get_response = await client.get("/todos/")
        todos = get_response.json()
        assert len(todos) == 1
        assert todos[0]["external_id"] == "ext_300"


@pytest.mark.asyncio
class TestDuplicateExternalId:
    async def test_same_external_id_in_same_request_fails(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_dup_1",
                    "title": "First Task",
                    "completed": False
                },
                {
                    "external_id": "ext_dup_1",
                    "title": "Second Task",
                    "completed": True
                },
                {
                    "external_id": "ext_dup_2",
                    "title": "Valid Task",
                    "completed": False
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["total"] == 3
        assert result["success"] == 1
        assert result["failed"] == 2
        
        duplicate_errors = [d for d in result["details"] if d["error"] and "重复的external_id" in d["error"]]
        assert len(duplicate_errors) == 2
        assert duplicate_errors[0]["external_id"] == "ext_dup_1"
        assert duplicate_errors[1]["external_id"] == "ext_dup_1"
        
        valid = [d for d in result["details"] if d["success"]]
        assert len(valid) == 1
        assert valid[0]["external_id"] == "ext_dup_2"

    async def test_invalid_rows_do_not_affect_valid_rows(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "ext_valid_1",
                    "title": "Valid Task 1",
                    "completed": False
                },
                {
                    "external_id": "ext_valid_2",
                    "title": "",
                    "description": "Empty title",
                    "completed": False
                },
                {
                    "external_id": "ext_valid_3",
                    "title": "Valid Task 3",
                    "completed": True
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["total"] == 3
        assert result["success"] == 2
        assert result["failed"] == 1
        
        get_response = await client.get("/todos/")
        todos = get_response.json()
        assert len(todos) == 2
        
        external_ids = [t["external_id"] for t in todos]
        assert "ext_valid_1" in external_ids
        assert "ext_valid_3" in external_ids


@pytest.mark.asyncio
class TestExportFilters:
    async def setup_todos(self, client: AsyncClient):
        import_data = {
            "items": [
                {
                    "external_id": "exp_1",
                    "title": "Buy milk",
                    "description": "Shopping item",
                    "completed": False
                },
                {
                    "external_id": "exp_2",
                    "title": "Buy eggs",
                    "description": "Shopping item",
                    "completed": True
                },
                {
                    "external_id": "exp_3",
                    "title": "Read book",
                    "description": "Personal",
                    "completed": False
                }
            ]
        }
        
        response = await client.post(
            "/todos/import/json?dry_run=false",
            json=import_data
        )
        assert response.status_code == 200

    async def test_export_all_todos(self, client: AsyncClient):
        await self.setup_todos(client)
        
        response = await client.get("/todos/export/json")
        assert response.status_code == 200
        
        todos = response.json()
        assert len(todos) == 3

    async def test_export_filter_by_completed(self, client: AsyncClient):
        await self.setup_todos(client)
        
        response = await client.get("/todos/export/json?completed=true")
        assert response.status_code == 200
        
        todos = response.json()
        assert len(todos) == 1
        assert todos[0]["title"] == "Buy eggs"
        assert todos[0]["completed"] is True
        
        response2 = await client.get("/todos/export/json?completed=false")
        todos2 = response2.json()
        assert len(todos2) == 2

    async def test_export_filter_by_keyword(self, client: AsyncClient):
        await self.setup_todos(client)
        
        response = await client.get("/todos/export/json?keyword=Buy")
        assert response.status_code == 200
        
        todos = response.json()
        assert len(todos) == 2
        
        titles = [t["title"] for t in todos]
        assert "Buy milk" in titles
        assert "Buy eggs" in titles

    async def test_export_csv_format(self, client: AsyncClient):
        await self.setup_todos(client)
        
        response = await client.get("/todos/export/csv")
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")
        
        csv_content = response.text
        lines = csv_content.strip().split("\n")
        assert len(lines) >= 4
        
        headers = lines[0].split(",")
        assert "id" in headers[0]
        assert "external_id" in headers[1]
        assert "title" in headers[2]

    async def test_export_combined_filters(self, client: AsyncClient):
        await self.setup_todos(client)
        
        response = await client.get("/todos/export/json?keyword=Buy&completed=false")
        assert response.status_code == 200
        
        todos = response.json()
        assert len(todos) == 1
        assert todos[0]["title"] == "Buy milk"
        assert todos[0]["completed"] is False
