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


def test_chat_history_survives_navigation_and_is_private(client, monkeypatch):
    sign_in(client, "first-chat-user")
    monkeypatch.setattr(
        stylist,
        "suggest",
        lambda *args: {"reply": "Try your white tee.", "outfits": []},
    )
    assert chat(client, "A campus outfit please").status_code == 200
    client.get("/discover")
    thread = client.get("/stylist/thread").json
    assert [message["role"] for message in thread["messages"]] == ["user", "assistant"]
    assert thread["messages"][0]["content"] == "A campus outfit please"
    assert thread["pending"] is False
    with client.session_transaction() as session:
        token = session["csrf_token"]
    client.post("/logout", data={"csrf_token": token})
    sign_in(client, "second-chat-user")
    assert client.get("/stylist/thread").json["messages"] == []


def test_chat_inflight_request_is_not_duplicated(client, monkeypatch):
    sign_in(client)
    other = client.application.test_client()
    other.set_cookie("session", client.get_cookie("session").value)

    def fake(*args):
        thread = other.get("/stylist/thread").json
        assert thread["pending"] is True
        assert thread["messages"][-1]["role"] == "user"
        assert chat(other, "Second overlapping request").status_code == 409
        return {"reply": "Here is an idea.", "outfits": []}

    monkeypatch.setattr(stylist, "suggest", fake)
    assert chat(client).status_code == 200
    assert len(client.get("/stylist/thread").json["messages"]) == 2


def test_shop_links_are_available_for_each_look(client):
    assert client.get("/discover/everyday").status_code == 302
    sign_in(client)
    from shopping import LOOK_PRODUCTS, PRODUCTS

    for look_id, keys in LOOK_PRODUCTS.items():
        response = client.get("/discover/" + look_id)
        assert response.status_code == 200
        assert b"SHOP SIMILAR" in response.data
        for key in keys:
            from html import unescape

            assert PRODUCTS[key]["retailer"].split(" · ")[0] in unescape(
                response.get_data(as_text=True)
            )
            assert PRODUCTS[key]["url"].startswith("https://")
    assert client.get("/discover/unknown-look").status_code == 404


def test_failed_reply_is_saved_and_releases_request(client, monkeypatch):
    sign_in(client)

    def fail(*args):
        raise stylist.StylistUnavailable("OpenAI is rate limiting requests.")

    monkeypatch.setattr(stylist, "suggest", fail)
    assert chat(client, "First question").status_code == 503
    thread = client.get("/stylist/thread").json
    assert thread["pending"] is False
    assert [message["error"] for message in thread["messages"]] == [1, 1]

    def recover(prompt, wardrobe, conversation):
        assert conversation == []
        return {"reply": "Ready again.", "outfits": []}

    monkeypatch.setattr(stylist, "suggest", recover)
    assert chat(client, "Try another look").status_code == 200
