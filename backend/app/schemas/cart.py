from pydantic import BaseModel, ConfigDict, Field


class CartItemCreate(BaseModel):
    dish_id: str = Field(min_length=1, max_length=20)
    quantity: int = Field(default=1, ge=1, le=20)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=20)


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    subtotal: int


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    item_count: int
    total_amount: int
    budget: int | None
    within_budget: bool
