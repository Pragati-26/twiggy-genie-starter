
from fastapi import HTTPException
from .models import User, Dish


def validate_dish_for_user(user: User, dish: Dish):

    # 1. Vegetarian restriction
    if user.diet in ["veg", "jain"]:
        if dish.veg_type != "veg":
            raise HTTPException(
                status_code=400,
                detail="This dish is not vegetarian."
            )

    # 2. Jain restriction
    if user.diet == "jain":
        if not dish.jain_friendly:
            raise HTTPException(
                status_code=400,
                detail="This dish is not Jain-friendly."
            )

    # 3. Eggetarian restriction
    if user.diet == "eggetarian":
        if dish.veg_type == "nonveg":
            raise HTTPException(
                status_code=400,
                detail="Non-vegetarian food is not allowed."
            )

    # 4. Allergen restriction
    user_allergens = {
        str(a).strip().lower()
        for a in (user.allergens or [])
    }

    dish_allergens = {
        str(a).strip().lower()
        for a in (dish.allergens or [])
    }

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail=f"Allergen detected: {', '.join(conflicts)}"
        )
