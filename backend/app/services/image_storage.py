import os
import re
import warnings
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from PIL import Image, UnidentifiedImageError

from app.core.exceptions import (
    FichierImageInvalide,
    FichierImageTropVolumineux,
    StockageImageIndisponible,
)

MAX_IMAGE_BYTES = 5 * 1024 * 1024
EXTENSION_PAR_FORMAT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
CONTENT_TYPE_PAR_EXTENSION = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
_IMAGE_KEY_PATTERN = re.compile(r"[0-9a-f]{32}\.(?:jpg|png|webp)\Z")


def inspecter_image(contenu: bytes) -> tuple[str, str]:
    if len(contenu) > MAX_IMAGE_BYTES:
        raise FichierImageTropVolumineux("La limite est de 5 Mio.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(contenu)) as image:
                format_image = image.format
                image.verify()
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise FichierImageInvalide("Le fichier n'est pas une image valide.") from exc

    extension = EXTENSION_PAR_FORMAT.get(format_image)
    if extension is None:
        raise FichierImageInvalide("Formats autorisés : JPEG, PNG et WebP.")

    return format_image, extension


class ImageStorage:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def enregistrer(self, contenu: bytes) -> str:
        _, extension = inspecter_image(contenu)
        image_key = f"{uuid4().hex}{extension}"
        temp_path: Path | None = None

        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(
                mode="wb",
                prefix=".upload-",
                suffix=".tmp",
                dir=self.directory,
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(contenu)
            os.replace(temp_path, self._chemin(image_key))
        except OSError as exc:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    raise StockageImageIndisponible(
                        "Impossible de nettoyer le fichier temporaire."
                    ) from cleanup_error
            raise StockageImageIndisponible(
                "Le stockage des images est indisponible."
            ) from exc

        return image_key

    def lire(self, image_key: str) -> bytes:
        try:
            return self._chemin(image_key).read_bytes()
        except FileNotFoundError:
            raise
        except OSError as exc:
            raise StockageImageIndisponible(
                "Le stockage des images est indisponible."
            ) from exc

    def supprimer(self, image_key: str) -> None:
        try:
            self._chemin(image_key).unlink(missing_ok=True)
        except OSError as exc:
            raise StockageImageIndisponible(
                "Le stockage des images est indisponible."
            ) from exc

    @staticmethod
    def content_type(image_key: str) -> str:
        extension = Path(image_key).suffix
        return CONTENT_TYPE_PAR_EXTENSION[extension]

    def _chemin(self, image_key: str) -> Path:
        if not _IMAGE_KEY_PATTERN.fullmatch(image_key):
            raise FichierImageInvalide("Clé d'image invalide.")
        return self.directory / image_key