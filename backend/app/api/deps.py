from collections.abc import Generator
from typing import Annotated
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.core.config import settings
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.services.item import ItemService
from app.services.image_storage import ImageStorage
from app.repositories.user import UserRepository
from app.repositories.reservation import ReservationRepository
from app.services.avis import AvisService
from app.services.reservation import ReservationService
from app.services.auth import AuthService
from app.services.profile import ProfileService
import jwt
from fastapi.security import OAuth2PasswordBearer
from app.core.security import decode_access_token
from app.models.user import User


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def get_image_storage() -> ImageStorage:
    return ImageStorage(settings.item_images_dir)


ImageStorageDep = Annotated[ImageStorage, Depends(get_image_storage)]


def get_item_service(db: DbSession, images: ImageStorageDep) -> ItemService:
    return ItemService(ItemRepository(db), UserRepository(db), images, db)


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]

def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(
        ReservationRepository(db), ItemRepository(db), UserRepository(db)
    )


ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]


def get_avis_service(db: DbSession) -> AvisService:
    return AvisService(AvisRepository(db), ReservationRepository(db))


AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(UserRepository(db))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_profile_service(db: DbSession) -> ProfileService:
    return ProfileService(UserRepository(db))


ProfileServiceDep = Annotated[ProfileService, Depends(get_profile_service)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise CREDENTIALS_EXCEPTION

    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]