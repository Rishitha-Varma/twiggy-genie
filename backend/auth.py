import os
import jwt

from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from pwdlib import PasswordHash

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.orm import Session

from database import get_db
from models import User


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

JWT_SECRET = os.getenv("JWT_SECRET")

ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24


if not JWT_SECRET:
    raise ValueError("JWT_SECRET not found in .env file")


password_hasher = PasswordHash.recommended()

security = HTTPBearer()


# Hash password

def hash_password(password):

    return password_hasher.hash(password)


# Verify password

def verify_password(password, hashed_password):

    return password_hasher.verify(
        password,
        hashed_password
    )


# Generate JWT token

def create_token(user_id):

    payload = {
        "sub": str(user_id),

        "iat": datetime.now(timezone.utc),

        "exp": datetime.now(timezone.utc)
        + timedelta(hours=TOKEN_EXPIRY_HOURS)
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=ALGORITHM
    )


# Decode JWT token

def decode_token(token):

    try:

        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]}
        )

        return payload["sub"]

    except jwt.ExpiredSignatureError:

        raise HTTPException(
            status_code=401,
            detail="Token has expired"
        )

    except jwt.InvalidTokenError:

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )


# Get authenticated user

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    token = credentials.credentials

    user_id = decode_token(token)

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:

        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user