"""Testes da consulta de produtos com estoque baixo (repositório e serviço), no banco de testes."""

from src.model.stock_level import StockLevel
from src.repository.product_repository import ProductRepository
from src.service.product_service import ProductService


def test_repository_active_low_stock_query(product_repository: ProductRepository) -> None:
    cards = product_repository.get_active_product_cards_lower_minimum_balance()
    assert cards is not None
    assert len(cards) >= 1
    for row in cards:
        assert row["saldo_atual"] is not None
        assert row["saldo_atual"] <= row["saldo_min"] * 1.5


def test_service_low_stock_mcb201_is_alerta(product_repository: ProductRepository) -> None:
    service = ProductService(product_repository)
    cards = service.get_cards_low_stock()
    mcb = next((c for c in cards if c.product_code_chb == 999001), None)
    assert mcb is not None
    assert mcb.product_name.upper() == "MCB201"
    assert mcb.minimun_balance == 100
    assert mcb.current_balance == 150
    assert mcb.stock_level == StockLevel.ALERTA


def test_service_low_stock_v720_is_critico(product_repository: ProductRepository) -> None:
    service = ProductService(product_repository)
    cards = service.get_cards_low_stock()
    v720 = next((c for c in cards if c.product_code_chb == 1003), None)
    assert v720 is not None
    assert v720.stock_level == StockLevel.CRITICO