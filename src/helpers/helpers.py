"""
Funções auxiliares de conversão, validação e comparação de dados.

Conversões: linhas do SQLite → TypedDicts do repositório → DTOs.
Validações e sanitização: usadas pelos forms de produto.
Comparação: ``diff_product_dto`` gera a lista de alterações para o UPDATE.
"""

from re import I
from src.dtos import ProductCardDTO
from src.exceptions.exceptions import InvalidDateError
from src.dtos.product_dto import ProductDTO
from typing import Any, List, Tuple
from datetime import date, datetime
from dataclasses import fields
from src.repository.types_repository import FullProductData, ProductCardDict
from typing import List

def row_to_full_product_data(cursor: Any, row: tuple[Any, ...]) -> FullProductData:
    """
    Converte uma linha retornada pelo SQLite (tuple) em dicionário FullProductData.

    As chaves são os nomes das colunas informados por ``cursor.description``.

    Args:
        cursor: Cursor usado na consulta (fornece os nomes das colunas).
        row: Tupla retornada por fetchone ou item de fetchall.

    Returns:
        FullProductData: Objeto FullProductData com os valores da linha.
    """
    columns = [column[0] for column in cursor.description]
    return FullProductData(**dict(zip(columns, row)))

def current_balance_from_db(saldo_atual: int | None) -> int:
    """
    Normaliza o saldo atual vindo do banco para exibição e cálculo de nível de estoque.

    Produtos recém-cadastrados podem ter ``saldo_atual`` NULL na view; nesse caso
    tratamos como zero.

    Args:
        saldo_atual: Valor da coluna saldo_atual ou None.

    Returns:
        int: Saldo atual como inteiro (0 quando None).
    """
    return 0 if saldo_atual is None else int(saldo_atual)


def row_to_product_card_dict(row: tuple[Any, ...]) -> ProductCardDict:
    """
    Converte uma linha da view ``products_card`` (tuple) em dicionário ProductCardDict.

    A conversão é posicional e espera as colunas na ordem: id_produto,
    cod_sku, nome_produto, empresa, saldo_min, ativo, saldo_atual. A coluna
    ``cod_sku`` vira a chave ``codigo_sku``.

    Args:
        row: Tupla retornada por fetchone ou item de fetchall.

    Returns:
        ProductCardDict: Objeto ProductCardDict com os valores da linha.
    """
    (id_produto, cod_sku, nome_produto, empresa, saldo_min, saldo_atual, ativo) = row

    return ProductCardDict(
        id_produto=id_produto,
        codigo_sku=cod_sku,
        nome_produto=nome_produto,
        empresa=empresa,
        saldo_min=saldo_min,
        saldo_atual=saldo_atual,
        ativo=ativo
    )

def dict_to_product_dto(product: FullProductData) -> ProductDTO:
    """
    Converte um dicionário de produto para um objeto ProductDTO.

    As datas do banco (``%Y-%m-%d %H:%M:%S``) são convertidas para datetime.

    Args:
        product: Dicionário com os dados do produto (view products_information).

    Returns:
        ProductDTO: Objeto ProductDTO com os valores do dicionário.
    """
    return ProductDTO(
        name=str(product["nome_produto"]),
        minimun_balance=int(product["saldo_min"]),
        product_firm=str(product.get("empresa", "")),
        product_code_chb=int(product["cod_sku"]),
        consumption_monthly=float(product.get("consumo_mensal", 0.0)),
        product_status=int(product["ativo"]),
        id=int(product["id_produto"]),
        created_at=datetime.strptime(product["data_cadastro"], "%Y-%m-%d %H:%M:%S"),
        updated_at=datetime.strptime(product["data_atualizacao"], "%Y-%m-%d %H:%M:%S"),
    )

