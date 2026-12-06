"""
Pacote de DTOs (Data Transfer Objects) imutáveis trocados entre as camadas.

Reexporta ProductDTO, ProductCardDTO e SearchObjectTransfer. ProductCreateDTO
e BatchDTO são importados diretamente dos seus módulos.
"""

from .product_dto import ProductDTO, ProductCardDTO, SearchObjectTransfer

__all__ = ["ProductDTO", "ProductCardDTO", "SearchObjectTransfer"]