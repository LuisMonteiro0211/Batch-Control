"""
Módulo do repositório de produtos (acesso ao SQLite).

Escreve na tabela ``produtos`` e lê das views ``products_information``,
``products_card`` e ``saldo_produto``. Erros do SQLite são traduzidos para
as exceções de ``src.exceptions``.

Uso recomendado:
    >>> from src.repository.product_repository import ProductRepository
    >>> repo = ProductRepository("test_batch_control.db")
    >>> repo.create(Product(nome_produto="PRODUTO 1", empresa="EMPRESA 1",
    ...                     saldo_min=100, cod_sku=123456, consumo_mensal=1000))
    >>> repo.get_by_id(1)
    >>> repo.get_by_cod_sku(123456)
    >>> repo.get_product_cards_by_name("PROD")
    >>> repo.update(1, [("nome_produto", "PRODUTO 2")])
    >>> repo.delete(1)
"""

from sqlite3 import DatabaseError, IntegrityError
from typing import Any, List, final, Optional, Tuple

from data.connection_db import get_connection
from src.exceptions import (
    DatabaseOperationError,
    DuplicateSkuError,
    ProductNotFoundError,
    NoChangesError,
)
from src.helpers.helpers import row_to_full_product_data, row_to_product_card_dict
from src.interface.entity import Entity
from src.model.product import Product
from src.repository.types_repository import FullProductData, ProductCardDict

