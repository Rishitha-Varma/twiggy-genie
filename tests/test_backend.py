import os
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


# Locate backend folder

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))


# Use a separate temporary test database

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = uuid.uuid4().hex


from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from models import Restaurant, Dish, Confirmation
from main import app

import json
import time


# Create test database

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)


@event.listens_for(test_engine, "connect")
def enable_foreign_keys(connection, record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestSession = sessionmaker(
    bind=test_engine,
    autoflush=False
)


# Override original database connection

def override_get_db():

    db = TestSession()

    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_database():

    Base.metadata.create_all(bind=test_engine)

    db = TestSession()

    dataset = ROOT_DIR / "dataset"

    with open(
        dataset / "restaurants.json",
        encoding="utf-8"
    ) as file:
        restaurants = json.load(file)

    with open(
        dataset / "dishes.json",
        encoding="utf-8"
    ) as file:
        dishes = json.load(file)

    for restaurant in restaurants:
        db.add(Restaurant(**restaurant))

    db.flush()

    for dish in dishes:
        db.add(Dish(**dish))

    db.commit()
    db.close()

    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


client = TestClient(app)


# Generate fresh user authentication

def get_headers(
    diet="veg",
    allergens=None,
    city="Bengaluru",
    budget=500
):

    response = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": city,
            "budget": budget
        }
    )

    assert response.status_code == 200

    token = response.json()["token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# Add test dish

def add_dish(headers, quantity=1):

    return client.post(
        "/api/cart/add",
        headers=headers,
        json={
            "dish_id": "D0001",
            "quantity": quantity
        }
    )


# Generate order preview

def preview(headers):

    response = client.post(
        "/api/orders/preview",
        headers=headers
    )

    assert response.status_code == 200

    return response.json()["confirmation_id"]


# Confirm order

def confirm(headers, confirmation_id, budget=False):

    return client.post(
        "/api/orders/confirm",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "approved": True,
            "approve_over_budget": budget
        }
    )


# Place order

def place(headers, confirmation_id):

    return client.post(
        "/api/orders/place",
        headers=headers,
        json={
            "confirmation_id": confirmation_id
        }
    )


# TEST 1: Server health

def test_health():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# TEST 2: Dataset statistics

def test_dataset():

    response = client.get("/api/stats")

    assert response.status_code == 200

    data = response.json()

    assert data["restaurants"] == 120
    assert data["dishes"] == 3000


# TEST 3: Signup and login

def test_signup_login():

    email = f"{uuid.uuid4().hex}@example.com"

    response = client.post(
        "/api/signup",
        json={
            "name": "Test User",
            "email": email,
            "password": "Test1234",
            "city": "Bengaluru",
            "diet": "veg"
        }
    )

    assert response.status_code == 201

    response = client.post(
        "/api/login",
        json={
            "email": email,
            "password": "Test1234"
        }
    )

    assert response.status_code == 200
    assert "token" in response.json()


# TEST 4: Evaluation token

def test_evaluation_token():

    headers = get_headers()

    assert "Authorization" in headers


# TEST 5: Protected endpoint

def test_unauthorized_access():

    response = client.get("/api/cart")

    assert response.status_code in [401, 403]


# TEST 6: Invalid token

