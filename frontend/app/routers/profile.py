from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def _messages_validation(exc: ApiError) -> list[str]:
    if not isinstance(exc.detail, list):
        return ["Les informations fournies sont invalides."]

    messages = []
    for erreur in exc.detail:
        loc = erreur.get("loc", [])
        champ = loc[-1] if loc else ""
        message = erreur.get("msg", "")
        if message.startswith("Value error, "):
            message = message.removeprefix("Value error, ")
        if message.startswith("Le nouveau mot de passe doit être différent"):
            messages.append("Le nouveau mot de passe doit être différent de l'ancien.")
            continue
        if champ == "display_name":
            if "at least 2 characters" in message:
                message = "Le nom affiché doit contenir au moins 2 caractères."
            elif "at most 80 characters" in message:
                message = "Le nom affiché ne peut pas dépasser 80 caractères."
            else:
                message = "Le nom affiché est invalide."
        elif champ == "new_password":
            if "at least 12 characters" in message:
                message = "Le nouveau mot de passe doit contenir au moins 12 caractères."
            elif "at most 128 characters" in message:
                message = "Le nouveau mot de passe ne peut pas dépasser 128 caractères."
            elif message.startswith("Le nouveau mot de passe doit être différent"):
                message = "Le nouveau mot de passe doit être différent de l'ancien."
            else:
                message = "Le nouveau mot de passe est invalide."
        elif champ == "current_password":
            message = "L'ancien mot de passe est obligatoire."
        else:
            message = "Les informations fournies sont invalides."
        messages.append(message)
    return messages or ["Les informations fournies sont invalides."]


def _page_profil(
    request: Request,
    token: str | None,
    *,
    erreurs_nom: list[str] | None = None,
    erreurs_mot_de_passe: list[str] | None = None,
    nom_saisi: str | None = None,
    succes: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    utilisateur = api_client.get_me(token)
    return templates.TemplateResponse(
        request,
        "profil.html",
        {
            "utilisateur": utilisateur,
            "erreurs_nom": erreurs_nom or [],
            "erreurs_mot_de_passe": erreurs_mot_de_passe or [],
            "nom_saisi": nom_saisi,
            "succes": succes,
        },
        status_code=status_code,
    )


@router.get("/profil", response_class=HTMLResponse)
def page_profil(request: Request, token: Token) -> HTMLResponse:
    succes = request.query_params.get("succes")
    if succes not in ("nom", "mot_de_passe"):
        succes = None
    return _page_profil(request, token, succes=succes)


@router.post("/profil/nom")
def modifier_nom(
    request: Request,
    token: Token,
    display_name: Annotated[str, Form()],
) -> Response:
    try:
        api_client.update_display_name(token, display_name)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return _page_profil(
            request,
            token,
            erreurs_nom=_messages_validation(exc),
            nom_saisi=display_name,
            status_code=exc.status_code,
        )
    return RedirectResponse("/profil?succes=nom", status_code=303)


@router.post("/profil/mot-de-passe")
def modifier_mot_de_passe(
    request: Request,
    token: Token,
    current_password: Annotated[str, Form()],
    new_password: Annotated[str, Form()],
) -> Response:
    try:
        api_client.update_password(token, current_password, new_password)
    except ApiError as exc:
        if exc.status_code == 403:
            erreurs = ["L'ancien mot de passe est incorrect."]
        elif exc.status_code == 422:
            erreurs = _messages_validation(exc)
        else:
            raise
        return _page_profil(
            request,
            token,
            erreurs_mot_de_passe=erreurs,
            status_code=exc.status_code,
        )
    return RedirectResponse("/profil?succes=mot_de_passe", status_code=303)
