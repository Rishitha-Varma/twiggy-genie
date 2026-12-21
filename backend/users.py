import uuid

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User

from schemas import (
    SignupRequest,
    LoginRequest,
    EvalTokenRequest,
    ProfileUpdate
)

from auth import (
    hash_password,
    verify_password,
    create_token,
    get_current_user
)


router = APIRouter(prefix="/api", tags=["Users"])


# Convert user into safe response

def user_response(user):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "city": user.city,
        "address": user.address,
        "lat": user.lat,
        "lng": user.lng,
        "diet": user.diet,
        "allergens": user.allergens,
        "budget": user.budget
    }


# Signup

@router.post("/signup", status_code=201)
def signup(
    data: SignupRequest,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()

    if "@" not in email:

        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        id=str(uuid.uuid4()),
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        city=data.city,
        address=data.address,
        lat=data.lat,
        lng=data.lng,
        diet=data.diet,
        allergens=data.allergens,
        budget=data.budget
    )

    db.add(user)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    db.refresh(user)

    return {
        "message": "User registered successfully",
        "token": create_token(user.id),
        "user": user_response(user)
    }


# Login

@router.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == data.email.strip().lower()
    ).first()

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "message": "Login successful",
        "token": create_token(user.id),
        "user": user_response(user)
    }


# Get user profile

@router.get("/profile")
def profile(
    user: User = Depends(get_current_user)
):

    return user_response(user)


# Update user profile

@router.put("/profile")
def update_profile(
    data: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    updates = data.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    for key, value in updates.items():

        setattr(user, key, value)

    db.commit()
    db.refresh(user)

    return {
        "message": "Profile updated successfully",
        "user": user_response(user)
    }


# Mandatory evaluation token endpoint

@router.post("/eval/token")
def evaluation_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db)
):

    user_id = str(uuid.uuid4())

    user = User(
        id=user_id,
        name="Evaluation User",
        email=f"eval_{user_id}@twiggy.invalid",
        password_hash=hash_password(str(uuid.uuid4())),
        city=data.city,
        address="",
        diet=data.diet,
        allergens=data.allergens,
        budget=data.budget
    )

    db.add(user)
    db.commit()

    return {
        "token": create_token(user_id)
    }