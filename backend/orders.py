import time
import uuid

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from database import get_db

from models import (
    User,
    Dish,
    Restaurant,
    CartItem,
    Confirmation,
    Order,
    OrderItem
)

from schemas import (
    ConfirmOrderRequest,
    ExtraConfirmationRequest,
    PlaceOrderRequest
)

from auth import get_current_user

from cart import (
    cart_summary,
    validate_cart_dish,
    invalidate_confirmations
)

from guardrails import requires_extra_confirmation


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


CONFIRMATION_EXPIRY = 300


# Validate all dishes in the cart

def validate_entire_cart(user, db):

    cart_items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    if not cart_items:

        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    restaurant_ids = set()

    for item in cart_items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:

            raise HTTPException(
                status_code=404,
                detail="Dish not found"
            )

        validate_cart_dish(user, dish, db)

        restaurant_ids.add(dish.restaurant_id)

    if len(restaurant_ids) != 1:

        raise HTTPException(
            status_code=400,
            detail="Order must contain items from one restaurant"
        )

    return cart_items


# Generate a snapshot of the cart and user preferences

def create_snapshot(user, db):

    summary = cart_summary(user, db)

    items = []

    for item in summary["items"]:

        items.append({
            "dish_id": item["dish_id"],
            "restaurant_id": item["restaurant_id"],
            "quantity": item["quantity"],
            "unit_price": item["unit_price"]
        })

    items.sort(key=lambda item: item["dish_id"])

    return {
        "items": items,
        "total": summary["total"],
        "diet": user.diet,
        "allergens": sorted(user.allergens or []),
        "budget": user.budget,
        "city": user.city,
        "address": user.address,
        "lat": user.lat,
        "lng": user.lng,
        "approved": False,
        "budget_approved": False
    }


# Retrieve valid confirmation

def get_confirmation(confirmation_id, user, db):

    confirmation = db.query(Confirmation).filter(
        Confirmation.id == confirmation_id,
        Confirmation.user_id == user.id
    ).first()

    if not confirmation:

        raise HTTPException(
            status_code=404,
            detail="Confirmation not found"
        )

    if confirmation.used:

        raise HTTPException(
            status_code=400,
            detail="Confirmation already used or invalidated"
        )

    if time.time() >= confirmation.expires_at:

        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Preview order again."
        )

    return confirmation


# Check whether cart or preferences have changed

def validate_snapshot(confirmation, user, db):

    validate_entire_cart(user, db)

    current = create_snapshot(user, db)

    previous = confirmation.cart_snapshot

    keys = [
        "items",
        "total",
        "diet",
        "allergens",
        "budget",
        "city",
        "address",
        "lat",
        "lng"
    ]

    for key in keys:

        if current[key] != previous[key]:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Cart or profile has changed. "
                    "Preview order again."
                )
            )


# 1. Preview order

