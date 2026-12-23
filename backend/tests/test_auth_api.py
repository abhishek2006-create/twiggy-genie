import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth.security import JWT_ALGORITHM, JWT_SECRET
from app.database.session import SessionLocal
from app.main import app
from app.models import User


client = TestClient(app)


def test_evaluation_token_creates_user_and_returns_valid_jwt():
    profile = {
        "diet": "veg",
        "allergens": ["peanuts", "dairy"],
        "city": "Jaipur",
        "budget": 500,
    }

    response = client.post("/api/eval/token", json=profile)

    assert response.status_code == 201

    result = response.json()
    assert result["token_type"] == "bearer"
    assert result["expires_in"] == 7200
    assert result["user"]["diet"] == "veg"
    assert result["user"]["allergens"] == ["peanuts", "dairy"]
    assert result["user"]["city"] == "Jaipur"
    assert result["user"]["budget"] == 500

    decoded = jwt.decode(
        result["access_token"],
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
    )

    assert decoded["sub"] == str(result["user"]["id"])
    assert decoded["token_type"] == "evaluation"
    assert decoded["exp"] > decoded["iat"]

    with SessionLocal() as db:
        user = db.get(User, result["user"]["id"])

        assert user is not None
        assert user.diet == "veg"
        assert user.allergens == ["peanuts", "dairy"]
        assert user.city == "Jaipur"
        assert user.budget == 500
        assert user.password_hash != ""


def test_each_evaluation_token_request_creates_a_fresh_user():
    profile = {
        "diet": "jain",
        "allergens": [],
        "city": "Pune",
        "budget": 800,
    }

    first = client.post("/api/eval/token", json=profile)
    second = client.post("/api/eval/token", json=profile)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["user"]["id"] != second.json()["user"]["id"]
    assert first.json()["access_token"] != second.json()["access_token"]


def test_invalid_evaluation_profiles_are_rejected():
    invalid_profiles = [
        {"diet": "invalid", "city": "Jaipur"},
        {"diet": "veg", "city": "", "budget": 500},
        {"diet": "veg", "city": "Jaipur", "budget": 0},
        {"diet": "veg", "city": "Jaipur", "allergens": ["peanut", "peanut"]},
    ]

    for profile in invalid_profiles:
        response = client.post("/api/eval/token", json=profile)
        assert response.status_code == 422
