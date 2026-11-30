"""Testes de lógica do repositório — inclui regressão de bugs conhecidos."""

import pytest

from data.connection_db import get_connection
from src.exceptions import NoChangesError
from src.model.product import Product
from src.repository.product_repository import ProductRepository


def test_update_rejects_empty_diff_list(product_repository: ProductRepository) -> None:
    with pytest.raises(NoChangesError):
        product_repository.update(1, [])


@pytest.mark.xfail(
    reason="BUG conhecido: return dentro do for em update() aplica só o primeiro campo",
    strict=True,
)
def test_update_applies_all_fields_in_diff_list(product_repository: ProductRepository) -> None:
    product = Product(
        nome_produto="Audit Multi Update",
        empresa="Empresa Audit",
        saldo_min=50,
        cod_sku=881234567,
        consumo_mensal=10.0,
    )
    new_id = product_repository.create(product)
    assert new_id is not None

    with get_connection("test_batch_control.db") as cursor:
        cursor.execute(
            "INSERT INTO lotes (cod_produto, lote, saldo_atual) VALUES (?, ?, ?)",
            (product.cod_sku, "AUDIT-MULTI-UPDATE", 1),
        )

    try:
        product_repository.update(
            new_id,
            [
                ("nome_produto", "Audit Multi Update V2"),
                ("empresa", "Empresa Audit V2"),
            ],
        )
        loaded = product_repository.get_by_id(new_id)
        assert loaded["nome_produto"] == "Audit Multi Update V2"
        assert loaded["empresa"] == "Empresa Audit V2"
    finally:
        with get_connection("test_batch_control.db") as cursor:
            cursor.execute(
                "DELETE FROM lotes WHERE cod_produto = ? AND lote = ?",
                (product.cod_sku, "AUDIT-MULTI-UPDATE"),
            )
        product_repository.delete(new_id)


def test_sku_exists_uses_view_not_raw_table(product_repository: ProductRepository) -> None:
    sku = 881234568
    product = Product(
        nome_produto="Sku Exists Gap",
        empresa="Test",
        saldo_min=1,
        cod_sku=sku,
        consumo_mensal=1.0,
    )
    new_id = product_repository.create(product)
    assert new_id is not None
    try:
        exists_after_create = product_repository.sku_exists(sku)
        assert exists_after_create is False
    finally:
        product_repository.delete(new_id)