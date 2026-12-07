"""
Módulo de DTOs de produto.

Define estruturas imutáveis (``frozen=True``) para transporte de dados de
produtos entre camadas (forms/service → controller → GUI). Os nomes dos
campos são em inglês; a conversão para as colunas do banco (em português)
é feita em ``src.helpers.helpers`` e no ProductService.

Observação: ``product_code_chb`` corresponde à coluna ``cod_sku`` do banco
e ``minimun_balance`` à coluna ``saldo_min``.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from src.model.stock_level import StockLevel

@dataclass(frozen=True)
class _ProductBaseDTO:
    """
    Campos de negócio comuns aos DTOs de produto.

    Attributes:
        name: Nome do produto (sanitizado em maiúsculas pelos forms).
        minimun_balance: Saldo mínimo (coluna ``saldo_min``).
        product_firm: Empresa/fabricante (coluna ``empresa``).
        product_code_chb: Código CHB do produto (coluna ``cod_sku``).
        consumption_monthly: Consumo mensal (coluna ``consumo_mensal``).
        product_status: 1 para ativo, 0 para bloqueado (coluna ``ativo``).
    """

    name: str
    minimun_balance: int
    product_firm: str
    product_code_chb: int
    consumption_monthly: float
    product_status: int
@dataclass(frozen=True)
class ProductCreateDTO(_ProductBaseDTO):
    """
    Dados de um produto ainda não cadastrado.

    Não possui id nem datas, que são gerados pelo banco. É montado por
    ``build_product_create_dto`` e consumido por ``ProductService.create_product``.
    """

@dataclass(frozen=True)
class ProductDTO(_ProductBaseDTO):
    """
    Dados completos de um produto já existente no banco.

    Usado no fluxo de edição: é lido pelo ProductService, exibido no
    EditProductFrame e comparado com a versão editada. Os campos id,
    created_at e updated_at são obrigatórios.
    """

    id: int
    created_at: datetime
    updated_at: datetime
@dataclass(frozen=True)
class ProductCardDTO:
    """
    Dados resumidos de um produto para uma linha (card) da ProductTable.

    Inclui o saldo atual (0 quando o banco retorna NULL) e o nível de
    estoque, que o ProductService calcula com ``sort_level``. ``status``
    segue a coluna ``ativo`` (1 ativo, 0 bloqueado).
    """

    product_id: int
    product_code_chb: int
    product_name: str
    product_firm: str
    minimun_balance: int
    current_balance: int
    status: int
    stock_level: Optional[StockLevel] = None


@dataclass(frozen=True)
class SearchObjectTransfer:
    """
    Resultado da busca por nome enviado do campo de busca ao controller.

    Attributes:
        product_cards: Cards encontrados, ou None quando não há resultado
            ou quando a busca foi limpa.
        text_search: Texto buscado, ou None quando o campo foi esvaziado
            (o controller então volta a exibir os produtos com estoque baixo).
    """

    product_cards: Optional[List[ProductCardDTO]]
    text_search: Optional[str]
