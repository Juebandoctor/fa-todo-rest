import pytest
import json
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.asyncio
class TestComments:
    async def create_todo(self, client: AsyncClient, title: str = "Test Todo") -> dict:
        response = await client.post("/todos/", json={"title": title})
        assert response.status_code == 200
        return response.json()

    async def test_create_comment(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "This is a test comment"}
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["todo_id"] == todo_id
        assert result["content"] == "This is a test comment"
        assert "created_at" in result
        assert "updated_at" in result

    async def test_get_comment(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        create_response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "Test comment"}
        )
        comment = create_response.json()
        
        get_response = await client.get(f"/comments/{comment['id']}")
        
        assert get_response.status_code == 200
        result = get_response.json()
        
        assert result["id"] == comment["id"]
        assert result["content"] == "Test comment"

    async def test_get_comment_not_found(self, client: AsyncClient):
        response = await client.get("/comments/99999")
        assert response.status_code == 404

    async def test_get_comments_paginated(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        for i in range(5):
            await client.post(
                f"/comments/?todo_id={todo_id}",
                json={"content": f"Comment {i}"}
            )
        
        response = await client.get(f"/comments/?todo_id={todo_id}&page=1&size=3")
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["total"] == 5
        assert result["page"] == 1
        assert result["size"] == 3
        assert result["pages"] == 2
        assert len(result["items"]) == 3

    async def test_comments_ordered_by_created_at_desc(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        for i in range(3):
            await client.post(
                f"/comments/?todo_id={todo_id}",
                json={"content": f"Comment {i}"}
            )
        
        response = await client.get(f"/comments/?todo_id={todo_id}")
        result = response.json()
        
        assert result["items"][0]["content"] == "Comment 2"
        assert result["items"][1]["content"] == "Comment 1"
        assert result["items"][2]["content"] == "Comment 0"

    async def test_update_comment(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        create_response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "Original content"}
        )
        comment = create_response.json()
        
        update_response = await client.put(
            f"/comments/{comment['id']}",
            json={"content": "Updated content"}
        )
        
        assert update_response.status_code == 200
        result = update_response.json()
        
        assert result["content"] == "Updated content"
        assert result["updated_at"] != comment["updated_at"]

    async def test_delete_comment(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        create_response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "To be deleted"}
        )
        comment = create_response.json()
        
        delete_response = await client.delete(f"/comments/{comment['id']}")
        
        assert delete_response.status_code == 200
        
        get_response = await client.get(f"/comments/{comment['id']}")
        assert get_response.status_code == 404

    async def test_create_comment_for_nonexistent_todo(self, client: AsyncClient):
        response = await client.post(
            "/comments/?todo_id=99999",
            json={"content": "Test"}
        )
        assert response.status_code == 404

    async def test_create_comment_empty_content(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": ""}
        )
        assert response.status_code == 422


