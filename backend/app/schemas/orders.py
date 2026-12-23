from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OrderPreviewRequest(BaseModel):
    delivery_address: str = Field(
        min_length=10,
        max_length=500,
    )


class OrderItemPreview(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    subtotal: int


class OrderPreviewResponse(BaseModel):
    items: list[OrderItemPreview]
    item_count: int
    total_amount: int
    budget: int | None
    within_budget: bool
    requires_budget_confirmation: bool
    delivery_address: str
    confirmation_token: str
    confirmation_expires_at: datetime


class PlaceOrderRequest(BaseModel):
    confirmation_token: str = Field(
        min_length=32,
        max_length=200,
    )


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    dish_name: str
    unit_price: int
    quantity: int


class OrderResponse(BaseModel):
    id: int
    status: str
    total_amount: int
    delivery_address: str
    created_at: datetime
    items: list[OrderItemResponse]


class OrderStatusResponse(BaseModel):
    id: int
    status: str
    total_amount: int
    created_at: datetime
    updated_at: datetime
