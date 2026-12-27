
import hashlib
import json
import secrets

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    User,
    Dish,
    Restaurant,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)
from ..schemas import AddCartItem, PlaceOrderRequest
from ..auth import get_current_user
from ..guardrails import validate_dish_for_user


router = APIRouter(prefix="/api", tags=["Commerce"])


ORDER_STATES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]


# ------------------------------------------------
# HELPER 1: Get all cart items belonging to a user
# ------------------------------------------------

def get_cart_rows(db: Session, user_id: int):

    query = (
        select(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(CartItem.user_id == user_id)
        .order_by(CartItem.id)
    )

    return db.execute(query).all()


# ------------------------------------------------
# HELPER 2: Calculate cart fingerprint
# ------------------------------------------------

def get_cart_fingerprint(rows):

    cart_data = []

    for item, dish, restaurant in rows:

        cart_data.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "price": dish.price,
            "restaurant_id": restaurant.id,
        })

    cart_json = json.dumps(
        cart_data,
        sort_keys=True
    )

    return hashlib.sha256(
        cart_json.encode()
    ).hexdigest()


# ------------------------------------------------
# HELPER 3: Convert database cart into API response
# ------------------------------------------------

def format_cart(rows):

    items = []
    total = 0

    for item, dish, restaurant in rows:

        subtotal = dish.price * item.quantity

        total += subtotal

        items.append({
            "cart_item_id": item.id,
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal,
            "allergens": dish.allergens,
            "veg_type": dish.veg_type,
        })

    return {
        "items": items,
        "total": total,
        "item_count": sum(
            item["quantity"] for item in items
        ),
    }


# ------------------------------------------------
# HELPER 4: Validate the complete cart
# ------------------------------------------------

def validate_cart(rows, user):

    if not rows:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty."
        )

    for item, dish, restaurant in rows:

        validate_dish_for_user(user, dish)

        if not restaurant.is_open:
            raise HTTPException(
                status_code=409,
                detail="Restaurant is closed."
            )


# ------------------------------------------------
# API 1: ADD TO CART
# ------------------------------------------------

@router.post("/cart/items")
def add_to_cart(
    payload: AddCartItem,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    dish = db.get(Dish, payload.dish_id)

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found."
        )

    restaurant = db.get(
        Restaurant,
        dish.restaurant_id
    )

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="Restaurant is closed."
        )

    # Safety validation
    validate_dish_for_user(user, dish)

    rows = get_cart_rows(db, user.id)

    # Keep one restaurant per cart
    if rows and any(
        existing_dish.restaurant_id != dish.restaurant_id
        for _, existing_dish, _ in rows
    ):
        raise HTTPException(
            status_code=409,
            detail="Clear your cart before switching restaurants."
        )

    # Check whether dish already exists
    existing_item = db.scalar(
        select(CartItem).where(
            CartItem.user_id == user.id,
            CartItem.dish_id == dish.id
        )
    )

    if existing_item:

        existing_item.quantity += payload.quantity

    else:

        new_item = CartItem(
            user_id=user.id,
            dish_id=dish.id,
            quantity=payload.quantity
        )

        db.add(new_item)

    db.commit()

    return format_cart(
        get_cart_rows(db, user.id)
    )


# ------------------------------------------------
# API 2: VIEW CART
# ------------------------------------------------

@router.get("/cart")
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    rows = get_cart_rows(db, user.id)

    for item, dish, restaurant in rows:

        validate_dish_for_user(user, dish)

        if not restaurant.is_open:
            raise HTTPException(
                status_code=409,
                detail="Restaurant is closed."
            )

    return format_cart(rows)


# ------------------------------------------------
# API 3: CLEAR CART
# ------------------------------------------------

@router.delete("/cart")
def clear_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    db.commit()

    return {
        "message": "Cart cleared successfully."
    }


# ------------------------------------------------
# API 4: PREVIEW ORDER
# ------------------------------------------------

