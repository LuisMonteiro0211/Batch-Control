"""Testes de conexão com o banco de testes ``data/test_batch_control.db``."""

from data.connection_db import get_connection

def test_get_connection():
    """get_connection fornece um cursor válido."""
    with get_connection("test_batch_control.db") as cursor:
        assert cursor is not None

def test_get_connection_lotes():
    """A tabela de lotes do banco de testes possui registros."""
    with get_connection("test_batch_control.db") as cursor:
        lotes = cursor.execute("SELECT * FROM lotes").fetchall()
        assert len(lotes) > 0