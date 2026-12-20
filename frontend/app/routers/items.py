from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates
from app.auth import Token

router = APIRouter()


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request, q: str | None = None) -> HTMLResponse:
    saisie = q.strip() if q is not None else None
    critere = saisie or None
    items = api_client.list_items(q=critere)
    return templates.TemplateResponse(
        request,
        "items/list.html",
        {"items": items, "q": saisie, "recherche_active": bool(critere)},
    )


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {})


@router.post("/items")
def create_item_submit(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str | None, Form()] = None,
    disponible: Annotated[bool, Form()] = False,
) -> Response:
    data = {
        "titre": titre,
        "description": description or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    try:
        item = api_client.create_item(token, data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise  
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "saisie": data},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    item = api_client.get_item(item_id)
    reputation = api_client.get_reputation(item_id)
    reservations = api_client.list_reservations(token, item_id) if token else None
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {"item": item, "reputation": reputation, "reservations": reservations},
    )