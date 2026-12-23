from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Restaurant, Dish
from app.schemas.catalog import (
    RestaurantResponse,
    DishResponse,
    MenuResponse,
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("", response_model=list[RestaurantResponse])
def search_restaurants(
    city: str | None = Query(default=None, max_length=80),
    cuisine: str | None = Query(default=None, max_length=100),
    is_open: bool | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    db: Session = Depends(get_db),
):
    statement = select(Restaurant)

    if city:
        statement = statement.where(Restaurant.city.ilike(city.strip()))

    if cuisine:
        statement = statement.where(Restaurant.cuisine.ilike(cuisine.strip()))

    if is_open is not None:
        statement = statement.where(Restaurant.is_open == is_open)

    if min_rating is not None:
        statement = statement.where(Restaurant.rating >= min_rating)

    statement = statement.order_by(
        Restaurant.rating.desc(),
        Restaurant.name.asc(),
    )

    return db.scalars(statement).all()


@router.get("/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant(
    restaurant_id: str,
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    return restaurant


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def get_menu(
    restaurant_id: str,
    veg_type: str | None = Query(
        default=None,
        pattern="^(veg|nonveg|egg)$",
    ),
    jain_friendly: bool | None = None,
    exclude_allergens: list[str] = Query(default=[]),
    max_price: int | None = Query(default=None, gt=0),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    statement = select(Dish).where(
        Dish.restaurant_id == restaurant_id
    )

    if veg_type:
        statement = statement.where(Dish.veg_type == veg_type)

    if jain_friendly is not None:
        statement = statement.where(Dish.jain_friendly == jain_friendly)

    if max_price is not None:
        statement = statement.where(Dish.price <= max_price)

    if max_spice_level is not None:
        statement = statement.where(Dish.spice_level <= max_spice_level)

    dishes = db.scalars(
        statement.order_by(Dish.rating.desc(), Dish.name.asc())
    ).all()

    excluded = {item.strip().lower() for item in exclude_allergens}

    if excluded:
        dishes = [
            dish for dish in dishes
            if not excluded.intersection(
                str(allergen).lower() for allergen in (dish.allergens or [])
            )
        ]

    return MenuResponse(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        city=restaurant.city,
        dishes=dishes,
        total=len(dishes),
    )
