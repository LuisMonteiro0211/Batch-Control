"""
Módulo de serviço de produtos.

Encapsula a lógica de negócio de produtos, delegando persistência
ao ProductRepository e convertendo os dicionários retornados em DTOs.
"""

from dataclasses import replace
from typing import List, Optional
from src.dtos.product_dto import ProductDTO, ProductCardDTO, ProductCreateDTO
from src.exceptions import (DuplicateSkuError, ProductHasBalanceError, NoChangesError, DatabaseOperationError, ProductNotFoundError, ValidationError, DeleteProductError, UpdateProductError)
from src.helpers.helpers import (
    current_balance_from_db,
    dict_to_product_card_dto,
    dict_to_product_dto,
    diff_product_dto,
)
from src.model.product import Product
from src.model.stock_level import sort_level
from src.repository.product_repository import ProductRepository


class ProductService:
    """
    Serviço de produtos com operações CRUD e consultas de dashboard.

    Args:
        product_repository: Repositório responsável pelo acesso ao banco.
    """

    def __init__(self, product_repository: ProductRepository) -> None:
        self._product_repository = product_repository

    def create_product(self, product_dto: ProductCreateDTO) -> int:
        """
        Cria um novo produto após validar unicidade do código SKU.

        Converte o DTO no modelo Product (sempre ativo) e o envia ao repositório.

        Args:
            product_dto: Dados do produto a ser criado.

        Returns:
            ID do produto criado no banco.

        Raises:
            DuplicateSkuError: Se o código SKU já existir.
            DatabaseOperationError: Se o repositório não retornar o ID ou falhar.
        """
        if self._product_repository.sku_exists(product_dto.product_code_chb):
            raise DuplicateSkuError(product_dto.product_code_chb)

        product = Product(
            nome_produto=product_dto.name,
            empresa=product_dto.product_firm,
            saldo_min=product_dto.minimun_balance,
            cod_sku=product_dto.product_code_chb,
            consumo_mensal=product_dto.consumption_monthly,
        )

        new_product_id = self._product_repository.create(entity=product)

        if new_product_id is not None:
            return new_product_id
        else:
            raise DatabaseOperationError("Erro ao criar produto.")

    def delete_product(self, id_produto: int) -> None:
        """
        Remove um produto do banco, desde que ``has_balance`` retorne False.

        Args:
            id_produto: ID do produto a ser removido.

        Raises:
            ProductHasBalanceError: Se o repositório indicar que o produto possui saldo.
            DeleteProductError: Se o repositório retornar None.
            DatabaseOperationError: Em erro do banco.
        """
        saldo_produto = self._product_repository.has_balance(id=id_produto)  # Futura chamada do repo de lote

        if saldo_produto:
            raise ProductHasBalanceError(
                f'Não é possível deletar o produto com ID {id_produto} pois ele possui saldo ativo.'
            )
        else:
            delete_product_result = self._product_repository.delete(id=id_produto)

            if delete_product_result is None:
                raise DeleteProductError(f"Erro ao deletar produto com ID {id_produto}.")

    def update_product(self, original_product_dto: ProductDTO, edited_product_dto: ProductDTO) -> None:
        """
        Persiste apenas os campos editáveis que mudaram entre as duas versões.

        Args:
            original_product_dto: Produto como estava antes da edição.
            edited_product_dto: Produto com os valores editados.

        Raises:
            NoChangesError: Se nenhum campo editável mudou.
            UpdateProductError: Se o repositório retornar None.
            DuplicateSkuError: Em violação de integridade no banco.
            DatabaseOperationError: Em erro do banco.
        """
        # Lista de alterações no formato (coluna, valor)
        diff_list = diff_product_dto(
            product_old=original_product_dto,
            product_new=edited_product_dto
        )

        #Verifica se a lista de alterações está vazia
        if len(diff_list) == 0:
            raise NoChangesError("Não há alterações para salvar.")

        else:
            #Chama o repositório para atualizar o produto
            if original_product_dto.id is not None:
                update_product_result = self._product_repository.update(
                    id=original_product_dto.id,
                    list_to_update=diff_list
                )

                if update_product_result is None:
                    raise UpdateProductError(f"Erro ao atualizar produto com ID {original_product_dto.id}.")

    def get_cards_low_stock(self) -> List[ProductCardDTO]:
        """
        Retorna os cards de produtos ativos com saldo até 1,5x o mínimo.

        Cada card recebe o nível de estoque calculado por ``sort_level``.

        Returns:
            Lista de ProductCardDTO prontos para exibição na tabela do dashboard.

        Raises:
            ProductNotFoundError: Se nenhum produto se encaixar no filtro.
            DatabaseOperationError: Em erro do banco.
        """
        cards_low_stock = self._product_repository.get_active_product_cards_lower_minimum_balance()

        if cards_low_stock is not None:
            return [
                replace(
                    dict_to_product_card_dto(product=product),
                    stock_level=sort_level(
                        current_stock=current_balance_from_db(product["saldo_atual"]),
                        min_stock=int(product["saldo_min"]),
                    ),
                ) for product in cards_low_stock
            ]
        else:
            raise ProductNotFoundError("Não há produtos com saldo inferior ao saldo mínimo.")

    def get_all_product_cards_by_name(self, name_product: str) -> List[ProductCardDTO]:
        """
        Retorna cards de todos os produtos com o nome informado, inclusive os bloqueados.

        Args:
            name_product: Nome (ou parte dele) do produto a ser buscado.

        Returns:
            Lista de ProductCardDTO prontos para exibição na tabela do dashboard.

        Raises:
            ProductNotFoundError: Se nenhum produto for encontrado com o nome informado.
        """
        list_products_cards_dict = self._product_repository.get_all_product_cards_by_name(name_product=name_product)
        
        if list_products_cards_dict is not None:
            return [
                replace(
                    dict_to_product_card_dto(product=product),
                    stock_level=sort_level(
                        current_stock=current_balance_from_db(product["saldo_atual"]),
                        min_stock=int(product["saldo_min"]),
                    ),
                ) for product in list_products_cards_dict
            ]
        else:
            raise ProductNotFoundError("Produto não encontrado pelo nome.")


    def get_product_cards_by_name(self, name_product: str) -> List[ProductCardDTO]:     
        """
        Retorna cards apenas dos produtos ativos com o nome informado.

        Args:
            name_product: Nome (ou parte dele) do produto a ser buscado.

        Returns:
            Lista de ProductCardDTO prontos para exibição na tabela do dashboard.

        Raises:
            ValidationError: Se o nome do produto for vazio.
            ProductNotFoundError: Se nenhum produto ativo for encontrado com o nome informado.
        """
        if not name_product:
            raise ValidationError("Nome do produto não pode ser vazio.")

        else:
            list_products_cards_dict = self._product_repository.get_product_cards_by_name(name_product=name_product)

            if list_products_cards_dict is not None:
                return [
                    replace(
                    dict_to_product_card_dto(product=product),
                    stock_level=sort_level(
                        current_stock=current_balance_from_db(product["saldo_atual"]),
                        min_stock=int(product["saldo_min"]),
                    ),
                ) for product in list_products_cards_dict
            ]

            else:
                    raise ProductNotFoundError("Produto não encontrado pelo nome.")
                
    def get_product_by_id(self, id_produto: int) -> ProductDTO:
        """
        Busca um produto pelo ID e converte para DTO.

        Args:
            id_produto: ID do produto no banco.

        Returns:
            ProductDTO com os dados completos do produto.

        Raises:
            ProductNotFoundError: Se o produto não for encontrado.
            DatabaseOperationError: Em erro do banco.
        """
        product = self._product_repository.get_by_id(id=id_produto)
        if product is None:
            raise ProductNotFoundError(f"Produto com ID {id_produto} não encontrado.")
            
        return dict_to_product_dto(product=product)

    def has_balance(self, id_produto: int) -> bool:
        """
        Verifica se o produto possui saldo (delegado ao repositório).

        Args:
            id_produto: ID do produto a ser verificado.

        Returns:
            bool: True se o produto possui saldo ativo, False caso contrário.
        """
        return self._product_repository.has_balance(id=id_produto)