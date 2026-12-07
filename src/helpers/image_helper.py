"""Funções auxiliares para carregar ícones de ``src/icons`` como CTkImage."""

from PIL import Image
from customtkinter import CTkImage 
from pathlib import Path

from src.paths import icon_path

def image_processing(file_name: Path, gap: int, size: tuple[int, int]) -> Image.Image:
    """
    Redimensiona uma imagem e adiciona um espaço transparente à direita.

    Args:
        file_name: Caminho completo do arquivo da imagem.
        gap: Largura do espaço transparente, em pixels.
        size: Tamanho da imagem redimensionada (largura, altura), em pixels.

    Returns:
        Image: Imagem RGBA com largura ``size[0] + gap``.
    """
    image: Image.Image = Image.open(file_name).convert("RGBA")
    image = image.resize(size, Image.Resampling.LANCZOS)
    width, height = image.size
    new_width = width + gap

    new_image: Image.Image = Image.new("RGBA", (new_width, height), (0,0,0,0))

    new_image.paste(image,(0,0))

    return new_image

def icon_button(file_name: str, size: tuple[int, int], gap: int = 6) -> CTkImage:
    """
    Retorna um ícone para o botão já tratado com o tamanho informado.

    Args:
        file_name: Nome do arquivo da imagem em ``src/icons``.
        size: Tamanho da imagem em pixels (largura, altura).
        gap: Espaço transparente à direita do ícone, em pixels.

    Returns:
        CTkImage: Ícone pronto para uso em botões ou labels.
    """

    path_icon = icon_path(file_name)
    pil_icon = image_processing(path_icon, gap, size)
    display_size = (size[0] + gap, size[1])

    return CTkImage(light_image=pil_icon, dark_image=pil_icon, size=display_size)


def resize_image(file_name: str, size: tuple[int, int]) -> CTkImage:
    """
    Redimensiona uma imagem para o tamanho informado, sem espaço extra.

    Args:
        file_name: Nome do arquivo da imagem em ``src/icons``.
        size: Tamanho da imagem em pixels (largura, altura).

    Returns:
        CTkImage: Imagem redimensionada.
    """

    path_icon = icon_path(icon_file_name=file_name)
    image: Image.Image = Image.open(path_icon).convert("RGBA")
    image = image.resize(size, Image.Resampling.LANCZOS)
    return CTkImage(light_image=image, dark_image=image, size=size)