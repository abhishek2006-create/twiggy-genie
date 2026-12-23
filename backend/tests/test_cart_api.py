import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.session import SessionLocal
from app.models import Cart, User


client = TestClient(app)


def cleanup_user(user_id: int):
    with SessionLocal() as db:
        cart = db.scalar(
            select(Cart).where(Cart.user_id == user_id)
        )
        if cart is not None:
            db.delete(cart)
            db.flush()

        user = db.get(User, user_id)
        if user is not None:
            db.delete(user)

        db.commit()


@pytest.fixture
def authenticated_user():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Bengaluru",
            "budget": 1000,
        },
    )

    assert response.status_code == 201

    data = response.json()
    token = data["access_token"]
    user_id = data["user"]["id"]

    yield {
        "token": token,
        "user_id": user_id,
        "headers": {"Authorization": f"Bearer {token}"},
    }

    cleanup_user(user_id)


def test_cart_requires_authentication():
    response = client.get("/api/cart")
    assert response.status_code == 401


def test_cart_starts_empty(authenticated_user):
    response = client.get(
        "/api/cart",
        headers=authenticated_user["headers"],
    )

    assert response.status_code == 200
    data = response.json()

    assert data["items"] == []
    assert data["item_count"] == 0
    assert data["total_amount"] == 0
    assert data["within_budget"] is True


def test_add_valid_vegetarian_dish(authenticated_user):
    response = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 2},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 1
    assert data["items"][0]["dish_id"] == "D0001"
    assert data["items"][0]["quantity"] == 2
    assert data["total_amount"] == data["items"][0]["unit_price"] * 2


def test_unknown_dish_returns_404(authenticated_user):
    response = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "UNKNOWN", "quantity": 1},
    )

    assert response.status_code == 404


def test_invalid_quantity_is_rejected(authenticated_user):
    response = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 21},
    )

    assert response.status_code == 422


def test_cart_is_isolated_between_users(authenticated_user):
    first_response = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert first_response.status_code == 200

    second_token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Bengaluru",
            "budget": 1000,
        },
    )
    assert second_token_response.status_code == 201

    second_headers = {
        "Authorization": f"Bearer {second_token_response.json()['access_token']}"
    }
    second_user_id = second_token_response.json()["user"]["id"]

    try:
        second_cart = client.get("/api/cart", headers=second_headers)

        assert second_cart.status_code == 200
        assert second_cart.json()["items"] == []
    finally:
        cleanup_user(second_user_id)


def test_update_cart_item_quantity(authenticated_user):
    added = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert added.status_code == 200

    updated = client.put(
        "/api/cart/items/D0001",
        headers=authenticated_user["headers"],
        json={"quantity": 3},
    )

    assert updated.status_code == 200
    assert updated.json()["items"][0]["quantity"] == 3


def test_remove_cart_item(authenticated_user):
    added = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert added.status_code == 200

    removed = client.delete(
        "/api/cart/items/D0001",
        headers=authenticated_user["headers"],
    )

    assert removed.status_code == 200
    assert removed.json()["items"] == []
    assert removed.json()["total_amount"] == 0


def test_clear_cart(authenticated_user):
    added = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert added.status_code == 200

    cleared = client.delete(
        "/api/cart",
        headers=authenticated_user["headers"],
    )

    assert cleared.status_code == 200
    assert cleared.json()["items"] == []
    assert cleared.json()["item_count"] == 0


def test_cart_budget_warning(authenticated_user):
    with SessionLocal() as db:
        user = db.get(User, authenticated_user["user_id"])
        user.budget = 1
        db.commit()

    response = client.post(
        "/api/cart/items",
        headers=authenticated_user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )

    assert response.status_code == 200
    assert response.json()["within_budget"] is False

@pytest.fixture
def create_authenticated_user():
    created_user_ids = []

    def create(profile):
        response = client.post("/api/eval/token", json=profile)
        assert response.status_code == 201

        data = response.json()
        user_id = data["user"]["id"]
        created_user_ids.append(user_id)

        return {
            "user_id": user_id,
            "headers": {
                "Authorization": f"Bearer {data['access_token']}"
            },
        }

    yield create

    for user_id in created_user_ids:
        cleanup_user(user_id)


def test_vegetarian_user_cannot_add_chicken(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "veg",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0002", "quantity": 1},
    )

    assert response.status_code == 403


def test_eggetarian_user_cannot_add_chicken(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "eggetarian",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0002", "quantity": 1},
    )

    assert response.status_code == 403


def test_jain_user_cannot_add_non_jain_vegetarian_dish(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "jain",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0001", "quantity": 1},
    )

    assert response.status_code == 403


def test_jain_user_can_add_jain_friendly_dish(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "jain",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0003", "quantity": 1},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["dish_id"] == "D0003"


def test_peanut_allergy_blocks_dish_using_peanut_alias(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "nonveg",
        "allergens": ["peanuts"],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0052", "quantity": 1},
    )

    assert response.status_code == 403


def test_tree_nut_allergy_blocks_jain_friendly_dish(create_authenticated_user):
    user = create_authenticated_user({
        "diet": "jain",
        "allergens": ["tree nuts"],
        "city": "Bengaluru",
        "budget": 1000,
    })

    response = client.post(
        "/api/cart/items",
        headers=user["headers"],
        json={"dish_id": "D0003", "quantity": 1},
    )

    assert response.status_code == 403
