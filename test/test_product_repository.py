"""Testes do ProductRepository contra o banco ``data/test_batch_control.db``.

``test_create_product`` insere e remove um produto, alterando o arquivo do banco.
"""

import pytest

from src.exceptions import DuplicateSkuError, ProductNotFoundError
from src.model.product import Product
from src.repository.product_repository import ProductRepository
from src.repository.types_repository import FullProductData, ProductCardDict

test_product_repository = ProductRepository("test_batch_control.db")

def test_create_product ():
    """create insere um produto e retorna o ID gerado (o produto é removido em seguida)."""
    product = Product(
        nome_produto="Produto_teste",
        empresa="Empresa_teste",
        saldo_min=100,
        cod_sku=123456,
        consumo_mensal=1000,
    )
    result = test_product_repository.create(product)

    assert result is not None
    assert result > 0

    test_product_repository.delete(result)

def test_get_all_products():
    """get_all retorna os produtos da view products_information."""
    products = test_product_repository.get_all()

    assert products is not None
    assert len(products) >= 10


def test_get_product_by_id():
    """get_by_id retorna os dados do produto de ID 1."""
    product = test_product_repository.get_by_id(1)

    assert product is not None
    assert product["nome_produto"] == "Paracetamol 500mg"
    assert product["empresa"] == "Farmácia ABC"
    assert product["saldo_min"] == 100
    assert product["cod_sku"] == 1001
    assert product["consumo_mensal"] == 150.5

def test_get_product_by_cod_sku():
    """get_by_cod_sku retorna os dados do produto com SKU 1001."""
    product = test_product_repository.get_by_cod_sku(1001)

    assert product is not None
    assert product["nome_produto"] == "Paracetamol 500mg"
    assert product["empresa"] == "Farmácia ABC"
    assert product["saldo_min"] == 100
    assert product["cod_sku"] == 1001
    assert product["consumo_mensal"] == 150.5

def test_create_product_sku_duplicado():
    """create com SKU existente lança DuplicateSkuError com o código em ``cod_sku``."""
    product = Product(
        nome_produto="Duplicado",
        empresa="Empresa_teste",
        saldo_min=1,
        cod_sku=1001,
        consumo_mensal=1,
    )

    with pytest.raises(DuplicateSkuError) as exc_info:
        test_product_repository.create(product)

    assert exc_info.value.cod_sku == 1001

def test_delete_product_nao_encontrado():
    """delete de um ID inexistente deve lançar ProductNotFoundError."""
    with pytest.raises(ProductNotFoundError, match="ID 99999"):
        test_product_repository.delete(99999)

def test_update_product_nao_encontrado():
    """update de um ID inexistente deve lançar ProductNotFoundError."""
    with pytest.raises(ProductNotFoundError, match="ID 99999"):
        test_product_repository.update(99999, [("nome_produto", "Novo nome")])

def test_update_product_sku_duplicado():
    """update para um SKU já usado lança DuplicateSkuError com o código em ``cod_sku``."""
    with pytest.raises(DuplicateSkuError) as exc_info:
        test_product_repository.update(1, [("cod_sku", 1010)])
    assert exc_info.value.cod_sku == 1010