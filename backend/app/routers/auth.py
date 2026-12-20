from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AuthServiceDep, CurrentUser, ProfileServiceDep
from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.user import (
    Token,
    UserCreate,
    UserDisplayNameUpdate,
    UserPasswordUpdate,
    UserRead,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
def register(payload: UserCreate, service: AuthServiceDep) -> User:
    return service.register(payload)


@router.post("/login", response_model=Token)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: AuthServiceDep,
) -> Token:
    user = service.authenticate(form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(
        access_token=create_access_token(user.id),
        token_type="bearer",
        expires_in=settings.jwt_expire_minutes * 60,
    )

@router.get("/me", response_model=UserRead)
def me(current_user: CurrentUser) -> User:
    return current_user


@router.patch("/me", response_model=UserRead)
def modifier_nom(
    payload: UserDisplayNameUpdate,
    service: ProfileServiceDep,
    current_user: CurrentUser,
) -> User:
    return service.modifier_nom(current_user, payload)


@router.put("/me/password", response_model=UserRead)
def changer_mot_de_passe(
    payload: UserPasswordUpdate,
    service: ProfileServiceDep,
    current_user: CurrentUser,
) -> User:
    return service.changer_mot_de_passe(current_user, payload)