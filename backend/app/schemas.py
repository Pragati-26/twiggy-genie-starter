from pydantic import BaseModel, Field
from typing import Literal

class EvalTokenProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = 500

class TokenResponse(BaseModel):
    token: str


class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    rating: float
    is_open: bool
    veg_available: bool = False

    distance_km: float | None = None
    prep_minutes: int | None = None
    travel_minutes: int | None = None
    delivery_eta_minutes: int | None = None

    class Config:
        from_attributes = True

class DishOut(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float

    class Config:
        from_attributes = True


class AddCartItem(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    delivery_address: str | None = None

class UserLocationUpdate(BaseModel):
    address: str = Field(min_length=3, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None
    allergens: list[str] | None = None
    city: str | None = Field(default=None, min_length=2, max_length=80)
    budget: int | None = Field(default=None, ge=1, le=2000)