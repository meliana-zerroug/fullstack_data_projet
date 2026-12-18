from decimal import Decimal

from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, ItemServiceDep
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=list[ItemRead])
def list_items(
    service: ItemServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
    tarif_min: Decimal | None = Query(
        default=None, ge=0, max_digits=10, decimal_places=2
    ),
    tarif_max: Decimal | None = Query(
        default=None, ge=0, max_digits=10, decimal_places=2
    ),
) -> list[Item]:
    return service.lister(
        skip=skip,
        limit=limit,
        q=q,
        disponible=disponible,
        tarif_min=tarif_min,
        tarif_max=tarif_max,
    )


@router.get("/{item_id}", response_model=ItemRead)
def get_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> Item:
    return service.obtenir(item_id)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep) -> Item:
    return service.creer(payload, owner_id=current_user.id)


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemUpdate,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> Item:
    return service.modifier(item_id, payload, current_user_id=current_user.id)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(current_user: CurrentUser, service: ItemServiceDep, item_id: int = Path(ge=1)) -> None:
    service.supprimer(item_id, current_user_id=current_user.id)