@router.post("/preview")
def preview_order(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    validate_entire_cart(user, db)

    summary = cart_summary(user, db)

    snapshot = create_snapshot(user, db)

    invalidate_confirmations(user, db)

    confirmation = Confirmation(
        id=str(uuid.uuid4()),
        user_id=user.id,
        cart_snapshot=snapshot,
        total=summary["total"],
        expires_at=time.time() + CONFIRMATION_EXPIRY,
        used=False,
        requires_second_approval=(
            requires_extra_confirmation(summary["total"])
        ),
        second_approved=False
    )

    db.add(confirmation)
    db.commit()

    return {
        "message": "Review your order before confirming",
        "confirmation_id": confirmation.id,
        "expires_in_seconds": CONFIRMATION_EXPIRY,
        "cart": summary,
        "delivery_address": user.address or user.city,
        "requires_budget_approval": (
            summary["total"] > user.budget
        ),
        "requires_second_approval": (
            confirmation.requires_second_approval
        ),
        "status": "AWAITING_CONFIRMATION"
    }


# 2. First user confirmation

@router.post("/confirm")
def confirm_order(
    data: ConfirmOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    confirmation = get_confirmation(
        data.confirmation_id, user, db
    )

    validate_snapshot(confirmation, user, db)

    if not data.approved:

        raise HTTPException(
            status_code=400,
            detail="Explicit user approval is required"
        )

    if (
        confirmation.total > user.budget
        and not data.approve_over_budget
    ):

        raise HTTPException(
            status_code=400,
            detail="Order exceeds budget. Budget approval required."
        )

    snapshot = dict(confirmation.cart_snapshot)

    snapshot["approved"] = True

    snapshot["budget_approved"] = (
        data.approve_over_budget
        or confirmation.total <= user.budget
    )

    confirmation.cart_snapshot = snapshot

    db.commit()

    if confirmation.requires_second_approval:

        return {
            "message": (
                "Order exceeds Rs.2000. "
                "Additional confirmation required."
            ),
            "confirmation_id": confirmation.id,
            "status": "AWAITING_SECOND_CONFIRMATION"
        }

    return {
        "message": "Order confirmed",
        "confirmation_id": confirmation.id,
        "status": "READY_TO_PLACE"
    }


# 3. Additional confirmation above Rs.2000

@router.post("/confirm-extra")
def confirm_extra(
    data: ExtraConfirmationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    confirmation = get_confirmation(
        data.confirmation_id, user, db
    )

    validate_snapshot(confirmation, user, db)

    if not confirmation.cart_snapshot.get("approved"):

        raise HTTPException(
            status_code=400,
            detail="First confirmation is required"
        )

    if not confirmation.requires_second_approval:

        raise HTTPException(
            status_code=400,
            detail="Additional confirmation is not required"
        )

    if not data.approved:

        raise HTTPException(
            status_code=400,
            detail="Additional user approval is required"
        )

    confirmation.second_approved = True

    db.commit()

    return {
        "message": "Additional confirmation successful",
        "confirmation_id": confirmation.id,
        "status": "READY_TO_PLACE"
    }


# 4. Place order

@router.post("/place")
def place_order(
    data: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    confirmation = get_confirmation(
        data.confirmation_id, user, db
    )

    validate_snapshot(confirmation, user, db)

    snapshot = confirmation.cart_snapshot

    if not snapshot.get("approved"):

        raise HTTPException(
            status_code=400,
            detail="User confirmation is required"
        )

    if (
        confirmation.total > user.budget
        and not snapshot.get("budget_approved")
    ):

        raise HTTPException(
            status_code=400,
            detail="Budget approval is required"
        )

    if (
        confirmation.requires_second_approval
        and not confirmation.second_approved
    ):

        raise HTTPException(
            status_code=400,
            detail="Second confirmation is required"
        )

    cart_items = validate_entire_cart(user, db)

    summary = cart_summary(user, db)

    # Atomically consume the confirmation ID

    updated = db.query(Confirmation).filter(
        Confirmation.id == confirmation.id,
        Confirmation.user_id == user.id,
        Confirmation.used == False,
        Confirmation.expires_at > time.time()
    ).update(
        {"used": True},
        synchronize_session=False
    )

    if updated != 1:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Confirmation is no longer valid"
        )

    order_id = "ORD-" + uuid.uuid4().hex[:12].upper()

    restaurant_id = summary["items"][0]["restaurant_id"]

    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=restaurant_id,
        total=summary["total"],
        address=user.address or user.city,
        status="PLACED",
        eta_minutes=summary["eta_minutes"],
        created_at=time.time()
    )

    db.add(order)
    db.flush()

    for item in cart_items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        order_item = OrderItem(
            order_id=order_id,
            dish_id=dish.id,
            dish_name=dish.name,
            quantity=item.quantity,
            price=dish.price
        )

        db.add(order_item)

    # Clear user's cart after successful order

    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    invalidate_confirmations(user, db)

    db.commit()

    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "status": "PLACED",
        "total": summary["total"],
        "eta_minutes": summary["eta_minutes"],
        "delivery_address": order.address
    }


# Calculate simulated delivery status

def calculate_order_status(order):

    if order.status == "CANCELLED":
        return "CANCELLED"

    elapsed = time.time() - order.created_at

    if elapsed < 15:
        return "PLACED"

    elif elapsed < 30:
        return "ACCEPTED"

    elif elapsed < 60:
        return "PREPARING"

    elif elapsed < 90:
        return "OUT_FOR_DELIVERY"

    return "DELIVERED"


# Convert order into response

def order_response(order, db):

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": restaurant.name,
        "status": calculate_order_status(order),
        "total": order.total,
        "eta_minutes": order.eta_minutes,
        "delivery_address": order.address,
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.price,
                "subtotal": item.quantity * item.price
            }
            for item in items
        ]
    }


# 5. Order history

@router.get("")
def order_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    orders = db.query(Order).filter(
        Order.user_id == user.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return {
        "count": len(orders),
        "orders": [
            order_response(order, db)
            for order in orders
        ]
    }


# 6. Track order

@router.get("/{order_id}/track")
def track_order(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:

        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    order.status = calculate_order_status(order)

    db.commit()

    return order_response(order, db)


# 7. Cancel order

@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:

        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    current_status = calculate_order_status(order)

    if current_status not in ["PLACED", "ACCEPTED"]:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Cannot cancel order in "
                f"{current_status} status"
            )
        )

    order.status = "CANCELLED"

    db.commit()

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": "CANCELLED"
    }