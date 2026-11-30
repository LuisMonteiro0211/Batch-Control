"""Testes da regra de classificação de estoque (sort_level)."""

import pytest

from src.model.stock_level import StockLevel, sort_level


@pytest.mark.parametrize(
    "current,min_stock,expected",
    [
        (0, 100, StockLevel.CRITICO),
        (50, 100, StockLevel.CRITICO),
        (100, 100, StockLevel.CRITICO),
        (101, 100, StockLevel.ALERTA),
        (150, 100, StockLevel.ALERTA),
        (151, 100, StockLevel.NORMAL),
        (500, 100, StockLevel.NORMAL),
    ],
)
def test_sort_level_boundaries(current: int, min_stock: int, expected: StockLevel) -> None:
    assert sort_level(current_stock=current, min_stock=min_stock) == expected


def test_sort_level_critico_when_stock_equals_min() -> None:
    assert sort_level(current_stock=100, min_stock=100) == StockLevel.CRITICO


def test_sort_level_alerta_upper_bound_is_one_and_half_min() -> None:
    assert sort_level(current_stock=150, min_stock=100) == StockLevel.ALERTA