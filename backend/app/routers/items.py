from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Path, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.api.deps import CurrentUser, ItemServiceDep
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate
from app.services.image_storage import MAX_IMAGE_BYTES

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
async def create_item(
    request: Request,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[str, Form()],
    current_user: CurrentUser,
    service: ItemServiceDep,
    description: Annotated[str | None, Form()] = None,
    disponible: Annotated[bool, Form()] = True,
    image: Annotated[UploadFile | None, File()] = None,
) -> Item:
    form = await request.form()
    champs_autorises = {"titre", "tarif_jour", "description", "disponible", "image"}
    champs_inconnus = set(form.keys()) - champs_autorises
    if champs_inconnus:
        raise HTTPException(
            status_code=422,
            detail=f"Champs supplémentaires interdits : {', '.join(sorted(champs_inconnus))}",
        )

    try:
        payload = ItemCreate(
            titre=titre,
            tarif_jour=tarif_jour,
            description=description,
            disponible=disponible,
        )
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc
    contenu_image = (
        await image.read(MAX_IMAGE_BYTES + 1) if image is not None else None
    )
    return service.creer(
        payload, owner_id=current_user.id, contenu_image=contenu_image
    )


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


@router.put("/{item_id}/image", response_model=ItemRead)
async def upload_item_image(
    current_user: CurrentUser,
    service: ItemServiceDep,
    image: Annotated[UploadFile, File()],
    item_id: int = Path(ge=1),
) -> Item:
    contenu_image = await image.read(MAX_IMAGE_BYTES + 1)
    return service.ajouter_ou_remplacer_image(
        item_id, contenu_image, current_user_id=current_user.id
    )


@router.delete("/{item_id}/image", status_code=204, response_class=Response)
def delete_item_image(
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> None:
    service.retirer_image(item_id, current_user_id=current_user.id)