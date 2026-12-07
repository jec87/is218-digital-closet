import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "testing-secret",
        "DATABASE": str(tmp_path / "test.sqlite")
    })
    return app.test_client()


def submit(client, path, data):
    client.get(path)
    with client.session_transaction() as session:
        data["csrf_token"] = session["csrf_token"]
    return client.post(path, data=data, follow_redirects=True)


def register(client, username="student"):
    return submit(client, "/register", {
        "username": username,
        "password": "password123"
    })


def login(client, username="student"):
    return submit(client, "/login", {
        "username": username,
        "password": "password123"
    })


def logout(client):
    with client.session_transaction() as session:
        token = session["csrf_token"]
    return client.post(
        "/logout",
        data={"csrf_token": token},
        follow_redirects=True
    )


def save_outfit(client):
    return submit(client, "/closet", {
        "name": "Everyday Outfit",
        "items": ["White T-Shirt", "Blue Jeans"]
    })


def test_registration(client):
    response = register(client)
    assert b"Account created" in response.data


def test_login(client):
    register(client)
    response = login(client)
    assert b"My Closet" in response.data


def test_wrong_password(client):
    register(client)
    response = submit(client, "/login", {
        "username": "student",
        "password": "wrongpassword"
    })
    assert b"Incorrect username or password" in response.data


def test_save_outfit(client):
    register(client)
    login(client)
    response = save_outfit(client)
    assert b"Everyday Outfit" in response.data
    assert b"Blue Jeans" in response.data


def test_saved_outfit_persistence(client):
    register(client)
    login(client)
    save_outfit(client)
    logout(client)
    login(client)
    response = client.get("/history")
    assert b"Everyday Outfit" in response.data


def test_private_history(client):
    register(client)
    login(client)
    save_outfit(client)
    logout(client)
    register(client, "seconduser")
    login(client, "seconduser")
    response = client.get("/history")
    assert b"Everyday Outfit" not in response.data
    assert b"Your collection is empty" in response.data


def test_account_update(client):
    register(client)
    login(client)
    response = submit(client, "/account", {
        "username": "updatedstudent"
    })
    assert b"Account updated successfully" in response.data
    logout(client)
    response = login(client, "updatedstudent")
    assert b"My Closet" in response.data


def test_protected_history(client):
    response = client.get("/history")
    assert response.status_code == 302
    assert "/login" in response.location


def test_delete_outfit(client):
    register(client)
    login(client)
    save_outfit(client)
    response = submit(client, "/delete/1", {})
    assert b"Outfit deleted" in response.data
    assert b"Everyday Outfit" not in response.data


def test_cannot_delete_another_users_outfit(client):
    register(client)
    login(client)
    save_outfit(client)
    logout(client)
    register(client, "seconduser")
    login(client, "seconduser")
    response = submit(client, "/delete/1", {})
    assert response.status_code == 404


def test_csrf_protection(client):
    response = client.post("/register", data={
        "username": "student",
        "password": "password123"
    })
    assert response.status_code == 400
