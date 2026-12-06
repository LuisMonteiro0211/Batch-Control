"""Módulo dos dados pré-carregados para as telas iniciais."""

from dataclasses import dataclass, field
from typing import List

from src.dtos.product_dto import ProductCardDTO
from src.dtos.batch_dto import BatchDTO

@dataclass
class DashboardData:
    """
    Dados carregados no boot para exibição imediata.

    Attributes:
        low_stock_products: Cards de produtos ativos com saldo até 1,5x o
            saldo mínimo, já com nível de estoque calculado.
        expiring_batches: Lotes próximos do vencimento. Ainda não é
            carregado: o Loader sempre atribui uma lista vazia.
    """

    low_stock_products: List[ProductCardDTO] = field(default_factory=list)  
    expiring_batches: List[BatchDTO] = field(default_factory=list)