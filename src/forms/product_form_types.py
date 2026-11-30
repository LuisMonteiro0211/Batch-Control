"""
Tipos dos dados brutos coletados nos formulários de produto.

As chaves seguem os nomes das colunas do banco e todos os valores são
strings, exatamente como lidos dos widgets, sem nenhum tratamento.
"""

from typing import TypedDict

class EditProductRawData(TypedDict):
    """Valores do formulário de edição (EditProductFrame); ``ativo`` é "Ativo" ou "Inativo"."""

    nome_produto: str
    empresa: str
    saldo_min: str
    ativo: str

class NewProductRawData(TypedDict):
    """Valores do formulário de cadastro de novo produto (NewProductFrame)."""

    nome_produto: str
    saldo_min: str
    empresa: str
    cod_sku: str
    consumo_mensal: str