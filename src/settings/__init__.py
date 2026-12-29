"""Modo de execução da aplicação (não depende de ``src.paths``)."""

from src.settings.settings import BatchMode, detect_run_mode

__all__ = ["BatchMode", "detect_run_mode"]
