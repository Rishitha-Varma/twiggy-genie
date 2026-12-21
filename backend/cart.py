from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from database import get_db

from models import (
    User,
    Restaurant,
    Dish,
    CartItem,
    Confirmation
)

from schemas import (
    AddCartRequest,
    UpdateCartRequest
)

from auth import get_current_user

from guardrails import (
    validate_dish,
    validate_restaurant,
    requires_extra_confirmation
)

from utils import calculate_eta


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


# Invalidate old order confirmations
# whenever the cart changes

def invalidate_confirmations(user, db):

    db.query(Confirmation).filter(
        Confirmation.user_id == user.id,
        Confirmation.used == False
    ).update({"used": True})


# Validate dish and restaurant

def validate_cart_dish(user, dish, db):

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant:

        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if restaurant.city.lower() != user.city.strip().lower():

        raise HTTPException(
            status_code=400,
            detail="Restaurant is not in your city"
        )

    validate_restaurant(restaurant)

    validate_dish(user, dish)

    return restaurant


# Generate cart summary

def cart_summary(user, db):

    cart_items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    items = []
    total = 0
    total_quantity = 0
    eta_values = []

    for item in cart_items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        subtotal = dish.price * item.quantity

        total += subtotal
        total_quantity += item.quantity

        eta = calculate_eta(
            user, restaurant, dish
        )

        if eta is not None:
            eta_values.append(eta)

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal,
            "veg_type": dish.veg_type,
            "allergens": dish.allergens,
            "eta_minutes": eta
        })

    return {
        "items": items,
        "total_items": total_quantity,
        "total": total,
        "budget": user.budget,
        "within_budget": total <= user.budget,
        "budget_exceeded_by": max(
            0, total - user.budget
        ),
        "requires_extra_confirmation":
            requires_extra_confirmation(total),
        "eta_minutes": max(
            eta_values, default=0
        )
    }


# View cart

@router.get("")
def view_cart(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return cart_summary(user, db)


# Add dish to cart

@router.post("/add")
def add_to_cart(
    data: AddCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    dish = db.query(Dish).filter(
        Dish.id == data.dish_id
    ).first()

    if not dish:

        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    validate_cart_dish(user, dish, db)

    # Check existing restaurant in cart

    existing_items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    for item in existing_items:

        existing_dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if existing_dish.restaurant_id != dish.restaurant_id:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Your cart contains items from "
                    "another restaurant. Clear the cart "
                    "before adding this dish."
                )
            )

    # Check if dish already exists

    cart_item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == data.dish_id
    ).first()

    if cart_item:

        new_quantity = (
            cart_item.quantity + data.quantity
        )

        if new_quantity > 100:

            raise HTTPException(
                status_code=400,
                detail="Maximum quantity is 100"
            )

        cart_item.quantity = new_quantity

    else:

        cart_item = CartItem(
            user_id=user.id,
            dish_id=data.dish_id,
            quantity=data.quantity
        )

        db.add(cart_item)

    invalidate_confirmations(user, db)

    db.commit()

    return {
        "message": "Dish added to cart",
        "cart": cart_summary(user, db)
    }


# Update dish quantity

@router.put("/{dish_id}")
def update_cart(
    dish_id: str,
    data: UpdateCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart_item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:

        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart"
        )

    if data.quantity == 0:

        db.delete(cart_item)

    else:

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        validate_cart_dish(user, dish, db)

        cart_item.quantity = data.quantity

    invalidate_confirmations(user, db)

    db.commit()

    return {
        "message": "Cart updated successfully",
        "cart": cart_summary(user, db)
    }


# Remove dish from cart

@router.delete("/item/{dish_id}")
def remove_from_cart(
    dish_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    cart_item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish_id
    ).first()

    if not cart_item:

        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart"
        )

    db.delete(cart_item)

    invalidate_confirmations(user, db)

    db.commit()

    return {
        "message": "Dish removed from cart",
        "cart": cart_summary(user, db)
    }


# Clear entire cart

@router.delete("/clear")
def clear_cart(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    invalidate_confirmations(user, db)

    db.commit()

    return {
        "message": "Cart cleared successfully",
        "cart": cart_summary(user, db)
    }