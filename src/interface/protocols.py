"""
Protocols que tipam os callbacks passados do ProductController para a GUI.

Permitem que os frames recebam funções do controller sem importá-lo.
"""

from typing import List, Optional, Protocol

from src.dtos.product_dto import ProductCardDTO, ProductDTO


class SaveEditProductProtocol(Protocol):
    """Callback do botão "Salvar Alterações" do formulário de edição."""

    def __call__(self) -> None: ...

class DeleteProductProtocol(Protocol):
    """Callback do botão de exclusão; recebe o ID do produto."""

    def __call__(self, product_id: int) -> None: ...

class SearchProductByNameProtocol(Protocol):
    """Função de busca por nome; retorna os cards encontrados ou None."""

    def __call__(self, name_product: str) -> Optional[List[ProductCardDTO]]: ...