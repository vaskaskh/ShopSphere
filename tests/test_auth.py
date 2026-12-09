import pytest

from database.db import db
from models import User
from services import auth_service
from tests.conftest import login
from utils.exceptions import AuthenticationError, ValidationError


def test_register_creates_user_with_hashed_password(client, sample_data):
    response = client.post("/register", data={
        "full_name": "გიორგი მაისურაძე", "email": "Giorgi@Example.com",
        "password": "Secret123", "confirm": "Secret123",
    })
    assert response.status_code == 302
    user = db.session.scalar(db.select(User).where(User.email == "giorgi@example.com"))
    assert user is not None
    assert user._password_hash != "Secret123"
    assert user._password_hash.startswith(("scrypt:", "pbkdf2:"))
    assert user.check_password("Secret123")
    with client.session_transaction() as sess:
        assert sess["user_id"] == user.id


def test_register_rejects_duplicate_email(client, sample_data):
    response = client.post("/register", data={
        "full_name": "სხვა", "email": "USER@test.ge", "password": "Secret123", "confirm": "Secret123",
    })
    assert response.status_code == 400
    assert "უკვე რეგისტრირებულია" in response.get_data(as_text=True)


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "@test.ge", "user@@test.ge", ""])
def test_register_rejects_invalid_email(client, sample_data, email):
    response = client.post("/register", data={
        "full_name": "ტესტი", "email": email, "password": "Secret123", "confirm": "Secret123",
    })
    assert response.status_code == 400


def test_register_rejects_weak_or_mismatched_password(app, sample_data):
    with pytest.raises(ValidationError):
        auth_service.register_user("ტესტი", "new@test.ge", "short1", "short1")
    with pytest.raises(ValidationError):
        auth_service.register_user("ტესტი", "new@test.ge", "onlyletters", "onlyletters")
    with pytest.raises(ValidationError):
        auth_service.register_user("ტესტი", "new@test.ge", "Secret123", "Secret124")


def test_password_is_write_only(app, sample_data):
    with pytest.raises(AttributeError):
        _ = sample_data["customer"].password


def test_login_success_and_logout(client, sample_data):
    response = login(client)
    assert response.status_code == 302
    assert client.get("/profile").status_code == 200
    client.post("/logout")
    with client.session_transaction() as sess:
        assert "user_id" not in sess
    assert client.get("/profile").status_code == 302


def test_login_wrong_password(client, sample_data):
    response = login(client, password="Wrong12345")
    assert response.status_code == 401
    assert "არასწორია" in response.get_data(as_text=True)


def test_authenticate_raises_for_unknown_and_blocked(app, sample_data):
    with pytest.raises(AuthenticationError):
        auth_service.authenticate("nobody@test.ge", "User12345")
    sample_data["customer"].is_active = False
    db.session.commit()
    with pytest.raises(AuthenticationError):
        auth_service.authenticate("user@test.ge", "User12345")


def test_profile_requires_login(client, sample_data):
    response = client.get("/profile")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_profile_update_and_password_change(logged_in, sample_data):
    response = logged_in.post("/profile", data={
        "action": "profile", "full_name": "ნინო ახალი", "phone": "599123456", "city": "ბათუმი", "address": "ზღვის ქ. 1",
    })
    assert response.status_code == 302
    user = sample_data["customer"]
    db.session.refresh(user)
    assert user.full_name == "ნინო ახალი"
    assert user.phone == "+995 599 12 34 56"

    logged_in.post("/profile", data={"action": "password", "current": "User12345", "new": "NewPass123", "confirm": "NewPass123"})
    db.session.refresh(user)
    assert user.check_password("NewPass123")


def test_open_redirect_is_blocked(client, sample_data):
    response = client.post("/login", data={"email": "user@test.ge", "password": "User12345", "next": "https://evil.example"})
    assert response.headers["Location"] in ("/", "http://localhost/")
