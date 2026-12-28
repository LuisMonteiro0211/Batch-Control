"""
Protocols que tipam os callbacks trocados entre as camadas da aplicação.

Permitem que os frames recebam funções do controller, e o Loader receba o
callback de progresso da splash, sem importar quem os fornece.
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

class LoaderProgressProtocol(Protocol):
    """Callback de progresso do Loader; recebe a mensagem e o progresso (0 a 1)."""

    def __call__(self, message: str, progress: float) -> None: ...
