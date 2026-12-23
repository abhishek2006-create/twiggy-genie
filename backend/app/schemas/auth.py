from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class EvaluationProfile(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list, max_length=20)
    city: str = Field(default="Bengaluru", min_length=1, max_length=80)
    budget: int | None = Field(default=None, gt=0, le=100000)

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip().lower() for value in values]

        if any(not value or len(value) > 40 for value in cleaned):
            raise ValueError("Each allergen must contain 1–40 characters")

        if len(cleaned) != len(set(cleaned)):
            raise ValueError("Duplicate allergens are not allowed")

        return cleaned


class EvaluationUserResponse(BaseModel):
    id: int
    diet: str
    allergens: list[str]
    city: str
    budget: int | None


class EvaluationTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: EvaluationUserResponse
