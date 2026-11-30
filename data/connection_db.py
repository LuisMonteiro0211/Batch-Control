"""
Módulo de conexão com o banco de dados SQLite.

Os arquivos de banco ficam no diretório ``data/`` e são resolvidos por
``src.paths.data_path``; basta informar o nome do arquivo.

Uso recomendado:
    >>> from data.connection_db import get_connection
    >>> with get_connection("test_batch_control.db") as cursor:
    ...     cursor.execute("SELECT * FROM produtos")
    ...     produtos = cursor.fetchall()

Observações:
    - Cada uso abre uma conexão nova e a fecha ao sair do bloco ``with``.
    - Ao sair sem erro é feito ``commit``; se ocorrer qualquer exceção é
      feito ``rollback`` e a exceção é relançada para o chamador.
    - ``PRAGMA foreign_keys`` não é ativado, então as chaves estrangeiras
      declaradas no schema não são verificadas pelo SQLite.
"""

from sqlite3 import connect, DatabaseError
from contextlib import contextmanager

from src.paths import data_path

@contextmanager
def get_connection(database_name: str):
    """
    Abre uma conexão com o banco e fornece um cursor dentro de um bloco ``with``.

    Faz ``commit`` ao final do bloco, ``rollback`` se o bloco lançar
    qualquer exceção (que é relançada) e sempre fecha cursor e conexão.

    Args:
        database_name: Nome do arquivo do banco dentro de ``data/``
            (ex.: ``"test_batch_control.db"``).

    Yields:
        sqlite3.Cursor: Cursor para executar comandos SQL.

    Raises:
        DatabaseError: Se não for possível abrir a conexão.
    """
    path_db = data_path(database_name)
    cursor = None
    connection = None

    try:
        connection = connect(path_db)
        cursor = connection.cursor()
    except DatabaseError as e:
        raise DatabaseError(f"Erro ao conectar ao banco de dados: {e}") from e

    try:
        yield cursor
        connection.commit()

    except Exception as e:
        # Desfaz as alterações da transação e relança o erro para o chamador tratar.
        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