@final
class ProductRepository (Entity):
    """
    Repositório de produtos que implementa a interface Entity.

    Cada método abre a própria conexão via ``get_connection``.

    Args:
        database_name: Nome do arquivo do banco em ``data/``.
    """
    def __init__(self, database_name: str) -> None:
        self._database_name = database_name

    def create(self, entity: Product) -> Optional[int]:
        """
        Insere um novo produto na tabela ``produtos``.

        Args:
            entity: Produto a ser criado.

        Returns:
            ID (``lastrowid``) do produto criado, ou None se o SQLite não o informar.

        Raises:
            DuplicateSkuError: Se o SQLite acusar violação de integridade
                (ex.: ``cod_sku`` repetido).
            DatabaseOperationError: Em qualquer outro erro do banco.
        """
        try:
            with get_connection(self._database_name) as cursor:
                query = "INSERT INTO produtos (nome_produto, empresa, saldo_min, cod_sku, consumo_mensal, ativo) VALUES (?, ?, ?, ?, ?, ?)"
                values = (entity.nome_produto, entity.empresa, entity.saldo_min, entity.cod_sku, entity.consumo_mensal, 1 if entity.ativo else 0)

                cursor.execute(query, values)
                return cursor.lastrowid if cursor.lastrowid is not None else None

        except IntegrityError as e:
            raise DuplicateSkuError(entity.cod_sku) from e # Erro personalizado para código SKU duplicado
        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao criar produto: {e}") from e # Erro personalizado para erro de banco de dados

    def update(self, id: int, list_to_update: List[Tuple[str, Any]]) -> Optional[int]:
        """
        Atualiza colunas de um produto na tabela ``produtos``.

        O nome da coluna é interpolado na query (só o valor é parametrizado),
        portanto deve vir de uma lista controlada, como a de ``diff_product_dto``.

        Observação: o ``return`` está dentro do laço, então hoje apenas o
        primeiro par da lista é aplicado antes do retorno.

        Args:
            id: ID do produto a ser atualizado.
            list_to_update: Pares (coluna, valor), ex.: [("nome_produto", "Novo nome"), ("empresa", "Nova empresa")].

        Returns:
            Optional[int]: Quantidade de linhas afetadas (0 se o ID não existir).

        Raises:
            NoChangesError: Se a lista estiver vazia.
            DuplicateSkuError: Em violação de integridade (recebe o valor que a causou).
            DatabaseOperationError: Em qualquer outro erro do banco.
        """

        if not list_to_update:
            raise NoChangesError("Não há alterações para atualizar.")

        try:
            with get_connection(self._database_name) as cursor:
                for field_name, value in list_to_update:
                    query = f"UPDATE produtos SET {field_name} = ? WHERE id_produto = ?"
                    values = (value, id)
                    cursor.execute(query, values)

                    return cursor.rowcount

        except IntegrityError as e:
            raise DuplicateSkuError(value) from e # Erro personalizado para código SKU duplicado

        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao atualizar produto: {e}") from e # Erro personalizado para erro de banco de dados

    def delete(self, id: int) -> Optional[int]:
        """
        Remove um produto da tabela ``produtos``.

        Args:
            id: ID do produto a ser removido.

        Returns:
            Optional[int]: Quantidade de linhas afetadas (0 se o ID não existir).

        Raises:
            DatabaseOperationError: Em erro do banco.
        """
        try:
            with get_connection(self._database_name) as cursor:
                query = "DELETE FROM produtos WHERE id_produto = ?"
                values = (id,)
                cursor.execute(query, values)

                return cursor.rowcount

        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao deletar produto: {e}") from e # Erro personalizado para erro de banco de dados

    def get_all(self) -> List[FullProductData]:
        """
        Obtém todos os produtos da view ``products_information``.

        Returns:
            List[FullProductData]: Lista de produtos.

        Raises:
            ProductNotFoundError: Se a consulta não retornar nenhuma linha.
            DatabaseOperationError: Em erro do banco.
        """

        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_information"
                cursor.execute(query)
                products = cursor.fetchall()

                if not products:
                    raise ProductNotFoundError("Não há produtos cadastrados.")

                return [row_to_full_product_data(cursor, product) for product in products]
        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao obter todos os produtos: {e}") from e # Erro personalizado para erro de banco de dados


    def get_by_cod_sku(self, cod_sku: int) -> Optional[FullProductData]:
        """
        Obtém um produto da view ``products_information`` pelo código SKU.

        Args:
            cod_sku: Código SKU do produto a ser obtido.

        Returns:
            Optional[FullProductData]: Produto encontrado.

        Raises:
            ProductNotFoundError: Se não houver produto com o código informado.
            DatabaseOperationError: Em erro do banco.
        """

        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_information WHERE cod_sku = ?"
                values = (cod_sku,)

                cursor.execute(query, values)
                product = cursor.fetchone()

                if product is None:
                    raise ProductNotFoundError(f"Produto com código SKU {cod_sku} não encontrado.")

                return row_to_full_product_data(cursor, product)
        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao obter produto por código SKU: {e}") from e # Erro personalizado para erro de banco de dados

    def get_product_cards_by_name (self, name_product: str) -> Optional[List[ProductCardDict]]:
        """
        Obtém os cards dos produtos ativos cujo nome contém o texto informado.

        A busca usa ``LIKE '%texto%'`` na view ``products_card`` com ``ativo = 1``.

        Args:
            name_product: Nome (ou parte dele) do produto a ser buscado.

        Returns:
            Optional[List[ProductCardDict]]: Cards encontrados, ou None se não houver resultado.

        Raises:
            DatabaseOperationError: Em erro do banco.
        """

        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_card WHERE nome_produto LIKE ? AND ativo = 1"
                values = (f"%{name_product}%",)

                cursor.execute(query, values)

                products = cursor.fetchall()

                if len(products) > 0:
                    return [row_to_product_card_dict(row=product) for product in products]
                else:
                    return None

        except DatabaseError as e:
            raise DatabaseOperationError(f"Não foi possível localizar produtos com esse nome: {e}") from e # Erro personalizado para erro de banco de dados


    def get_all_product_cards_by_name(self, name_product: str) -> Optional[List[ProductCardDict]]:
        """
        Obtém os cards de todos os produtos (ativos e bloqueados) cujo nome contém o texto.

        Args:
            name_product: Nome (ou parte dele) do produto a ser buscado.

        Returns:
            Optional[List[ProductCardDict]]: Cards encontrados, ou None se não houver resultado.

        Raises:
            DatabaseOperationError: Em erro do banco.
        """
        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_card WHERE nome_produto LIKE ?"
                values = (f"%{name_product}%",)

                cursor.execute(query, values)

                products = cursor.fetchall()

                if len(products) > 0:
                    return [row_to_product_card_dict(row=product) for product in products]
                else:
                    return None
                    
        except DatabaseError as e:
            raise DatabaseOperationError(f"Não foi possível localizar produtos com esse nome: {e}") from e # Erro personalizado para erro de banco de dados

    def get_active_product_cards_lower_minimum_balance(self) -> Optional[List[ProductCardDict]]:
        """
        Obtém os cards dos produtos ativos com saldo até 1,5x o saldo mínimo.

        O filtro ``saldo_atual <= saldo_min * 1.5`` cobre as faixas CRÍTICO e
        ALERTA de ``sort_level``. Produtos sem lote (``saldo_atual`` NULL) não
        entram, pois a comparação com NULL não é verdadeira no SQLite.

        Returns:
            Optional[List[ProductCardDict]]: Cards encontrados, ou None se não houver resultado.

        Raises:
            DatabaseOperationError: Em erro do banco.
        """

        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_card WHERE saldo_atual <= saldo_min * 1.5 AND ativo = 1"
                cursor.execute(query)

                products = cursor.fetchall()

                if len(products) > 0:
                    return [row_to_product_card_dict(row=product) for product in products]
                else:
                    return None
                    
        except DatabaseError as e:
            raise DatabaseOperationError(f"Não foi possível localizar produtos com saldo inferior ao saldo mínimo: {e}") from e # Erro personalizado para erro de banco de dados

