"""
Exceções customizadas do Batch-Control.

Hierarquia:
    BatchControlError              → base de todas as exceções do projeto
    ├── NoChangesError             → edição sem alterações
    ├── ValidationError            → dados inválidos (forms/service)
    │   ├── InvalidDateError
    │   └── NoSearchValueError     (declarada, ainda não lançada)
    ├── RepositoryError            → camada de dados
    │   ├── ProductNotFoundError
    │   ├── DuplicateSkuError
    │   ├── DatabaseOperationError
    │   ├── DeleteProductError
    │   └── UpdateProductError
    ├── ProductHasBalanceError     → regra de negócio de saldo
    └── BootloaderError            → falha na inicialização

Uso típico no repositório (traduz o erro do SQLite para o domínio):
    try:
        cursor.execute(query, values)
    except IntegrityError as e:
        raise DuplicateSkuError(entity.cod_sku) from e

Uso típico no controller (exibe a mensagem ao usuário):
    try:
        self._product_service.create_product(product_dto=dto)
    except DuplicateSkuError as e:
        FactoryInteractionWindow.error_window(master=frame, message=str(e))
"""


class BatchControlError(Exception):
    """Exceção base do projeto. Use para capturar qualquer erro da aplicação."""

    pass

class NoChangesError(BatchControlError):
    """Não há alterações para salvar em uma edição."""

    pass

class ValidationError(BatchControlError):
    """Dados inválidos detectados antes de chegar ao banco (forms/service)."""

    pass


class RepositoryError(BatchControlError):
    """Erros da camada de acesso a dados (repositórios)."""

    pass

class DeleteProductError(RepositoryError):
    """A exclusão de um produto não retornou resultado do repositório."""

    pass

class UpdateProductError(RepositoryError):
    """A atualização de um produto não retornou resultado do repositório."""

    pass


class ProductNotFoundError(RepositoryError):
    """Nenhum produto corresponde à consulta realizada."""

    pass


class DuplicateSkuError(RepositoryError):
    """
    Tentativa de gravar um ``cod_sku`` que já existe.

    Args:
        cod_sku: Código que causou o conflito; fica disponível em ``self.cod_sku``.
    """

    def __init__(self, cod_sku: int) -> None:
        self.cod_sku = cod_sku
        super().__init__(f"O código SKU {cod_sku} já está cadastrado.")


class DatabaseOperationError(RepositoryError):
    """Falha inesperada ao executar uma operação no banco."""

    pass


class InvalidDateError(ValidationError):
    """Data em formato inválido ou posterior à data atual."""

    pass


class ProductHasBalanceError(BatchControlError):
    """Operação bloqueada porque o produto possui saldo (ex.: exclusão)."""

    pass

class BootloaderError(BatchControlError):
    """Falha durante a inicialização da aplicação (Loader)."""

    pass

class NoSearchValueError(ValidationError):
    """Não há valor para buscar. Declarada, mas ainda não é lançada no código."""

    pass