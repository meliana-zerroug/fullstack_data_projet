from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates
from app.auth import Token

router = APIRouter()


def _render_action_error(
    request: Request,
    item_id: int,
    token: str | None,
    exc: ApiError,
    saisie_avis: dict[str, object] | None = None,
) -> Response:
    messages = {
        403: "Vous n’êtes pas autorisé à effectuer cette action.",
        409: "Cette action n’est pas possible pour l’état actuel de la réservation.",
        422: "Les données fournies sont invalides.",
    }
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(token, item_id)
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "erreurs": [messages[exc.status_code], *exc.messages()],
            "saisie_avis": saisie_avis,
        },
        status_code=exc.status_code,
    )


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
    token: Token,
) -> Response:
    try:
        api_client.create_reservation(token,item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise  
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token,item_id)
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreurs": exc.messages(),
                "saisie": {"date_debut": date_debut, "date_fin": date_fin},
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


@router.post("/reservations/{reservation_id}")
def changer_statut(
    reservation_id: int,
    item_id: Annotated[int, Form()],
    statut: Annotated[str, Form()],
    token: Token,
) -> Response:
    try:
        api_client.cancel_reservation(token,reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return RedirectResponse(f"/items/{item_id}?annulation=deja", status_code=303)
    return RedirectResponse(f"/items/{item_id}?annulation=ok", status_code=303)


@router.post("/reservations/{reservation_id}/terminer")
def terminer_reservation(
    request: Request,
    reservation_id: int,
    item_id: Annotated[int, Form()],
    token: Token,
) -> Response:
    try:
        api_client.finish_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code not in (403, 409, 422):
            raise
        return _render_action_error(request, item_id, token, exc)
    return RedirectResponse(f"/items/{item_id}?cloture=ok", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def publier_avis(
    request: Request,
    reservation_id: int,
    item_id: Annotated[int, Form()],
    note: Annotated[int, Form()],
    token: Token,
    commentaire: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        api_client.publish_review(token, reservation_id, note, commentaire or None)
    except ApiError as exc:
        if exc.status_code not in (403, 409, 422):
            raise
        return _render_action_error(
            request,
            item_id,
            token,
            exc,
            {
                "reservation_id": reservation_id,
                "note": note,
                "commentaire": commentaire,
            },
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)


@router.get("/historique")
def historique_page(request: Request, token: Token) -> Response:
    if not token:
        return RedirectResponse("/connexion?suivant=/historique", status_code=303)

    historique = api_client.get_history(token)
    return templates.TemplateResponse(
        request, "reservations/historique.html", {"historique": historique}
    )