@pytest.mark.asyncio
class TestActivities:
    async def create_todo(self, client: AsyncClient, title: str = "Test Todo") -> dict:
        response = await client.post("/todos/", json={"title": title, "description": "Test description"})
        assert response.status_code == 200
        return response.json()

    async def test_activity_created_on_todo_create(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        response = await client.get(f"/todos/{todo_id}/activities")
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["total"] == 1
        assert result["items"][0]["activity_type"] == "todo_created"
        assert result["items"][0]["details"]["title"] == "Test Todo"

    async def test_activity_created_on_todo_update_title(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.put(
            f"/todos/{todo_id}",
            json={"title": "Updated Title"}
        )
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        assert result["total"] == 2
        
        update_activity = result["items"][0]
        assert update_activity["activity_type"] == "todo_updated"
        assert update_activity["details"]["old_title"] == "Test Todo"
        assert update_activity["details"]["new_title"] == "Updated Title"

    async def test_activity_created_on_todo_complete(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.put(
            f"/todos/{todo_id}",
            json={"completed": True}
        )
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        assert result["total"] == 2
        assert result["items"][0]["activity_type"] == "todo_completed"

    async def test_activity_created_on_todo_reopen(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.put(f"/todos/{todo_id}", json={"completed": True})
        await client.put(f"/todos/{todo_id}", json={"completed": False})
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        assert result["total"] == 3
        assert result["items"][0]["activity_type"] == "todo_reopened"

    async def test_activity_created_on_comment_add(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "Test comment"}
        )
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        comment_add_activities = [a for a in result["items"] if a["activity_type"] == "comment_added"]
        assert len(comment_add_activities) == 1

    async def test_activity_created_on_comment_delete(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        comment_response = await client.post(
            f"/comments/?todo_id={todo_id}",
            json={"content": "Test comment"}
        )
        comment_id = comment_response.json()["id"]
        
        await client.delete(f"/comments/{comment_id}")
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        comment_delete_activities = [a for a in result["items"] if a["activity_type"] == "comment_deleted"]
        assert len(comment_delete_activities) == 1

    async def test_activities_ordered_by_created_at_desc(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.post(f"/comments/?todo_id={todo_id}", json={"content": "Comment 1"})
        await client.put(f"/todos/{todo_id}", json={"completed": True})
        await client.post(f"/comments/?todo_id={todo_id}", json={"content": "Comment 2"})
        
        response = await client.get(f"/todos/{todo_id}/activities")
        result = response.json()
        
        assert result["items"][0]["activity_type"] == "comment_added"
        assert result["items"][1]["activity_type"] == "todo_completed"
        assert result["items"][2]["activity_type"] == "comment_added"


@pytest.mark.asyncio
class TestTodoDetail:
    async def create_todo(self, client: AsyncClient, title: str = "Test Todo") -> dict:
        response = await client.post("/todos/", json={"title": title})
        assert response.status_code == 200
        return response.json()

    async def test_todo_detail_returns_todo_info(self, client: AsyncClient):
        todo = await self.create_todo(client, title="Detail Test Todo")
        todo_id = todo["id"]
        
        response = await client.get(f"/todos/{todo_id}/detail")
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["id"] == todo_id
        assert result["title"] == "Detail Test Todo"
        assert "created_at" in result
        assert "updated_at" in result

    async def test_todo_detail_returns_latest_comment(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.post(f"/comments/?todo_id={todo_id}", json={"content": "First comment"})
        await client.post(f"/comments/?todo_id={todo_id}", json={"content": "Latest comment"})
        
        response = await client.get(f"/todos/{todo_id}/detail")
        result = response.json()
        
        assert result["latest_comment"] is not None
        assert result["latest_comment"]["content"] == "Latest comment"

    async def test_todo_detail_returns_recent_activities(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        await client.put(f"/todos/{todo_id}", json={"title": "Updated 1"})
        await client.put(f"/todos/{todo_id}", json={"title": "Updated 2"})
        await client.put(f"/todos/{todo_id}", json={"title": "Updated 3"})
        
        response = await client.get(f"/todos/{todo_id}/detail")
        result = response.json()
        
        assert len(result["recent_activities"]) > 0
        assert result["recent_activities"][0]["activity_type"] == "todo_updated"

    async def test_todo_detail_no_comments(self, client: AsyncClient):
        todo = await self.create_todo(client)
        todo_id = todo["id"]
        
        response = await client.get(f"/todos/{todo_id}/detail")
        result = response.json()
        
        assert result["latest_comment"] is None
        assert len(result["recent_activities"]) == 1

    async def test_todo_detail_not_found(self, client: AsyncClient):
        response = await client.get("/todos/99999/detail")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestActivitiesPagination:
    async def create_todo_with_activities(self, client: AsyncClient, count: int = 15) -> int:
        response = await client.post("/todos/", json={"title": "Test Todo"})
        todo_id = response.json()["id"]
        
        for i in range(count):
            await client.put(f"/todos/{todo_id}", json={"title": f"Title {i}"})
        
        return todo_id

    async def test_activities_pagination_first_page(self, client: AsyncClient):
        todo_id = await self.create_todo_with_activities(client, 15)
        
        response = await client.get(f"/todos/{todo_id}/activities?page=1&size=5")
        result = response.json()
        
        assert result["total"] == 16
        assert result["page"] == 1
        assert result["size"] == 5
        assert result["pages"] == 4
        assert len(result["items"]) == 5

    async def test_activities_pagination_second_page(self, client: AsyncClient):
        todo_id = await self.create_todo_with_activities(client, 15)
        
        response = await client.get(f"/todos/{todo_id}/activities?page=2&size=5")
        result = response.json()
        
        assert len(result["items"]) == 5

    async def test_activities_pagination_last_page(self, client: AsyncClient):
        todo_id = await self.create_todo_with_activities(client, 15)
        
        response = await client.get(f"/todos/{todo_id}/activities?page=4&size=5")
        result = response.json()
        
        assert len(result["items"]) == 1

    async def test_activities_pagination_page_out_of_range(self, client: AsyncClient):
        todo_id = await self.create_todo_with_activities(client, 15)
        
        response = await client.get(f"/todos/{todo_id}/activities?page=10&size=5")
        result = response.json()
        
        assert result["total"] == 16
        assert len(result["items"]) == 0

    async def test_activities_for_nonexistent_todo(self, client: AsyncClient):
        response = await client.get("/todos/99999/activities")
        assert response.status_code == 404
