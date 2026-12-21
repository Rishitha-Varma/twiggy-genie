from fastapi import APIRouter, Depends, HTTPException, Query

from sqlalchemy.orm import Session

from database import get_db

from models import Restaurant, Dish, User

from auth import get_current_user

from guardrails import is_safe_dish

from utils import restaurant_distance, calculate_eta


router = APIRouter(
    prefix="/api",
    tags=["Restaurants and Menu"]
)


# Convert restaurant into response

def restaurant_response(user, restaurant):

    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "open_hours": restaurant.open_hours,
        "is_open": restaurant.is_open,
        "price_band": restaurant.price_band,
        "distance_km": restaurant_distance(
            user, restaurant
        )
    }


# Convert dish into response

def dish_response(user, restaurant, dish):

    return {
        "id": dish.id,
        "restaurant_id": dish.restaurant_id,
        "restaurant_name": restaurant.name,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": dish.allergens,
        "price": dish.price,
        "rating": dish.rating,
        "prep_minutes": dish.prep_minutes,
        "eta_minutes": calculate_eta(
            user, restaurant, dish
        ),
        "is_open": restaurant.is_open
    }


# Search restaurants

@router.get("/restaurants/search")
def search_restaurants(
    query: str = "",
    cuisine: str = "",
    max_price: int | None = Query(None, gt=0),
    min_rating: float = Query(0, ge=0, le=5),
    max_eta: int | None = Query(None, gt=0),
    open_only: bool = True,
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    budget = (
        max_price
        if max_price is not None
        else user.budget
    )

    restaurants = db.query(Restaurant).filter(
        Restaurant.city.ilike(user.city.strip()),
        Restaurant.rating >= min_rating
    )

    if query:

        restaurants = restaurants.filter(
            Restaurant.name.ilike(f"%{query}%")
        )

    if cuisine:

        restaurants = restaurants.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if open_only:

        restaurants = restaurants.filter(
            Restaurant.is_open == True
        )

    restaurants = restaurants.order_by(
        Restaurant.rating.desc()
    ).all()

    results = []

    for restaurant in restaurants:

        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id,
            Dish.price <= budget
        ).all()

        matching_dishes = []

        for dish in dishes:

            if not is_safe_dish(user, dish):
                continue

            eta = calculate_eta(
                user, restaurant, dish
            )

            if max_eta is not None:

                if eta is None or eta > max_eta:
                    continue

            matching_dishes.append(dish)

        if not matching_dishes:
            continue

        result = restaurant_response(
            user, restaurant
        )

        result["matching_dishes"] = len(
            matching_dishes
        )

        result["minimum_price"] = min(
            dish.price for dish in matching_dishes
        )

        results.append(result)

        if len(results) >= limit:
            break

    return {
        "count": len(results),
        "budget": budget,
        "restaurants": results
    }


# Get restaurant menu

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    max_price: int | None = Query(None, gt=0),
    max_eta: int | None = Query(None, gt=0),
    min_rating: float = Query(0, ge=0, le=5),
    min_spice: int = Query(0, ge=0, le=5),
    max_spice: int = Query(5, ge=0, le=5),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    if min_spice > max_spice:

        raise HTTPException(
            status_code=400,
            detail="Invalid spice level range"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id,
        Restaurant.city.ilike(user.city.strip())
    ).first()

    if not restaurant:

        raise HTTPException(
            status_code=404,
            detail="Restaurant not found in your city"
        )

    budget = (
        max_price
        if max_price is not None
        else user.budget
    )

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id,
        Dish.price <= budget,
        Dish.rating >= min_rating,
        Dish.spice_level >= min_spice,
        Dish.spice_level <= max_spice
    ).order_by(Dish.rating.desc()).all()

    results = []

    for dish in dishes:

        if not is_safe_dish(user, dish):
            continue

        eta = calculate_eta(
            user, restaurant, dish
        )

        if max_eta is not None:

            if eta is None or eta > max_eta:
                continue

        results.append(
            dish_response(user, restaurant, dish)
        )

    return {
        "restaurant": restaurant_response(
            user, restaurant
        ),
        "count": len(results),
        "budget": budget,
        "dishes": results
    }


# Search dishes across restaurants

@router.get("/dishes/search")
def search_dishes(
    query: str = "",
    cuisine: str = "",
    max_price: int | None = Query(None, gt=0),
    max_eta: int | None = Query(None, gt=0),
    min_rating: float = Query(0, ge=0, le=5),
    min_spice: int = Query(0, ge=0, le=5),
    max_spice: int = Query(5, ge=0, le=5),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    if min_spice > max_spice:

        raise HTTPException(
            status_code=400,
            detail="Invalid spice level range"
        )

    budget = (
        max_price
        if max_price is not None
        else user.budget
    )

    dishes = db.query(Dish, Restaurant).join(
        Restaurant,
        Dish.restaurant_id == Restaurant.id
    ).filter(
        Restaurant.city.ilike(user.city.strip()),
        Restaurant.is_open == True,
        Dish.price <= budget,
        Dish.rating >= min_rating,
        Dish.spice_level >= min_spice,
        Dish.spice_level <= max_spice
    )

    if query:

        dishes = dishes.filter(
            Dish.name.ilike(f"%{query}%")
        )

    if cuisine:

        dishes = dishes.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    dishes = dishes.order_by(
        Dish.rating.desc()
    ).all()

    results = []

    for dish, restaurant in dishes:

        if not is_safe_dish(user, dish):
            continue

        eta = calculate_eta(
            user, restaurant, dish
        )

        if max_eta is not None:

            if eta is None or eta > max_eta:
                continue

        results.append(
            dish_response(user, restaurant, dish)
        )

        if len(results) >= limit:
            break

    return {
        "count": len(results),
        "budget": budget,
        "dishes": results
    }