@router.post("/orders/preview")
def preview_order(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    rows = get_cart_rows(db, user.id)

    validate_cart(rows, user)

    cart = format_cart(rows)

    # Maximum order amount
    if cart["total"] > 2000:
        raise HTTPException(
            status_code=409,
            detail="Order exceeds ₹2,000."
        )

    # Generate secure random confirmation ID
    confirmation_id = secrets.token_urlsafe(32)

    confirmation = OrderConfirmation(
        user_id=user.id,
        confirmation_id=confirmation_id,
        cart_fingerprint=get_cart_fingerprint(rows),
        expires_at=datetime.utcnow() + timedelta(minutes=5),
        used=False,
    )

    db.add(confirmation)
    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 300,
        "cart": cart,
        "message": "Review your cart before confirming."
    }


# ------------------------------------------------
# API 5: PLACE ORDER
# ------------------------------------------------

@router.post("/orders")
def place_order(
    payload: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    # Find confirmation for this particular user
    confirmation = db.scalar(
        select(OrderConfirmation).where(
            OrderConfirmation.confirmation_id
            == payload.confirmation_id,
            OrderConfirmation.user_id == user.id
        )
    )

    # Validate confirmation
    if (
        confirmation is None
        or confirmation.used
        or confirmation.expires_at < datetime.utcnow()
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired confirmation ID."
        )

    rows = get_cart_rows(db, user.id)

    validate_cart(rows, user)

    # Ensure cart has not changed
    if (
        get_cart_fingerprint(rows)
        != confirmation.cart_fingerprint
    ):

        raise HTTPException(
            status_code=409,
            detail="Cart changed. Preview your order again."
        )

    cart = format_cart(rows)

    if cart["total"] > 2000:
        raise HTTPException(
            status_code=409,
            detail="Order exceeds ₹2,000."
        )

    # Get delivery address
    address = payload.delivery_address or user.address

    if not address:
        raise HTTPException(
            status_code=400,
            detail="Delivery address is required."
        )

    # Create order
    order = Order(
        user_id=user.id,
        restaurant_id=rows[0][1].restaurant_id,
        total=cart["total"],
        delivery_address=address,
        status="PLACED",
    )

    db.add(order)
    db.flush()

    # Save individual food items
    for item, dish, restaurant in rows:

        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=item.quantity,
                unit_price=dish.price,
            )
        )

    # Confirmation can only be used once
    confirmation.used = True

    # Empty the user's cart
    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "message": "Order placed successfully."
    }


# ------------------------------------------------
# API 6: TRACK ORDER
# ------------------------------------------------

@router.get("/orders/{order_id}")
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    items = db.scalars(
        select(OrderItem).where(
            OrderItem.order_id == order.id
        )
    ).all()

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "delivery_address": order.delivery_address,
        "items": [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
            }
            for item in items
        ]
    }


# ------------------------------------------------
# API 7: SIMULATE ORDER STATUS
# ------------------------------------------------

@router.post("/orders/{order_id}/simulate-step")
def simulate_order_step(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order.status not in ORDER_STATES:
        raise HTTPException(
            status_code=409,
            detail="Order cannot be advanced."
        )

    current_index = ORDER_STATES.index(order.status)

    if current_index < len(ORDER_STATES) - 1:

        order.status = ORDER_STATES[current_index + 1]

    db.commit()

    return {
        "order_id": order.id,
        "status": order.status
    }


# ------------------------------------------------
# API 8: CANCEL ORDER
# ------------------------------------------------


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    # Handle repeated cancellation safely
    if order.status == "CANCELLED":
        return {
            "order_id": order.id,
            "status": "CANCELLED",
            "message": "This order is already cancelled."
        }

    # Only allow cancellation before preparation starts
    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=409,
            detail=f"Order cannot be cancelled now. Current status: {order.status}."
        )

    order.status = "CANCELLED"
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order cancelled successfully."
    }

