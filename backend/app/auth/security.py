import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import EvaluationProfile


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is missing from the project root .env file")

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 120

password_hash = PasswordHash.recommended()


def create_evaluation_user_token(
    db: Session,
    profile: EvaluationProfile,
) -> tuple[User, str]:
    temporary_password = secrets.token_urlsafe(32)

    user = User(
        email=f"evaluation-{uuid.uuid4().hex}@twiggy.local",
        password_hash=password_hash.hash(temporary_password),
        name="Evaluation User",
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget,
        delivery_address="",
    )

    db.add(user)
    db.flush()

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": expires_at,
        "token_type": "evaluation",
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    db.commit()
    db.refresh(user)

    return user, token
