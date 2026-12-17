from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AccesRefuse, ConflitReservation, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate, ReputationRead


def _est_doublon_reservation(exc: IntegrityError) -> bool:
    original = exc.orig
    diagnostic = getattr(original, "diag", None)
    if getattr(diagnostic, "constraint_name", None) == "uq_avis_reservation_id":
        return True
    return False 


class AvisService:
    def __init__(
        self, avis: AvisRepository, reservations: ReservationRepository
    ) -> None:
        self.avis = avis
        self.reservations = reservations

    def publier(
        self, reservation_id: int, current_user_id: int, data: AvisCreate
    ) -> Avis:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if reservation.borrower_id != current_user_id:
            raise AccesRefuse("Seul l'emprunteur peut publier un avis.")
        if reservation.statut != "terminee":
            raise ConflitReservation("Seule une réservation terminée peut être évaluée.")
        if self.avis.get_by_reservation_id(reservation_id) is not None:
            raise ConflitReservation("Un avis existe déjà pour cette réservation.")

        avis = Avis(
            reservation_id=reservation_id,
            note=data.note,
            commentaire=data.commentaire,
        )
        try:
            return self.avis.add(avis)
        except IntegrityError as exc:
            if _est_doublon_reservation(exc):
                raise ConflitReservation(
                    "Un avis existe déjà pour cette réservation."
                ) from exc
            raise

    def reputation(self, item_id: int) -> ReputationRead:
        result = self.avis.reputation_pour_item(item_id)
        if result is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")

        moyenne, nombre_avis = result
        return ReputationRead(
            note_moyenne=round(moyenne, 1) if moyenne is not None else None,
            nombre_avis=nombre_avis,
        )
