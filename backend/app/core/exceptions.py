class DomainError(Exception):
    """Erreur métier de base. Ne connaît pas HTTP."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    """L'objet demandé n'existe pas."""


class ConflitReservation(DomainError):
    """L'action viole une règle métier."""


class AccesRefuse(DomainError):
    """L'utilisateur n'a pas le droit de faire cette action."""


class BornesTarifInvalides(DomainError):
    """Les bornes tarifaires sont incohérentes."""


class EmailDejaUtilise(DomainError):
    """Un compte existe déjà avec cet email."""


class FichierImageInvalide(DomainError):
    """Le contenu ne correspond pas à un format d'image accepté."""


class FichierImageTropVolumineux(DomainError):
    """Le fichier image dépasse la taille maximale autorisée."""


class StockageImageIndisponible(DomainError):
    """Le stockage des images ne peut pas traiter la requête."""