from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import User, Restaurant, Dish
from .schemas import (
    EvalTokenProfile,
    TokenResponse,
    RestaurantOut,
    DishOut,
    UserLocationUpdate,
    UserProfileUpdate,
)
from .auth import create_access_token, get_current_user
from .routers.commerce import router as commerce_router
from .routers.auth import router as auth_router
import math
from sqlalchemy import select, func, inspect, text
from fastapi.middleware.cors import CORSMiddleware
import os
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371  # Earth's radius in kilometers

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    # Safely add new columns to existing databases
    with engine.begin() as connection:
        columns = {
            column["name"]
            for column in inspect(connection).get_columns("users")
        }

        if "name" not in columns:
            connection.execute(
                text("ALTER TABLE users ADD COLUMN name VARCHAR(120)")
            )

    yield

app = FastAPI(title="Twiggy Genie Commerce API", version="0.1.0", lifespan=lifespan)
app.include_router(commerce_router)
app.include_router(auth_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/eval/token", response_model=TokenResponse)
def create_eval_token(profile: EvalTokenProfile, db: Session = Depends(get_db)):
    # This endpoint intentionally creates a fresh isolated user for each evaluation call.
    user = User(
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id)}

@app.get("/api/me")
def me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
        "address": user.address,
        "latitude": user.latitude,
        "longitude": user.longitude,
        "name": user.name,
        "email": user.email,
    }

@app.patch("/api/me/profile")
def update_user_profile(
    profile: UserProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    updates = profile.model_dump(exclude_unset=True, exclude_none=True)

    if "name" in updates:
        updates["name"] = updates["name"].strip()

    if "city" in updates:
        updates["city"] = updates["city"].strip()

    if "allergens" in updates:
        updates["allergens"] = [
            item.strip().lower()
            for item in updates["allergens"]
            if item.strip()
        ]

    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return {
        "message": "Profile updated successfully",
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
    }

@app.patch("/api/me/location")
def update_user_location(
    location: UserLocationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    user.address = location.address
    user.latitude = location.latitude
    user.longitude = location.longitude

    db.commit()
    db.refresh(user)

    return {
        "message": "Delivery location updated successfully.",
        "address": user.address,
        "latitude": user.latitude,
        "longitude": user.longitude,
    }



@app.get("/api/restaurants", response_model=list[RestaurantOut])
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    open_only: bool = True,
    veg_only: bool = False,
    max_price: int | None = Query(default=None, ge=0),
    max_distance_km: float = Query(default=15, gt=0, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.latitude is None or user.longitude is None:
        raise HTTPException(
            status_code=400,
            detail="Delivery location is not set. Please update your delivery location first."
        )

    stmt = select(Restaurant)

    # Use requested city if provided; otherwise use user's city
    search_city = city if city else user.city

    if search_city:
        stmt = stmt.where(
            Restaurant.city.ilike(f"%{search_city}%")
        )

    if cuisine:
        stmt = stmt.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        stmt = stmt.where(
            Restaurant.rating >= min_rating
        )

    if open_only:
        stmt = stmt.where(
            Restaurant.is_open.is_(True)
        )

    # Vegetarian filter
    if veg_only:
        stmt = stmt.where(
            select(Dish.id)
            .where(
                Dish.restaurant_id == Restaurant.id,
                Dish.veg_type == "veg"
            )
            .exists()
        )

    # Maximum dish price filter
    if max_price is not None:
        stmt = stmt.where(
            select(Dish.id)
            .where(
                Dish.restaurant_id == Restaurant.id,
                Dish.price <= max_price
            )
            .exists()
        )

    restaurants = db.scalars(
        stmt.order_by(Restaurant.rating.desc())
    ).all()

    results = []

    for restaurant in restaurants:

        # Check whether vegetarian dishes are available
        veg_available = db.scalar(
            select(Dish.id)
            .where(
                Dish.restaurant_id == restaurant.id,
                Dish.veg_type == "veg"
            )
            .limit(1)
        ) is not None

        # Calculate average food preparation time
        average_prep = db.scalar(
            select(func.avg(Dish.prep_minutes))
            .where(Dish.restaurant_id == restaurant.id)
        )

        prep_minutes = (
            math.ceil(average_prep)
            if average_prep is not None
            else None
        )

        # Calculate distance and delivery travel time
        distance_km = calculate_distance(
            user.latitude,
            user.longitude,
            restaurant.lat,
            restaurant.lng
        )

        # Apply delivery radius only for the user's own city
        if (
            not city
            or city.strip().lower() == (user.city or "").strip().lower()
        ):
            if distance_km > max_distance_km:
                continue

        # Approximate road distance using a 1.3 detour factor
        road_distance = distance_km * 1.3

        # Assumed average delivery speed: 25 km/hour
        travel_minutes = max(
            1,
            math.ceil((road_distance / 25) * 60)
        )

        delivery_eta_minutes = (
            prep_minutes + travel_minutes
            if prep_minutes is not None
            else None
        )

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": restaurant.description,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "veg_available": veg_available,
            "distance_km": round(distance_km, 2),
            "prep_minutes": prep_minutes,
            "travel_minutes": travel_minutes,
            "delivery_eta_minutes": delivery_eta_minutes
        })

    return results

@app.get("/api/restaurants/{restaurant_id}/menu", response_model=list[DishOut])
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    stmt = select(Dish).where(Dish.restaurant_id == restaurant_id)
    return list(db.scalars(stmt.order_by(Dish.id)).all())
