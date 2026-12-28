"""Modo de execução da aplicação (não depende de ``src.paths``)."""

from src.settings.settings import BatchMode, RunContext, batch_mode, detect_run_mode, file_env

__all__ = ["BatchMode", "RunContext", "batch_mode", "detect_run_mode", "file_env"]