def dict_to_product_card_dto(product: ProductCardDict) -> ProductCardDTO:
    """
    Converte um dicionário de card de produto para um objeto ProductCardDTO.

    O saldo atual NULL vira 0 e ``stock_level`` fica None; o ProductService
    preenche o nível de estoque depois com ``dataclasses.replace``.

    Args:
        product: Dicionário com os dados do card (view products_card).

    Returns:
        ProductCardDTO: Objeto ProductCardDTO com os valores do dicionário.
    """
    return ProductCardDTO(
        product_id=int(product.get("id_produto")),
        product_code_chb=int(product["codigo_sku"]),
        product_name=str(product["nome_produto"]),
        product_firm=str(product["empresa"]),
        minimun_balance=int(product["saldo_min"]),
        current_balance=current_balance_from_db(product["saldo_atual"]),
        status=int(product.get("ativo")),
        stock_level=None,
    )


def is_number(value: str) -> bool:
    """
    Verifica se um valor pode ser convertido com ``float()``.

    Aceita inteiros e decimais (ex.: "10", "1.5"). Apenas ValueError é
    tratado; um valor None, por exemplo, lança TypeError.

    Args:
        value: Valor a ser verificado.

    Returns:
        bool: True se o valor é numérico, False caso contrário.
    """
    
    try:
        float(value)
        return True
    except ValueError:
        return False

def is_valid_string(value: str) -> bool:
    """
    Verifica se um valor é uma string não vazia (ignorando espaços).

    Inteiros retornam False; outros tipos sem ``strip`` lançam AttributeError.

    Args:
        value: Valor a ser verificado.

    Returns:
        bool: True se o valor tem conteúdo além de espaços, False caso contrário.
    """
    if isinstance(value, int):
        return False

    return bool(value.strip())

def sanitize_string(value: str) -> str:
    """
    Remove espaços das extremidades e converte o texto para maiúsculas.

    Args:
        value: Valor a ser sanitizado.

    Returns:
        str: Valor sanitizado.
    """
    return value.strip().upper()

def sanitize_date(value: str) -> str:
    """
    Converte uma data de ``DD/MM/AAAA`` para ``AAAA-MM-DD``.

    Ainda não é usada pela aplicação (reservada ao cadastro de lotes).

    Args:
        value: Data no formato ``DD/MM/AAAA``.

    Returns:
        str: Data no formato ``AAAA-MM-DD``.

    Raises:
        InvalidDateError: Se a data for inválida ou posterior à data atual.
    """
    try:
        date = datetime.strptime(value, "%d/%m/%Y")
        if date > datetime.now():
            raise InvalidDateError(f"A data {value} é maior que a data atual {datetime.now().strftime('%d/%m/%Y')}" )
        return date.strftime("%Y-%m-%d")
    except ValueError as e:
        raise InvalidDateError(f"A data {value} é inválida: {e}") from e

def diff_product_dto(product_old: ProductDTO, product_new: ProductDTO) -> List[Tuple[str, Any]]:

    """
    Compara dois ProductDTO e lista os campos editáveis que foram alterados.

    Só considera name, minimun_balance, product_firm e product_status. Cada
    alteração vira uma tupla (nome da coluna no banco, novo valor), no
    formato esperado por ``ProductRepository.update``.

    Args:
        product_old: Produto original.
        product_new: Produto editado.

    Returns:
        List[Tuple[str, Any]]: Alterações na ordem de declaração dos campos do
        DTO; lista vazia quando não há diferença.
    """
    EDITABLE_FIELDS = [
        "name",
        "minimun_balance",
        "product_firm",
        "product_status"
    ]

    DATABASE_COLUMNS = {
        "name": "nome_produto",
        "minimun_balance": "saldo_min",
        "product_firm": "empresa",
        "product_status": "ativo"
    }

    diff_list: List[Tuple[str, Any]]= []

    for field in fields(product_old):
        if field.name not in EDITABLE_FIELDS:
            continue

        else:
            old_value = getattr(product_old, field.name) # lê o atributo pelo nome (string) do campo
            new_value = getattr(product_new, field.name)

            if old_value != new_value:
                tuple_to_update: Tuple[str, Any] = (DATABASE_COLUMNS[field.name], new_value)
                diff_list.append(tuple_to_update)

    return diff_list

