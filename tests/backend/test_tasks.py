"""
Tests for task API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_tasks():
    """Clear the in-memory tasks so each test starts empty."""
    main.tasks.clear()
    yield
    main.tasks.clear()


@pytest.fixture
def task_payload():
    """Task request body as sent by TasksModal."""
    return {"title": "Check Tokyo stock", "priority": "high", "dueDate": "2025-10-08"}


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_empty(self, client):
        """Test listing tasks when none were created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client, task_payload):
        """Test creating a task returns it as pending with an id."""
        response = client.post("/api/tasks", json=task_payload)
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], str) and task["id"]
        assert task["title"] == "Check Tokyo stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"

    def test_get_tasks_most_recent_first(self, client, task_payload):
        """Test that listed tasks are the created ones, newest first."""
        first = client.post("/api/tasks", json=task_payload).json()
        second = client.post("/api/tasks", json={**task_payload, "title": "Second"}).json()

        data = client.get("/api/tasks").json()
        assert [t["id"] for t in data] == [second["id"], first["id"]]

    @pytest.mark.parametrize("override", [
        {"title": ""},
        {"priority": "urgent"},
        {"dueDate": "not-a-date"},
    ])
    def test_create_task_invalid_payload(self, client, task_payload, override):
        """Test that an invalid task body is rejected."""
        response = client.post("/api/tasks", json={**task_payload, **override})
        assert response.status_code == 422

    def test_toggle_task(self, client, task_payload):
        """Test that PATCH toggles the status back and forth."""
        task_id = client.post("/api/tasks", json=task_payload).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client, task_payload):
        """Test deleting a task removes it from the list."""
        task_id = client.post("/api/tasks", json=task_payload).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 204
        assert client.get("/api/tasks").json() == []

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_nonexistent_task(self, client, method):
        """Test toggling or deleting a task that doesn't exist."""
        response = getattr(client, method)("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
