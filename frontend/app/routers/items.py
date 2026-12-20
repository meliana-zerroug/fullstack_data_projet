from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates
from app.auth import Token

router = APIRouter()
MAX_IMAGE_BYTES = 5 * 1024 * 1024


@router.get("/items", response_class=HTMLResponse)
def list_items_page(
    request: Request,
    q: str | None = None,
    tarif_min: str | None = None,
    tarif_max: str | None = None,
) -> HTMLResponse:
    saisie = {"q": q, "tarif_min": tarif_min, "tarif_max": tarif_max}
    criteres = {
        nom: valeur.strip() if valeur is not None else None
        for nom, valeur in saisie.items()
    }
    criteres = {nom: valeur or None for nom, valeur in criteres.items()}

    try:
        items = api_client.list_items(**criteres)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        if isinstance(exc.detail, list):
            messages_tarif = {
                "tarif_min": (
                    "Le tarif minimum doit être un nombre supérieur ou égal à zéro, "
                    "avec au plus deux décimales."
                ),
                "tarif_max": (
                    "Le tarif maximum doit être un nombre supérieur ou égal à zéro, "
                    "avec au plus deux décimales."
                ),
            }
            erreurs = []
            messages_bruts = exc.messages()
            champs_traduits: set[str] = set()
            for index, erreur in enumerate(exc.detail):
                loc = erreur.get("loc", [])
                champ = loc[-1] if loc else None
                if champ in messages_tarif:
                    if champ not in champs_traduits:
                        erreurs.append(messages_tarif[champ])
                        champs_traduits.add(champ)
                else:
                    erreurs.append(messages_bruts[index])
        else:
            erreurs = exc.messages()
        return templates.TemplateResponse(
            request,
            "items/list.html",
            {
                "items": [],
                **saisie,
                "erreurs": erreurs,
            },
            status_code=422,
        )

    return templates.TemplateResponse(
        request,
        "items/list.html",
        {"items": items, **saisie, "filtre_actif": any(criteres.values())},
    )


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {})


@router.post("/items")
async def create_item_submit(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str | None, Form()] = None,
    disponible: Annotated[bool, Form()] = False,
    image: Annotated[UploadFile | None, File()] = None,
) -> Response:
    data = {
        "titre": titre,
        "description": description or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    image_upload = await _image_upload(image)
    try:
        item = api_client.create_item(token, data, image_upload)
    except ApiError as exc:
        if exc.status_code not in (413, 422, 503):
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "saisie": data},
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


async def _image_upload(
    image: UploadFile | None,
) -> tuple[str, bytes, str] | None:
    if image is None or not image.filename:
        return None
    content = await image.read(MAX_IMAGE_BYTES + 1)
    return (
        image.filename,
        content,
        image.content_type or "application/octet-stream",
    )


def _item_detail_context(
    item_id: int, token: str | None, erreurs: list[str] | None = None
) -> dict:
    item = api_client.get_item(item_id)
    reputation = api_client.get_reputation(item_id)
    reservations = api_client.list_reservations(token, item_id) if token else None
    utilisateur = api_client.get_me(token) if token else None
    return {
        "item": item,
        "reputation": reputation,
        "reservations": reservations,
        "est_proprietaire": utilisateur is not None
        and utilisateur["id"] == item["owner_id"],
        "erreurs": erreurs,
    }


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        _item_detail_context(item_id, token),
    )


@router.post("/items/{item_id}/image")
async def update_item_image_submit(
    request: Request,
    item_id: int,
    token: Token,
    image: Annotated[UploadFile, File()],
) -> Response:
    image_upload = await _image_upload(image)
    if image_upload is None:
        raise ApiError(422, "Sélectionnez une image à téléverser.")

    try:
        api_client.update_item_image(token, item_id, image_upload)
    except ApiError as exc:
        if exc.status_code not in (413, 422, 503):
            raise
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            _item_detail_context(item_id, token, erreurs=exc.messages()),
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/items/{item_id}/image/remove")
def delete_item_image_submit(
    request: Request, item_id: int, token: Token
) -> Response:
    try:
        api_client.delete_item_image(token, item_id)
    except ApiError as exc:
        if exc.status_code != 503:
            raise
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            _item_detail_context(item_id, token, erreurs=exc.messages()),
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)