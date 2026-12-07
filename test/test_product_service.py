"""Testes da camada ProductService (regras de negócio)."""

from unittest.mock import MagicMock

import pytest

from src.dtos.product_dto import ProductCreateDTO, ProductDTO
from src.exceptions import (
    DuplicateSkuError,
    NoChangesError,
    ProductNotFoundError,
    ValidationError,
)
from src.model.stock_level import StockLevel
from src.repository.product_repository import ProductRepository
from src.service.product_service import ProductService


@pytest.fixture
def service(product_repository: ProductRepository) -> ProductService:
    return ProductService(product_repository)


def test_create_product_raises_duplicate_sku(service: ProductService) -> None:
    dto = ProductCreateDTO(
        name="DUPLICADO",
        minimun_balance=1,
        product_firm="X",
        product_code_chb=1001,
        consumption_monthly=1.0,
        product_status=1,
    )
    with pytest.raises(DuplicateSkuError):
        service.create_product(dto)


def test_get_product_cards_by_name_rejects_empty_string(service: ProductService) -> None:
    with pytest.raises(ValidationError, match="vazio"):
        service.get_product_cards_by_name("")


def test_get_product_cards_by_name_not_found(service: ProductService) -> None:
    with pytest.raises(ProductNotFoundError):
        service.get_product_cards_by_name("ZZZNOMESINESXISTENTE999")


def test_get_product_cards_by_name_finds_partial_match(service: ProductService) -> None:
    cards = service.get_product_cards_by_name("Paracetamol")
    assert len(cards) >= 1
    assert all("PARACETAMOL" in c.product_name.upper() for c in cards)


def test_update_product_no_changes_raises(sample_product_dto: ProductDTO, service: ProductService) -> None:
    with pytest.raises(NoChangesError):
        service.update_product(sample_product_dto, sample_product_dto)


def test_get_cards_low_stock_assigns_stock_level(service: ProductService) -> None:
    cards = service.get_cards_low_stock()
    assert len(cards) >= 1
    for card in cards:
        assert card.stock_level in (StockLevel.CRITICO, StockLevel.ALERTA)


def test_sku_exists_false_for_unknown_sku(service: ProductService) -> None:
    assert service._product_repository.sku_exists(919191919) is False


def test_delete_product_raises_when_has_balance(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = MagicMock()
    repo.has_balance.return_value = True
    svc = ProductService(repo)
    from src.exceptions import ProductHasBalanceError

    with pytest.raises(ProductHasBalanceError):
        svc.delete_product(1)