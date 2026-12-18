from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.ratelimit import RateLimiter
from app.core.security import create_access_token
from app.models import User
from app.schemas.io import LoginIn, RegisterIn, TokenOut, UserOut
from app.services.auth import authenticate, register_user

router = APIRouter(prefix="/auth", tags=["auth"])

limiter = RateLimiter()


def throttle(request: Request, scope: str, identity: str = "") -> None:
    host = request.client.host if request.client else "unknown"
    limiter.check(
        f"{scope}:{host}:{identity.strip().lower()}",
        get_settings().auth_rate_limit,
        "Too many attempts. Wait a minute and try again.",
    )


def _token(user: User) -> TokenOut:
    return TokenOut(
        token=create_access_token(user.id, get_settings()),
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=TokenOut, status_code=201)
def register(
    payload: RegisterIn, request: Request, db: Session = Depends(get_db)
) -> TokenOut:
    throttle(request, "register")
    user = register_user(
        db,
        name=payload.name,
        email=payload.email,
        password=payload.password,
        settings=get_settings(),
    )
    return _token(user)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    throttle(request, "login", payload.email)
    user = authenticate(db, email=payload.email, password=payload.password)
    return _token(user)


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(current_user)]) -> User:
    return user
