from fastapi import HTTPException


# Check dietary preferences

def check_diet(user, dish):

    if user.diet == "veg":
        return dish.veg_type == "veg"

    elif user.diet == "jain":
        return (
            dish.veg_type == "veg"
            and dish.jain_friendly
        )

    elif user.diet == "eggetarian":
        return dish.veg_type in ["veg", "egg"]

    elif user.diet == "nonveg":
        return dish.veg_type in [
            "veg", "egg", "nonveg"
        ]

    return False


# Check allergens

def check_allergens(user, dish):

    user_allergens = set(user.allergens or [])
    dish_allergens = set(dish.allergens or [])

    return user_allergens.intersection(
        dish_allergens
    )


# Check whether a dish is safe

def is_safe_dish(user, dish):

    if not check_diet(user, dish):
        return False

    if check_allergens(user, dish):
        return False

    return True


# Validate a dish before adding to cart

def validate_dish(user, dish):

    if not check_diet(user, dish):

        raise HTTPException(
            status_code=400,
            detail=(
                f"{dish.name} does not match "
                f"your {user.diet} dietary preference"
            )
        )

    allergens = check_allergens(user, dish)

    if allergens:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Allergy restriction: {dish.name} "
                f"contains {', '.join(sorted(allergens))}"
            )
        )


# Validate restaurant availability

def validate_restaurant(restaurant):

    if not restaurant.is_open:

        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )


# Check whether additional confirmation is needed

def requires_extra_confirmation(total):

    return total > 2000