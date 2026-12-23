from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.security import (
    TOKEN_EXPIRE_MINUTES,
    create_evaluation_user_token,
)
from app.database.session import get_db
from app.schemas.auth import (
    EvaluationProfile,
    EvaluationTokenResponse,
    EvaluationUserResponse,
)


router = APIRouter(prefix="/api/eval", tags=["Evaluation"])


@router.post(
    "/token",
    response_model=EvaluationTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_evaluation_token(
    profile: EvaluationProfile,
    db: Session = Depends(get_db),
):
    user, token = create_evaluation_user_token(db, profile)

    return EvaluationTokenResponse(
        access_token=token,
        expires_in=TOKEN_EXPIRE_MINUTES * 60,
        user=EvaluationUserResponse(
            id=user.id,
            diet=user.diet,
            allergens=user.allergens,
            city=user.city,
            budget=user.budget,
        ),
    )
