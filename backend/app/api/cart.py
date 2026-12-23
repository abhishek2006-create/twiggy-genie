
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.models import User
from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
)
from app.services import cart_service

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def execute_cart_action(action, *args):
    try:
        return action(*args)
    except cart_service.CartServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc


@router.get("", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(cart_service.get_cart, db, user)


@router.post(
    "/items",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
)
def add_cart_item(
    payload: CartItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        cart_service.add_item,
        db,
        user,
        payload.dish_id,
        payload.quantity,
    )


@router.put("/items/{dish_id}", response_model=CartResponse)
def update_cart_item(
    dish_id: str,
    payload: CartItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        cart_service.update_item,
        db,
        user,
        dish_id,
        payload.quantity,
    )


@router.delete("/items/{dish_id}", response_model=CartResponse)
def delete_cart_item(
    dish_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        cart_service.remove_item,
        db,
        user,
        dish_id,
    )


@router.delete("", response_model=CartResponse)
def delete_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(cart_service.clear_cart, db, user)
