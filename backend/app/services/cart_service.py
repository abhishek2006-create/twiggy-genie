from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload
from app.models import Cart, CartItem, Dish, Restaurant, User

class CartServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)

ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "tree nuts": "tree_nut",
    "tree-nuts": "tree_nut",
    "tree nut": "tree_nut",
    "tree_nut": "tree_nut",
}

def normalize_allergens(values: list[str] | None) -> set[str]:
    normalized = set()

    for value in values or []:
        item = str(value).strip().lower()
        normalized.add(ALLERGEN_ALIASES.get(item, item))

    return normalized


def validate_dish_for_user(dish: Dish, user: User) -> None:
    if user.diet == "veg" and dish.veg_type != "veg":
        raise CartServiceError("This dish does not match your vegetarian preference.", 403)

    if user.diet == "jain":
        if dish.veg_type != "veg" or not dish.jain_friendly:
            raise CartServiceError("This dish is not marked as Jain-friendly.", 403)

    if user.diet == "eggetarian" and dish.veg_type not in {"veg", "egg"}:
        raise CartServiceError("This dish does not match your eggetarian preference.", 403)

    user_allergens = normalize_allergens(user.allergens)
    dish_allergens = normalize_allergens(dish.allergens)

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise CartServiceError(
            "This dish contains an allergen excluded in your profile.",
            403,
        )


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(
        select(Cart)
        .where(Cart.user_id == user.id)
        .options(
            selectinload(Cart.items)
            .joinedload(CartItem.dish)
            .joinedload(Dish.restaurant)
        )
    )

    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

    return cart


def serialize_cart(cart: Cart, user: User) -> dict:
    items = []
    total_amount = 0
    item_count = 0

    for item in cart.items:
        dish = item.dish
        restaurant = dish.restaurant
        subtotal = dish.price * item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal,
        })

        total_amount += subtotal
        item_count += item.quantity

    return {
        "items": items,
        "item_count": item_count,
        "total_amount": total_amount,
        "budget": user.budget,
        "within_budget": user.budget is None or total_amount <= user.budget,
    }


def get_cart(db: Session, user: User) -> dict:
    cart = get_or_create_cart(db, user)
    db.commit()
    return serialize_cart(cart, user)


def add_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
) -> dict:
    if quantity < 1 or quantity > 20:
        raise CartServiceError("Quantity must be between 1 and 20.")

    dish = db.scalar(
        select(Dish)
        .where(Dish.id == dish_id)
        .options(joinedload(Dish.restaurant))
    )

    if dish is None:
        raise CartServiceError("Dish not found.", 404)

    if not dish.restaurant.is_open:
        raise CartServiceError("This restaurant is currently closed.", 409)

    validate_dish_for_user(dish, user)

    cart = get_or_create_cart(db, user)

    existing = next(
        (item for item in cart.items if item.dish_id == dish.id),
        None,
    )

    new_quantity = quantity + (existing.quantity if existing else 0)

    if new_quantity > 20:
        raise CartServiceError("Maximum quantity per dish is 20.")

    if existing:
        existing.quantity = new_quantity
    else:
        cart.items.append(CartItem(dish_id=dish.id, quantity=quantity))

    db.commit()
    db.refresh(cart)

    cart = get_or_create_cart(db, user)
    return serialize_cart(cart, user)


def update_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
) -> dict:
    if quantity < 1 or quantity > 20:
        raise CartServiceError("Quantity must be between 1 and 20.")

    cart = get_or_create_cart(db, user)

    item = next(
        (item for item in cart.items if item.dish_id == dish_id),
        None,
    )

    if item is None:
        raise CartServiceError("Cart item not found.", 404)

    validate_dish_for_user(item.dish, user)

    if not item.dish.restaurant.is_open:
        raise CartServiceError("This restaurant is currently closed.", 409)

    item.quantity = quantity

    db.commit()

    cart = get_or_create_cart(db, user)
    return serialize_cart(cart, user)


def remove_item(db: Session, user: User, dish_id: str) -> dict:
    cart = get_or_create_cart(db, user)

    item = next(
        (item for item in cart.items if item.dish_id == dish_id),
        None,
    )

    if item is None:
        raise CartServiceError("Cart item not found.", 404)

    db.delete(item)
    db.commit()

    cart = get_or_create_cart(db, user)
    return serialize_cart(cart, user)


def clear_cart(db: Session, user: User) -> dict:
    cart = get_or_create_cart(db, user)
    cart.items.clear()
    db.commit()

    cart = get_or_create_cart(db, user)
    return serialize_cart(cart, user)
