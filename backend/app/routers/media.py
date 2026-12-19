from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.deps import DbSession, ImageStorageDep
from app.repositories.item import ItemRepository

router = APIRouter(prefix="/media", tags=["media"])
_PLACEHOLDER_PATH = Path(__file__).parent.parent / "static" / "item-placeholder.svg"


def _placeholder() -> Response:
    return Response(
        content=_PLACEHOLDER_PATH.read_bytes(),
        media_type="image/svg+xml",
    )


@router.get("/{image_key}", include_in_schema=False)
def get_item_image(
    image_key: str,
    db: DbSession,
    storage: ImageStorageDep,
) -> Response:
    if image_key == "placeholder":
        return _placeholder()

    item = ItemRepository(db).get_by_image_key(image_key)
    if item is None:
        return _placeholder()

    try:
        content = storage.lire(image_key)
    except FileNotFoundError:
        return _placeholder()

    return Response(
        content=content,
        media_type=storage.content_type(image_key),
    )
