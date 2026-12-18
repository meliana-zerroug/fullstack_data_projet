from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, ReservationServiceDep, get_current_user
from app.models.reservation import Reservation
from app.schemas.reservation import (
    HistoriqueRead,
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)

router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> Reservation:
    return service.creer(payload, borrower_id=current_user.id)


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    return service.lister(item_id=item_id, skip=skip, limit=limit)


@router.get("/historique", response_model=HistoriqueRead)
def get_reservation_history(
    current_user: CurrentUser, service: ReservationServiceDep
) -> HistoriqueRead:
    return service.obtenir_historique(current_user.id)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(
    service: ReservationServiceDep, reservation_id: int = Path(ge=1)
) -> Reservation:
    return service.obtenir(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    return service.annuler(reservation_id, current_user_id=current_user.id)


@router.post("/{reservation_id}/terminer", response_model=ReservationRead)
def finish_reservation(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    return service.terminer(reservation_id, current_user_id=current_user.id)