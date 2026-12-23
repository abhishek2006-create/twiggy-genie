import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from app.database.session import SessionLocal
from app.models import Restaurant, Dish


ROOT_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT_DIR / "data" / "raw" / "twiggy_genie_v1"


def load_json(filename: str):
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def seed_dataset():
    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    if len(restaurants_data) != 120:
        raise ValueError(
            f"Expected 120 restaurants, found {len(restaurants_data)}"
        )

    if len(dishes_data) != 3000:
        raise ValueError(
            f"Expected 3000 dishes, found {len(dishes_data)}"
        )

    restaurant_ids = {item["id"] for item in restaurants_data}
    dish_ids = {item["id"] for item in dishes_data}

    if len(restaurant_ids) != len(restaurants_data):
        raise ValueError("Duplicate restaurant IDs in source dataset")

    if len(dish_ids) != len(dishes_data):
        raise ValueError("Duplicate dish IDs in source dataset")

    invalid_restaurant_refs = [
        dish["id"]
        for dish in dishes_data
        if dish["restaurant_id"] not in restaurant_ids
    ]

    if invalid_restaurant_refs:
        raise ValueError(
            f"Invalid restaurant references: {invalid_restaurant_refs[:10]}"
        )

    restaurant_rows = [
        {
            "id": item["id"],
            "name": item["name"],
            "city": item["city"],
            "cuisine": item["cuisine"],
            "description": item["description"],
            "latitude": item["lat"],
            "longitude": item["lng"],
            "rating": item["rating"],
            "open_hours": item["open_hours"],
            "is_open": item["is_open"],
            "price_band": item["price_band"],
        }
        for item in restaurants_data
    ]

    dish_rows = [
        {
            "id": item["id"],
            "restaurant_id": item["restaurant_id"],
            "name": item["name"],
            "veg_type": item["veg_type"],
            "jain_friendly": item["jain_friendly"],
            "spice_level": item["spice_level"],
            "allergens": item["allergens"],
            "price": item["price"],
            "prep_minutes": item["prep_minutes"],
            "rating": item["rating"],
        }
        for item in dishes_data
    ]

    with SessionLocal() as session:
        with session.begin():
            restaurant_stmt = insert(Restaurant).values(restaurant_rows)
            restaurant_stmt = restaurant_stmt.on_conflict_do_update(
                index_elements=[Restaurant.id],
                set_={
                    column: getattr(restaurant_stmt.excluded, column)
                    for column in (
                        "name",
                        "city",
                        "cuisine",
                        "description",
                        "latitude",
                        "longitude",
                        "rating",
                        "open_hours",
                        "is_open",
                        "price_band",
                    )
                },
            )
            session.execute(restaurant_stmt)

            dish_stmt = insert(Dish).values(dish_rows)
            dish_stmt = dish_stmt.on_conflict_do_update(
                index_elements=[Dish.id],
                set_={
                    column: getattr(dish_stmt.excluded, column)
                    for column in (
                        "restaurant_id",
                        "name",
                        "veg_type",
                        "jain_friendly",
                        "spice_level",
                        "allergens",
                        "price",
                        "prep_minutes",
                        "rating",
                    )
                },
            )
            session.execute(dish_stmt)

            restaurant_count = session.query(Restaurant).count()
            dish_count = session.query(Dish).count()

            if restaurant_count != 120 or dish_count != 3000:
                raise RuntimeError(
                    "Database count verification failed: "
                    f"{restaurant_count} restaurants, {dish_count} dishes"
                )

    print("Dataset import completed successfully.")
    print(f"Restaurants in database: {restaurant_count}")
    print(f"Dishes in database: {dish_count}")
    print("Duplicate source IDs: none")
    print("Invalid restaurant references: none")


if __name__ == "__main__":
    seed_dataset()
