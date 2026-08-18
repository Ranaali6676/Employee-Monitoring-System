import os
from datetime import datetime, timedelta, timezone

import bcrypt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.admin import Admin


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ============================================================
# JWT SETTINGS
# ============================================================

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is not configured in .env"
    )


ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 60


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


# ============================================================
# LOGIN REQUEST
# ============================================================

class LoginRequest(BaseModel):

    email: str
    password: str


# ============================================================
# DATABASE DEPENDENCY
# ============================================================

def get_db():

    db = SessionLocal()

    try:

        yield db

    finally:

        db.close()


# ============================================================
# LOGIN
# ============================================================

@router.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # FIND ADMIN
    # --------------------------------------------------------

    admin = (
        db.query(Admin)
        .filter(
            Admin.email == data.email
        )
        .first()
    )


    # --------------------------------------------------------
    # ADMIN NOT FOUND
    # --------------------------------------------------------

    if not admin:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


    # --------------------------------------------------------
    # VERIFY PASSWORD
    # --------------------------------------------------------

    password_valid = bcrypt.checkpw(
        data.password.encode("utf-8"),
        admin.password_hash.encode("utf-8")
    )


    if not password_valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


    # --------------------------------------------------------
    # JWT EXPIRATION
    # --------------------------------------------------------

    expire = (
        datetime.now(timezone.utc)
        + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
    )


    # --------------------------------------------------------
    # CREATE JWT TOKEN
    # --------------------------------------------------------

    token = jwt.encode(
        {
            "sub": str(admin.id),
            "email": admin.email,
            "exp": expire
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )


    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return {

        "access_token": token,

        "token_type": "bearer",

        "admin": {

            "id": admin.id,

            "name": admin.name,

            "email": admin.email

        }

    }