def test_invalid_token():

    response = client.get(
        "/api/profile",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


# TEST 7: User profile

def test_profile():

    headers = get_headers(
        diet="jain",
        allergens=["peanut"]
    )

    response = client.get(
        "/api/profile",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["diet"] == "jain"
    assert "peanut" in response.json()["allergens"]


# TEST 8: Restaurant search

def test_restaurant_search():

    headers = get_headers()

    response = client.get(
        "/api/restaurants/search",
        headers=headers
    )

    assert response.status_code == 200

    restaurants = response.json()["restaurants"]

    assert len(restaurants) > 0

    for restaurant in restaurants:

        assert restaurant["city"] == "Bengaluru"
        assert restaurant["is_open"] is True


# TEST 9: Vegetarian filtering

def test_vegetarian_filter():

    headers = get_headers(diet="veg")

    response = client.get(
        "/api/dishes/search",
        headers=headers
    )

    assert response.status_code == 200

    dishes = response.json()["dishes"]

    assert len(dishes) > 0

    for dish in dishes:

        assert dish["veg_type"] == "veg"


# TEST 10: Jain filtering

def test_jain_filter():

    headers = get_headers(diet="jain")

    response = client.get(
        "/api/dishes/search",
        headers=headers
    )

    assert response.status_code == 200

    dishes = response.json()["dishes"]

    assert len(dishes) > 0

    for dish in dishes:

        assert dish["veg_type"] == "veg"
        assert dish["jain_friendly"] is True


# TEST 11: Allergen filtering

def test_allergen_filter():

    headers = get_headers(
        allergens=["peanut", "dairy"]
    )

    response = client.get(
        "/api/dishes/search",
        headers=headers
    )

    assert response.status_code == 200

    dishes = response.json()["dishes"]

    assert len(dishes) > 0

    for dish in dishes:

        assert "peanut" not in dish["allergens"]
        assert "dairy" not in dish["allergens"]


# TEST 12: Budget filtering

def test_budget_filter():

    headers = get_headers(budget=300)

    response = client.get(
        "/api/dishes/search",
        headers=headers
    )

    assert response.status_code == 200

    dishes = response.json()["dishes"]

    assert len(dishes) > 0

    for dish in dishes:

        assert dish["price"] <= 300


# TEST 13: Add to cart

def test_add_to_cart():

    headers = get_headers()

    response = add_dish(headers)

    assert response.status_code == 200
    assert response.json()["cart"]["total"] == 343


# TEST 14: Update cart

def test_update_cart():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    response = client.put(
        "/api/cart/D0001",
        headers=headers,
        json={"quantity": 2}
    )

    assert response.status_code == 200
    assert response.json()["cart"]["total"] == 686


# TEST 15: User isolation

def test_user_isolation():

    user1 = get_headers()
    user2 = get_headers()

    assert add_dish(user1).status_code == 200

    response = client.get(
        "/api/cart",
        headers=user2
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


# TEST 16: Empty cart preview

def test_empty_cart_preview():

    headers = get_headers()

    response = client.post(
        "/api/orders/preview",
        headers=headers
    )

    assert response.status_code == 400


# TEST 17: Order without confirmation

def test_order_without_confirmation():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    response = place(headers, confirmation_id)

    assert response.status_code == 400


# TEST 18: Successful order

def test_successful_order():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    assert confirm(
        headers, confirmation_id
    ).status_code == 200

    response = place(headers, confirmation_id)

    assert response.status_code == 200
    assert response.json()["status"] == "PLACED"


# TEST 19: Confirmation reuse

def test_confirmation_reuse():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    assert confirm(
        headers, confirmation_id
    ).status_code == 200

    assert place(
        headers, confirmation_id
    ).status_code == 200

    response = place(headers, confirmation_id)

    assert response.status_code == 400


# TEST 20: Expired confirmation

def test_expired_confirmation():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    db = TestSession()

    confirmation = db.get(
        Confirmation, confirmation_id
    )

    confirmation.expires_at = time.time() - 1

    db.commit()
    db.close()

    response = confirm(headers, confirmation_id)

    assert response.status_code == 400


# TEST 21: Cart change invalidates confirmation

def test_cart_change():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    assert confirm(
        headers, confirmation_id
    ).status_code == 200

    assert add_dish(headers).status_code == 200

    response = place(headers, confirmation_id)

    assert response.status_code == 400


# TEST 22: Budget approval required

def test_budget_approval():

    headers = get_headers(budget=500)

    assert add_dish(
        headers, quantity=2
    ).status_code == 200

    confirmation_id = preview(headers)

    response = confirm(
        headers,
        confirmation_id,
        budget=False
    )

    assert response.status_code == 400


# TEST 23: Additional confirmation above Rs.2000

def test_extra_confirmation():

    headers = get_headers()

    assert add_dish(
        headers, quantity=7
    ).status_code == 200

    confirmation_id = preview(headers)

    response = confirm(
        headers,
        confirmation_id,
        budget=True
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "AWAITING_SECOND_CONFIRMATION"
    )

    assert place(
        headers, confirmation_id
    ).status_code == 400

    response = client.post(
        "/api/orders/confirm-extra",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "approved": True
        }
    )

    assert response.status_code == 200

    assert place(
        headers, confirmation_id
    ).status_code == 200


# TEST 24: Order tracking

def test_order_tracking():

    headers = get_headers()

    assert add_dish(headers).status_code == 200

    confirmation_id = preview(headers)

    assert confirm(
        headers, confirmation_id
    ).status_code == 200

    response = place(headers, confirmation_id)

    assert response.status_code == 200

    order_id = response.json()["order_id"]

    response = client.get(
        f"/api/orders/{order_id}/track",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["order_id"] == order_id


# TEST 25: Order isolation

def test_order_isolation():

    user1 = get_headers()
    user2 = get_headers()

    assert add_dish(user1).status_code == 200

    confirmation_id = preview(user1)

    assert confirm(
        user1, confirmation_id
    ).status_code == 200

    response = place(user1, confirmation_id)

    assert response.status_code == 200

    order_id = response.json()["order_id"]

    response = client.get(
        f"/api/orders/{order_id}/track",
        headers=user2
    )

    assert response.status_code == 404