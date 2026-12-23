from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_user
from app.auth.security import JWT_ALGORITHM, JWT_SECRET
from app.models import User


auth_test_app = FastAPI()


@auth_test_app.get("/protected")
def protected_route(user: User = Depends(get_current_user)):
    return {"user_id": user.id, "email": user.email}


client = TestClient(auth_test_app)


def make_token(user_id: int, token_type: str = "evaluation", expired=False):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now - timedelta(hours=3) if expired else now,
        "exp": now - timedelta(hours=2) if expired else now + timedelta(hours=2),
        "token_type": token_type,
    }

    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def test_protected_route_accepts_valid_evaluation_token():
    from app.database.session import SessionLocal

    with SessionLocal() as db:
        user = db.query(User).first()
        assert user is not None
        token = make_token(user.id)

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == user.id


def test_protected_route_rejects_missing_token():
    response = client.get("/protected")

    assert response.status_code == 401


def test_protected_route_rejects_invalid_token():
    response = client.get(
        "/protected",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_protected_route_rejects_expired_token():
    token = make_token(1, expired=True)

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_protected_route_rejects_wrong_token_type():
    token = make_token(1, token_type="access")

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_protected_route_rejects_nonexistent_user():
    token = make_token(999999999)

    response = client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
