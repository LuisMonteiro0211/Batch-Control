"""Pacote de contratos: interface abstrata de repositório e protocols de callbacks."""

from .entity import Entity

from .protocols import (
    SaveEditProductProtocol,
    DeleteProductProtocol,
    SearchProductByNameProtocol,
    LoaderProgressProtocol,
)
