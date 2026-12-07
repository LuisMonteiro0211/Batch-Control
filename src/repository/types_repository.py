"""Tipos (TypedDict) das linhas retornadas pelas consultas do ProductRepository."""

from typing import TypedDict

class FullProductData(TypedDict):
    """
    Linha completa de produto, com as colunas da view ``products_information``.

    - id_produto: ID do produto
    - nome_produto: Nome do produto
    - empresa: Empresa do produto
    - saldo_min: Saldo mínimo do produto
    - cod_sku: Código SKU (CHB) do produto
    - consumo_mensal: Consumo mensal do produto (REAL no banco)
    - ativo: 1 para ativo, 0 para bloqueado
    - data_cadastro: Data de cadastro (texto ``AAAA-MM-DD HH:MM:SS``)
    - data_atualizacao: Data da última atualização (mesmo formato)
    - saldo_produto: Saldo do produto (soma do saldo de todos os lotes)
    """


    id_produto: int
    nome_produto: str
    empresa: str
    saldo_min: int
    cod_sku: int
    consumo_mensal: int
    ativo: bool
    data_cadastro: str
    data_atualizacao: str
    saldo_produto: int


class ProductCardDict(TypedDict):
    """
    Dados de uma linha da view ``products_card``, usados para montar os cards.

    Montado posicionalmente por ``row_to_product_card_dict``.

    - id_produto: ID do produto
    - codigo_sku: Código SKU (CHB); vem da coluna ``cod_sku``
    - nome_produto: Nome do produto
    - empresa: Empresa do produto
    - saldo_min: Saldo mínimo do produto
    - ativo: 1 para ativo, 0 para bloqueado
    - saldo_atual: Saldo de um dos lotes, ou None se o produto não tem lote
    """

    id_produto: int
    codigo_sku: int
    nome_produto: str
    empresa: str
    saldo_min: int
    ativo: int
    saldo_atual: int