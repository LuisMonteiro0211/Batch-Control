"""
Modo de execução e preparação do ambiente.

Distingue o programa empacotado (produção) do código-fonte (desenvolvimento)
e lê ``BATCH_CONFIG`` para informar se a configuração por arquivo está ativa.

Este módulo não importa ``src.paths``: é ``paths`` que depende dele. A criação
das pastas fica em ``src.paths.prepare_environment``.
"""

from os import getenv
import sys
from enum import Enum
from typing import NamedTuple


class BatchMode(Enum):
    """Modo em que a aplicação está rodando."""

    PROD_MODE = "prod"
    DEV_MODE = "dev"


class RunContext(NamedTuple):
    """
    Contexto de uma execução.

    Attributes:
        mode: Produção ou desenvolvimento.
        env: True quando ``BATCH_CONFIG`` vale ``"1"``.
    """

    mode: BatchMode
    env: bool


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


def file_env() -> bool:
    """
    Informa se a configuração por arquivo está ativa.

    A variável ``BATCH_CONFIG`` vale ``"1"`` para ativo. Ausência da
    variável, ``"0"`` ou qualquer outro texto valem como inativo.

    Returns:
        bool: True somente quando ``BATCH_CONFIG`` é ``"1"``.
    """
    have_env = getenv("BATCH_CONFIG",  "0")
    return bool(
        int(have_env)
    )


def batch_mode() -> RunContext:
    """
    Monta o contexto de execução da aplicação.

    ``mode`` é ``PROD_MODE`` quando o programa está empacotado
    (``sys.frozen``) e ``DEV_MODE`` no restante.
    ``env`` é True quando ``BATCH_CONFIG`` vale ``"1"``.

    Returns:
        RunContext: Modo de execução e indicador de ``BATCH_CONFIG``.
    """
    context = RunContext(
        mode=detect_run_mode(),
        env=file_env()
    )
    return context