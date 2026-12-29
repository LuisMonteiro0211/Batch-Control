"""Módulo dos protocols de configuração. Ainda não é usado por nenhum módulo."""

from typing import Protocol
from pathlib import Path

class ProjectPaths(Protocol):
    """Função sem argumentos que retorna um caminho do projeto."""

    def __call__(self) -> Path: ...