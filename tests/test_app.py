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
    return submit(client, "/register", {"email": str(username) + "@example.com", 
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
    assert b"My wardrobe" in response.data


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
    assert b"My wardrobe" in response.data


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
    response = client.post("/register", data={"email": str('student') + "@example.com", 
        "username": "student",
        "password": "password123"
    })
    assert response.status_code == 400


def upload_photo(client, name="My Sweater"):
    import io
    from PIL import Image

    photo = io.BytesIO()
    Image.new("RGB", (100, 100), "blue").save(photo, format="PNG")
    photo.seek(0)

    return submit(client, "/upload", {
        "name": name,
        "photo": (photo, "sweater.png")
    })


def test_upload_clothing(client):
    register(client)
    login(client)
    response = upload_photo(client)
    assert b"Your clothing photo has been added" in response.data
    assert b"My Sweater" in response.data


def test_uploaded_photo_access(client):
    register(client)
    login(client)
    upload_photo(client)
    response = client.get("/photo/1")
    assert response.status_code == 200
    assert response.mimetype == "image/jpeg"


def test_uploaded_photo_privacy(client):
    register(client)
    login(client)
    upload_photo(client)
    logout(client)

    register(client, "seconduser")
    login(client, "seconduser")

    assert b"My Sweater" not in client.get("/closet").data
    assert client.get("/photo/1").status_code == 404


def test_save_uploaded_clothing(client):
    register(client)
    login(client)
    upload_photo(client)

    response = submit(client, "/closet", {
        "name": "Personal Outfit",
        "items": ["photo:1", "Blue Jeans"]
    })

    assert b"Personal Outfit" in response.data
    assert b"My Sweater" in response.data


def test_uploaded_outfit_persistence(client):
    register(client)
    login(client)
    upload_photo(client)

    submit(client, "/closet", {
        "name": "Personal Outfit",
        "items": ["photo:1"]
    })

    logout(client)
    login(client)

    response = client.get("/history")
    assert b"Personal Outfit" in response.data
    assert b"My Sweater" in response.data


def test_invalid_photo(client):
    import io

    register(client)
    login(client)

    response = submit(client, "/upload", {
        "name": "Invalid Photo",
        "photo": (io.BytesIO(b"not an image"), "fake.png")
    })

    assert b"Please upload a valid" in response.data


def test_cannot_save_another_users_photo(client):
    register(client)
    login(client)
    upload_photo(client)
    logout(client)

    register(client, "seconduser")
    login(client, "seconduser")

    response = submit(client, "/closet", {
        "name": "Unauthorized Outfit",
        "items": ["photo:1"]
    })

    assert b"select valid clothing items" in response.data
    assert b"Unauthorized Outfit" not in client.get("/history").data


def test_missing_photo(client):
    register(client)
    login(client)

    response = submit(client, "/upload", {
        "name": "Missing Photo"
    })

    assert b"choose a photo" in response.data


def test_clothing_categories(client):
    import io
    from PIL import Image

    register(client)
    login(client)

    photo = io.BytesIO()
    Image.new("RGB", (100, 100), "white").save(photo, format="PNG")
    photo.seek(0)

    response = submit(client, "/upload", {
        "name": "Personal Shirt",
        "category": "Shirts",
        "photo": (photo, "shirt.png")
    })

    assert b"Personal Shirt" in response.data
    assert b"Shirts" in response.data
    assert b"1 pieces in your collection" in response.data


def test_invalid_category(client):
    register(client)
    login(client)

    response = submit(client, "/upload", {
        "name": "Test Clothing",
        "category": "Invalid"
    })

    assert b"Please select a valid category" in response.data


def test_delete_clothing(client):
    register(client)
    login(client)
    upload_photo(client)

    response = submit(client, "/clothing/delete/1", {})

    assert b"Clothing removed" in response.data
    assert b"My Sweater" not in response.data
    assert client.get("/photo/1").status_code == 404


def test_clothing_deletion_privacy(client):
    register(client)
    login(client)
    upload_photo(client)
    logout(client)

    register(client, "seconduser")
    login(client, "seconduser")

    response = submit(client, "/clothing/delete/1", {})
    assert response.status_code == 404

    logout(client)
    login(client)
    assert client.get("/photo/1").status_code == 200


def test_deleted_clothing_preserves_outfit(client):
    register(client)
    login(client)
    upload_photo(client)

    submit(client, "/closet", {
        "name": "My Personal Outfit",
        "items": ["photo:1"]
    })

    submit(client, "/clothing/delete/1", {})

    response = client.get("/history")
    assert b"My Personal Outfit" in response.data
    assert b"Removed clothing: My Sweater" in response.data


def test_discover_page(client):
    register(client)
    login(client)

    response = client.get("/discover")

    assert response.status_code == 200
    assert b"discover.js" in response.data
    assert b'data-fashion="casual"' in response.data
    assert b"sentinel" in response.data
    assert b"Streetwear" in response.data


def test_save_inspiration(client):
    register(client)
    login(client)

    response = submit(client, "/discover/save/everyday", {})

    assert b"Inspiration saved" in response.data
    assert b"Everyday Casual" in response.data

    logout(client)
    login(client)

    assert b"Everyday Casual" in client.get("/history").data


def test_invalid_inspiration(client):
    register(client)
    login(client)

    response = submit(client, "/discover/save/invalid", {})
    assert response.status_code == 404


def test_discover_requires_login(client):
    response = client.get("/discover")
    assert response.status_code == 302
    assert "/login" in response.location


def test_expired_session(client):
    register(client)
    login(client)
    save_outfit(client)

    with client.session_transaction() as session:
        session.clear()

    response = client.get("/history")
    assert response.status_code == 302
    assert "/login" in response.location

    login(client)
    response = client.get("/history")
    assert b"Everyday Outfit" in response.data


def test_repeated_save_request(client):
    register(client)
    login(client)

    save_outfit(client)
    response = save_outfit(client)

    assert response.status_code == 200
    assert b"Everyday Outfit" in response.data

    response = client.get("/history")
    assert response.data.count(b"Everyday Outfit") == 2



def test_password_update(client):
    register(client)
    login(client)

    response = submit(client, "/account", {
        "username": "student",
        "current_password": "password123",
        "new_password": "newpassword456"
    })

    assert b"Account updated successfully" in response.data

    logout(client)

    response = login(client)
    assert b"Incorrect username or password" in response.data

    response = submit(client, "/login", {
        "username": "student",
        "password": "newpassword456"
    })

    assert b"My wardrobe" in response.data


def test_password_update_wrong_current_password(client):
    register(client)
    login(client)

    response = submit(client, "/account", {
        "username": "student",
        "current_password": "incorrect",
        "new_password": "newpassword456"
    })

    assert b"Current password is incorrect" in response.data

    logout(client)
    response = login(client)
    assert b"My wardrobe" in response.data


def test_password_update_too_short(client):
    register(client)
    login(client)

    response = submit(client, "/account", {
        "username": "student",
        "current_password": "password123",
        "new_password": "short"
    })

    assert b"New password must be at least 8 characters" in response.data

