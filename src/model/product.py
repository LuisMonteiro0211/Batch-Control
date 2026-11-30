"""Módulo do modelo de persistência de produto."""

from dataclasses import dataclass
from token import OP
from typing import Optional
from datetime import datetime

@dataclass(frozen=True)
class Product:
    """
    Produto no formato da tabela ``produtos`` (nomes de campos iguais às colunas).

    É o objeto recebido por ``ProductRepository.create``. O ProductService o
    monta a partir de um ProductCreateDTO.

    Attributes:
        nome_produto: Nome do produto.
        empresa: Empresa/fabricante.
        saldo_min: Saldo mínimo.
        cod_sku: Código do produto (único no banco).
        consumo_mensal: Consumo mensal.
        id: ID gerado pelo banco (None antes de persistir).
        ativo: True para ativo; gravado como 1/0.
        data_cadastro: Preenchida pelo banco.
        data_atualizacao: Preenchida pelo banco.
    """

    nome_produto: str
    empresa: str
    saldo_min: int
    cod_sku: int
    consumo_mensal: float

    id: Optional[int] = None
    ativo: Optional[bool] = True
    data_cadastro: Optional[datetime] = None
    data_atualizacao: Optional[datetime] = None
