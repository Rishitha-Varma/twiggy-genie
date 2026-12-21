from pydantic import BaseModel, Field
from typing import Literal, Optional


DietType = Literal[
    "veg",
    "jain",
    "eggetarian",
    "nonveg"
]

AllergenType = Literal[
    "dairy",
    "egg",
    "gluten",
    "peanut",
    "shellfish",
    "soy",
    "tree_nut"
]


# Signup request

class SignupRequest(BaseModel):

    name: str = Field(min_length=1)
    email: str
    password: str = Field(min_length=6)

    city: str
    address: str = ""

    lat: Optional[float] = Field(
        default=None, ge=-90, le=90
    )

    lng: Optional[float] = Field(
        default=None, ge=-180, le=180
    )

    diet: DietType = "veg"

    allergens: list[AllergenType] = Field(
        default_factory=list
    )

    budget: int = Field(default=500, gt=0)


# Login request

class LoginRequest(BaseModel):

    email: str
    password: str


# Evaluation token request

class EvalTokenRequest(BaseModel):

    diet: DietType

    allergens: list[AllergenType] = Field(
        default_factory=list
    )

    city: str
    budget: int = Field(default=500, gt=0)


# Profile update request

class ProfileUpdate(BaseModel):

    name: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None

    lat: Optional[float] = Field(
        default=None, ge=-90, le=90
    )

    lng: Optional[float] = Field(
        default=None, ge=-180, le=180
    )

    diet: Optional[DietType] = None
    allergens: Optional[list[AllergenType]] = None

    budget: Optional[int] = Field(
        default=None, gt=0
    )
    # Add dish to cart

class AddCartRequest(BaseModel):

    dish_id: str

    quantity: int = Field(
        default=1, ge=1, le=100
    )


# Update cart quantity

class UpdateCartRequest(BaseModel):

    quantity: int = Field(
        ge=0, le=100
    )
    # Order confirmation request

class ConfirmOrderRequest(BaseModel):

    confirmation_id: str

    approved: bool = False

    approve_over_budget: bool = False


# Additional confirmation request

class ExtraConfirmationRequest(BaseModel):

    confirmation_id: str

    approved: bool = False


# Place order request

class PlaceOrderRequest(BaseModel):

    confirmation_id: str