## Funções auxiliares da aplicação
    def get_by_id(self, id: int) -> Optional[FullProductData]:
        """
        Obtém um produto da view ``products_information`` pelo ID.

        Args:
            id: ID do produto a ser obtido.

        Returns:
            Optional[FullProductData]: Produto encontrado.

        Raises:
            ProductNotFoundError: Se não houver produto com o ID na view.
            DatabaseOperationError: Em erro do banco.
        """
        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM products_information WHERE id_produto = ?"
                values = (id,)
                cursor.execute(query, values)
                product = cursor.fetchone()

                if product is None:
                    raise ProductNotFoundError(f"Produto com ID {id} não encontrado.")

                return row_to_full_product_data(cursor, product)
        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao obter produto por ID: {e}") from e # Erro personalizado para erro de banco de dados
            
    def sku_exists(self, cod_sku: int) -> bool:
        """
        Verifica se o código SKU existe, consultando ``get_by_cod_sku``.

        Args:
            cod_sku: Código SKU a ser verificado.

        Returns:
            bool: True se o código SKU existe, False caso contrário.
        """
        try:
            self.get_by_cod_sku(cod_sku=cod_sku)   
            return True
        except ProductNotFoundError:
            return False

    def has_balance(self, id: int) -> bool:
        """
        Verifica se o produto possui saldo, consultando a view ``saldo_produto``.

        Considera que há saldo sempre que a view retorna ao menos uma linha
        para o ID; o valor de ``saldo_atual`` não é verificado.

        Args:
            id: ID do produto a ser verificado.

        Returns:
            bool: True se a view retornar alguma linha para o produto, False caso contrário.

        Raises:
            DatabaseOperationError: Em erro do banco.
        """
        try:
            with get_connection(self._database_name) as cursor:
                query = "SELECT * FROM saldo_produto WHERE id_produto = ?"
                values = (id,)
                cursor.execute(query, values)
                saldo = cursor.fetchone()

                if saldo is None:
                    return False
                return True

        except DatabaseError as e:
            raise DatabaseOperationError(f"Erro ao verificar se o produto tem saldo: {e}") from e # Erro personalizado para erro de banco de dados