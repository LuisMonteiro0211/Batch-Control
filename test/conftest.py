"""Fixtures compartilhadas da suíte de testes."""

from datetime import datetime

import pytest

from src.dtos.product_dto import ProductDTO
from src.repository.product_repository import ProductRepository


@pytest.fixture
def product_repository() -> ProductRepository:
    return ProductRepository("test_batch_control.db")


@pytest.fixture
def sample_product_dto() -> ProductDTO:
    return ProductDTO(
        name="Paracetamol 500mg",
        minimun_balance=100,
        product_firm="Farmácia ABC",
        product_code_chb=1001,
        consumption_monthly=150.5,
        product_status=1,
        id=1,
        created_at=datetime(2024, 6, 1, 10, 0, 0),
        updated_at=datetime(2024, 6, 1, 10, 0, 0),
    )