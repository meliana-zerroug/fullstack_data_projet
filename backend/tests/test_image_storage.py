from io import BytesIO
import re

import pytest
from PIL import Image

from app.core.exceptions import FichierImageInvalide, FichierImageTropVolumineux
from app.services.image_storage import ImageStorage, MAX_IMAGE_BYTES


def image_bytes(format_image: str) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (4, 4), color="blue").save(buffer, format=format_image)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("format_image", "extension"),
    [("JPEG", ".jpg"), ("PNG", ".png"), ("WEBP", ".webp")],
)
def test_stockage_accepte_jpeg_png_webp_valides(
    tmp_path, format_image: str, extension: str
) -> None:
    storage = ImageStorage(tmp_path / "images")

    image_key = storage.enregistrer(image_bytes(format_image))

    assert image_key.endswith(extension)
    assert Image.open(storage.directory / image_key).format == format_image


@pytest.mark.parametrize("contenu", [b"", b"ceci n'est pas une image"])
def test_stockage_refuse_fichier_corrompu(tmp_path, contenu: bytes) -> None:
    storage = ImageStorage(tmp_path / "images")

    with pytest.raises(FichierImageInvalide):
        storage.enregistrer(contenu)

    assert not storage.directory.exists()


def test_stockage_refuse_format_non_pris_en_charge(tmp_path) -> None:
    storage = ImageStorage(tmp_path / "images")

    with pytest.raises(FichierImageInvalide):
        storage.enregistrer(image_bytes("GIF"))

    assert not storage.directory.exists()


def test_stockage_refuse_fichier_de_plus_de_5_mio(tmp_path) -> None:
    storage = ImageStorage(tmp_path / "images")

    with pytest.raises(FichierImageTropVolumineux):
        storage.enregistrer(b"x" * (MAX_IMAGE_BYTES + 1))

    assert not storage.directory.exists()


def test_cle_stockage_est_generee_et_ne_contient_pas_le_nom_fourni(tmp_path) -> None:
    storage = ImageStorage(tmp_path / "images")

    image_key = storage.enregistrer(image_bytes("PNG"))

    assert re.fullmatch(r"[0-9a-f]{32}\.png", image_key)
    assert "nom-original" not in image_key


def test_stockage_lit_et_supprime_un_fichier(tmp_path) -> None:
    storage = ImageStorage(tmp_path / "images")
    contenu = image_bytes("PNG")

    image_key = storage.enregistrer(contenu)

    assert storage.lire(image_key) == contenu
    storage.supprimer(image_key)
    assert not (storage.directory / image_key).exists()
