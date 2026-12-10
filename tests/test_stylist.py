import io
import json
from unittest.mock import patch

import pytest
from PIL import Image

import stylist
from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "DATABASE": str(tmp_path / "test.sqlite"),
        }
    )
    return app.test_client()


def post(client, path, data):
    client.get(path)
    with client.session_transaction() as session:
        data["csrf_token"] = session["csrf_token"]
    return client.post(path, data=data, follow_redirects=True)


def sign_in(client, username="styling-user"):
    post(client, "/register", {"username": username, "password": "test-password"})
    post(client, "/login", {"username": username, "password": "test-password"})


def chat(client, message="What should I wear?", **extra):
    with client.session_transaction() as session:
        token = session.get("csrf_token", "")
    return client.post(
        "/stylist/chat",
        json={"message": message, **extra},
        headers={"X-CSRF-Token": token},
    )


def test_assistant_requires_login_and_csrf(client):
    assert client.get("/stylist").status_code == 302
    sign_in(client)
    assert client.post("/stylist/chat", json={"message": "hi"}).status_code == 400
    assert chat(client, " ").status_code == 400
    assert (
        chat(client, conversation=[{"role": "system", "content": "bad"}]).status_code
        == 400
    )


def test_missing_key(client, monkeypatch):
    sign_in(client)
    monkeypatch.delenv("OPENAI_API_KEY")
    assert chat(client).status_code == 503
    assert b"waiting for its OpenAI" in client.get("/stylist").data


def test_private_wardrobe_and_save(client, monkeypatch):
    sign_in(client, "first-user")
    image = io.BytesIO()
    Image.new("RGB", (10, 10)).save(image, format="PNG")
    image.seek(0)
    post(
        client,
        "/upload",
        {
            "name": "Private blue shirt",
            "category": "Shirts",
            "photo": (image, "shirt.png"),
        },
    )
    with client.session_transaction() as session:
        token = session["csrf_token"]
    client.post("/logout", data={"csrf_token": token})
    sign_in(client, "second-user")

    def fake(prompt, wardrobe, conversation):
        assert all(item["name"] != "Private blue shirt" for item in wardrobe)
        return {
            "reply": "Try these sample pieces.",
            "outfits": [
                {
                    "name": "Campus",
                    "reason": "Comfortable layers.",
                    "items": wardrobe[:2],
                }
            ],
        }

    monkeypatch.setattr(stylist, "suggest", fake)
    response = chat(client)
    assert response.status_code == 200
    outfit = response.json["outfits"][0]
    response = post(
        client,
        "/closet",
        {"name": outfit["name"], "items": [item["id"] for item in outfit["items"]]},
    )
    assert b"Campus" in response.data


def test_rate_limit_and_failure(client, monkeypatch):
    sign_in(client)
    monkeypatch.setattr(
        stylist, "suggest", lambda *args: {"reply": "Hello", "outfits": []}
    )
    for _ in range(5):
        assert chat(client).status_code == 200
    assert chat(client).status_code == 429


def test_provider_failure_and_unknown_items(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, limit):
            return json.dumps(
                {
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": json.dumps(
                                        {
                                            "reply": "Look",
                                            "outfits": [
                                                {
                                                    "name": "Bad",
                                                    "reason": "Unknown",
                                                    "items": ["photo:999"],
                                                }
                                            ],
                                        }
                                    ),
                                }
                            ],
                        }
                    ],
                }
            ).encode()

    with patch("urllib.request.urlopen", return_value=Response()):
        with pytest.raises(stylist.StylistUnavailable):
            stylist.suggest("hi", [{"id": "a", "name": "Shirt"}], [])
    with patch("urllib.request.urlopen", side_effect=TimeoutError):
        with pytest.raises(stylist.StylistUnavailable):
            stylist.suggest("hi", [], [])


def test_saved_inspiration_keeps_photo(client):
    sign_in(client)
    response = post(client, "/discover/save/everyday", {})
    assert b"inspiration/casual.jpg" in response.data
    assert b"Everyday Casual" in response.data


def test_openai_payload_and_valid_result(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    wardrobe = [
        {
            "id": "photo:7",
            "name": "Blue shirt",
            "category": "Shirts",
            "source": "your closet",
        }
    ]

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, limit):
            return json.dumps(
                {
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": json.dumps(
                                        {
                                            "reply": "Try your blue shirt.",
                                            "outfits": [
                                                {
                                                    "name": "Blue day",
                                                    "reason": "An easy base.",
                                                    "items": ["photo:7"],
                                                }
                                            ],
                                        }
                                    ),
                                }
                            ],
                        }
                    ],
                }
            ).encode()

    def fake_request(request, timeout):
        payload = json.loads(request.data)
        assert request.full_url == "https://api.openai.com/v1/responses"
        assert payload["store"] is False
        assert payload["text"]["format"]["strict"] is True
        assert "Blue shirt" in payload["instructions"]
        return Response()

    with patch("urllib.request.urlopen", side_effect=fake_request):
        result = stylist.suggest("Class outfit?", wardrobe, [])
    assert result["outfits"][0]["items"] == wardrobe


def test_existing_database_migrates_without_losing_outfits(tmp_path):
    import sqlite3

    path = str(tmp_path / "old.sqlite")
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE outfits (id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, items TEXT, created_at TIMESTAMP)"
    )
    connection.execute(
        "INSERT INTO outfits VALUES (1, 1, 'Old outfit', 'White T-Shirt', CURRENT_TIMESTAMP)"
    )
    connection.commit()
    connection.close()
    create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": path})
    connection = sqlite3.connect(path)
    assert connection.execute(
        "SELECT name, inspiration_id FROM outfits"
    ).fetchone() == ("Old outfit", None)
    connection.close()


@pytest.mark.parametrize(
    "status,code,expected",
    [
        (429, "insufficient_quota", "API credits"),
        (401, "invalid_api_key", "API key"),
        (404, "model_not_found", "configured model"),
    ],
)
def test_provider_errors_are_actionable(monkeypatch, status, code, expected):
    from urllib.error import HTTPError

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    error = HTTPError(
        "https://api.openai.com/v1/responses",
        status,
        "test",
        {},
        io.BytesIO(json.dumps({"error": {"code": code}}).encode()),
    )
    with patch("urllib.request.urlopen", side_effect=error):
        with pytest.raises(stylist.StylistUnavailable, match=expected):
            stylist.suggest("Help style my outfit", [], [])
