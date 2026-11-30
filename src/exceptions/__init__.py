"""
Pacote de exceções do Batch-Control.

Reexporta as exceções de uso comum. InvalidDateError e NoSearchValueError
não são reexportadas e devem ser importadas de ``src.exceptions.exceptions``.
"""

from src.exceptions.exceptions import (
    BatchControlError,
    RepositoryError,
    ProductNotFoundError,
    DuplicateSkuError,
    DatabaseOperationError,
    ProductHasBalanceError,
    BootloaderError,
    NoChangesError,
    ValidationError,
    DeleteProductError,
    UpdateProductError,
)

__all__ = [
    "BatchControlError",
    "RepositoryError",
    "ProductNotFoundError",
    "DuplicateSkuError",
    "DatabaseOperationError",
    "ProductHasBalanceError",
    "BootloaderError",
    "NoChangesError",
    "ValidationError",
    "DeleteProductError",
    "UpdateProductError",
]
