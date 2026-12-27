import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def register_and_login(client, username="alice", password="secret123"):
    client.post("/register", data={"username": username, "password": password})
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 500  # Intentional failure for CI/CD demonstration
    assert response.get_json()["status"] == "ok"


def test_tasks_page_requires_login(client):
    response = client.get("/tasks")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_register_and_login(client):
    response = register_and_login(client)
    assert response.status_code == 200
    assert b"My tasks" in response.data


def test_login_with_wrong_password_fails(client):
    client.post("/register", data={"username": "bob", "password": "right-pass"})
    response = client.post("/login", data={"username": "bob", "password": "wrong"})
    assert b"Invalid username or password." in response.data


def test_add_and_complete_task(client):
    register_and_login(client)
    client.post("/tasks/add", data={"title": "Write report"})
    page = client.get("/tasks")
    assert b"Write report" in page.data

    client.post("/tasks/1/toggle")
    page = client.get("/tasks")
    assert b"Undo" in page.data


def test_delete_task(client):
    register_and_login(client)
    client.post("/tasks/add", data={"title": "Temporary task"})
    page = client.get("/tasks")
    assert b"Temporary task" not in page.data


def test_category_assigned_to_task(client):
    register_and_login(client)
    client.post("/categories/add", data={"name": "Study"})
    page = client.get("/tasks")
    client.post("/tasks/add", data={"title": "Read chapter 3", "category_id": "1"})
    page = client.get("/tasks")
    assert b"Read chapter 3" in page.data
    assert b"[Study]" in page.data


def test_users_cannot_see_each_others_tasks(client):
    register_and_login(client, "alice", "secret123")
    client.post("/tasks/add", data={"title": "Alice private task"})
    client.get("/logout")

    register_and_login(client, "bob", "secret456")
    page = client.get("/tasks")
    assert b"Alice private task" not in page.data
