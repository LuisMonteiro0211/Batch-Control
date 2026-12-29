"""
Módulo do modo de execução da aplicação.

Distingue o programa empacotado (produção) do código-fonte (desenvolvimento).

Este módulo não importa ``src.paths``: é ``paths`` que depende dele. A leitura
do ``.env`` e a criação das pastas ficam em ``src.paths``.
"""

import sys
from enum import Enum


class BatchMode(Enum):
    """Modo em que a aplicação está rodando."""

    PROD_MODE = "prod"
    DEV_MODE = "dev"


def detect_run_mode() -> BatchMode:
    """
    Descobre se o programa roda como executável ou como código-fonte.

    Returns:
        BatchMode: ``PROD_MODE`` quando ``sys.frozen`` é verdadeiro.
            ``DEV_MODE`` no restante.
    """
    if getattr(sys, "frozen", False):
        return BatchMode.PROD_MODE
    else:
        return BatchMode.DEV_MODE
