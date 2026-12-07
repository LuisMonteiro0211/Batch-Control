"""Testes adicionais de helpers (validação, diff, saldo)."""

from datetime import datetime

import pytest
from dataclasses import replace

from src.dtos.product_dto import ProductDTO
from src.exceptions.exceptions import InvalidDateError
from src.helpers.helpers import (
    current_balance_from_db,
    diff_product_dto,
    is_number,
    is_valid_string,
    sanitize_date,
    sanitize_string,
)


def test_current_balance_from_db_none_becomes_zero() -> None:
    assert current_balance_from_db(None) == 0


def test_current_balance_from_db_converts_to_int() -> None:
    assert current_balance_from_db(42.0) == 42


@pytest.mark.parametrize(
    "value,expected",
    [
        ("123", True),
        ("12.5", True),
        ("-1", True),
        ("abc", False),
        ("", False),
        ("   ", False),
    ],
)
def test_is_number(value: str, expected: bool) -> None:
    assert is_number(value) is expected


@pytest.mark.parametrize(
    "value,expected",
    [
        ("Produto", True),
        ("  ok  ", True),
        ("", False),
        ("   ", False),
        (123, False),
    ],
)
def test_is_valid_string(value, expected: bool) -> None:
    assert is_valid_string(value) is expected


def test_sanitize_string_strip_and_upper() -> None:
    assert sanitize_string("  paracetamol 500mg  ") == "PARACETAMOL 500MG"


def test_sanitize_date_valid_past() -> None:
    assert sanitize_date("01/01/2020") == "2020-01-01"


def test_sanitize_date_invalid_format() -> None:
    with pytest.raises(InvalidDateError):
        sanitize_date("2020-01-01")


def test_diff_product_dto_ignores_non_editable_fields() -> None:
    original = ProductDTO(
        name="A",
        minimun_balance=10,
        product_firm="F",
        product_code_chb=1,
        consumption_monthly=1.0,
        product_status=1,
        id=1,
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )
    edited = replace(
        original,
        name="B",
        product_code_chb=999,
        consumption_monthly=99.0,
    )
    diff = diff_product_dto(original, edited)
    assert diff == [("nome_produto", "B")]
    assert all(col != "cod_sku" for col, _ in diff)


def test_diff_product_dto_status_change_maps_to_ativo() -> None:
    original = ProductDTO(
        name="A",
        minimun_balance=10,
        product_firm="F",
        product_code_chb=1,
        consumption_monthly=1.0,
        product_status=1,
        id=1,
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )
    edited = replace(original, product_status=0)
    assert diff_product_dto(original, edited) == [("ativo", 0)]