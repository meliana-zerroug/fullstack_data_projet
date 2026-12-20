import os
from typing import Any
from datetime import date

import httpx


class ApiError(Exception):
    """Erreur qui est renvoyée par le backend"""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        """Transforme le detail de l'erreur en liste de messages qui sont affichables."""
        if isinstance(self.detail, list):
            messages = []
            for erreur in self.detail:
                loc = erreur.get("loc", [])
                champ = loc[-1] if loc else ""
                messages.append(f"{champ} : {erreur.get('msg', 'valeur invalide')}")
            return messages
        return [str(self.detail)]


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _send(self, method: str, url: str, *, token: str | None = None, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None


    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._send("POST", "/auth/login", data={"username": email, "password": password})

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )


    def list_items(
        self,
        limit: int = 20,
        q: str | None = None,
        tarif_min: str | None = None,
        tarif_max: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if q is not None:
            params["q"] = q
        if tarif_min is not None:
            params["tarif_min"] = tarif_min
        if tarif_max is not None:
            params["tarif_max"] = tarif_max
        return self._send("GET", "/items", params=params)

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def get_reputation(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}/reputation")

    def create_item(
        self,
        token: str | None,
        data: dict[str, Any],
        image: tuple[str, bytes, str] | None = None,
    ) -> dict[str, Any]:
        files = {"image": image} if image is not None else None
        return self._send("POST", "/items", token=token, data=data, files=files)

    def get_me(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def update_display_name(self, token: str | None, display_name: str) -> dict[str, Any]:
        return self._send(
            "PATCH",
            "/auth/me",
            token=token,
            json={"display_name": display_name},
        )

    def update_password(
        self, token: str | None, current_password: str, new_password: str
    ) -> dict[str, Any]:
        return self._send(
            "PUT",
            "/auth/me/password",
            token=token,
            json={
                "current_password": current_password,
                "new_password": new_password,
            },
        )

    def update_item_image(
        self, token: str | None, item_id: int, image: tuple[str, bytes, str]
    ) -> dict[str, Any]:
        return self._send(
            "PUT",
            f"/items/{item_id}/image",
            token=token,
            files={"image": image},
        )

    def delete_item_image(self, token: str | None, item_id: int) -> None:
        self._send("DELETE", f"/items/{item_id}/image", token=token)

    # ---------- Réservations ----------

    def list_reservations(self, token: str | None, item_id: int) -> list[dict[str, Any]]:
        return self._send("GET", "/reservations", token=token, params={"item_id": item_id})

    def get_history(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/reservations/historique", token=token)

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={
                "item_id": item_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def cancel_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        return self._send(
            "PATCH", f"/reservations/{reservation_id}", token=token, json={"statut": "annulee"}
        )

    def finish_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        return self._send("POST", f"/reservations/{reservation_id}/terminer", token=token)

    def publish_review(
        self,
        token: str | None,
        reservation_id: int,
        note: int,
        commentaire: str | None = None,
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )




api_client = ApiClient(base_url=os.environ["API_BASE_URL"])