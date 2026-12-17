from fastapi import APIRouter, Path

from app.api.deps import AvisServiceDep, CurrentUser
from app.models.avis import Avis
from app.schemas.avis import AvisCreate, AvisRead, ReputationRead

router = APIRouter()
reservations_router = APIRouter(prefix="/reservations", tags=["avis"])


@reservations_router.post(
    "/{reservation_id}/avis", response_model=AvisRead, status_code=201
)
def publish_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: int = Path(ge=1),
) -> Avis:
    return service.publier(
        reservation_id, current_user_id=current_user.id, data=payload
    )


router.include_router(reservations_router)


@router.get(
    "/items/{item_id}/reputation",
    response_model=ReputationRead,
    tags=["items"],
)
def get_reputation(
    service: AvisServiceDep,
    item_id: int = Path(ge=1),
) -> ReputationRead:
    return service.reputation(item_id)
