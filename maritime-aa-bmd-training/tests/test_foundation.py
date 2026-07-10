import pytest
from fastapi.testclient import TestClient

from app.db.database import init_db, get_conn, row_to_dict
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    init_db(reset=True)


@pytest.fixture
def client():
    return TestClient(app)


def login(client, username="student", password="student123"):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    return body["data"]["token"], body["data"]["user"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_database_seed_is_repeatable_and_creates_default_accounts():
    init_db(reset=True)
    init_db(reset=False)

    with get_conn() as conn:
        admin = row_to_dict(conn.execute("SELECT username, role_code, status FROM users WHERE username = ?", ("admin",)).fetchone())
        teacher = row_to_dict(conn.execute("SELECT username, role_code, status FROM users WHERE username = ?", ("teacher",)).fetchone())
        student = row_to_dict(conn.execute("SELECT username, role_code, status FROM users WHERE username = ?", ("student",)).fetchone())
        user_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    assert admin == {"username": "admin", "role_code": "admin", "status": "active"}
    assert teacher == {"username": "teacher", "role_code": "teacher", "status": "active"}
    assert student == {"username": "student", "role_code": "student", "status": "active"}
    assert user_count == 3


def test_login_returns_unified_response_with_role_menus(client):
    token, user = login(client, "student", "student123")

    assert token
    assert user["username"] == "student"
    assert user["role_code"] == "student"
    assert "后台管理" not in [item["title"] for item in user["menus"]]
    assert "首页驾驶舱" in [item["title"] for item in user["menus"]]


def test_me_uses_unified_response_and_returns_current_user(client):
    token, _ = login(client, "teacher", "teacher123")

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["username"] == "teacher"
    assert body["data"]["role_code"] == "teacher"
    assert "想定中心" in [item["title"] for item in body["data"]["menus"]]


def test_admin_endpoint_rejects_student_with_unified_error(client):
    token, _ = login(client, "student", "student123")

    response = client.get("/api/admin/users", headers=auth_header(token))

    assert response.status_code == 403
    body = response.json()
    assert body == {
        "success": False,
        "error": {
            "code": "PERMISSION_DENIED",
            "message": "权限不足",
        },
    }


def test_admin_endpoint_allows_admin_with_unified_items(client):
    token, _ = login(client, "admin", "admin123")

    response = client.get("/api/admin/users", headers=auth_header(token))

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert {item["username"] for item in body["data"]["items"]} == {"admin", "teacher", "student"}


def test_invalid_login_uses_unified_error(client):
    response = client.post("/api/auth/login", json={"username": "student", "password": "wrong"})

    assert response.status_code == 401
    assert response.json() == {
        "success": False,
        "error": {
            "code": "UNAUTHORIZED",
            "message": "账号或密码错误",
        },
    }
