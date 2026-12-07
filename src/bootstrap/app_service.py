"""Módulo do agrupador de serviços disponíveis para a GUI."""

from dataclasses import dataclass
from src.service.product_service import ProductService
from typing import Optional

@dataclass
class AppServices:
    """
    Serviços instanciados pelo Loader e consumidos pelos controllers.

    Attributes:
        product: Serviço de produtos (único serviço existente até o momento).
    """

    product: Optional[ProductService] = None