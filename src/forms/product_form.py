"""
Módulo de validação e construção dos DTOs de produto a partir dos dados
brutos (strings) coletados nos formulários da GUI.

Funções públicas:
    - build_product_create_dto(): Valida o cadastro e monta um ProductCreateDTO.
    - build_edit_product_dto(): Valida a edição e monta um novo ProductDTO.
"""

from dataclasses import replace
from src.dtos.product_dto import ProductCreateDTO, ProductDTO
from typing import Any, Dict, List
from src.forms.product_form_types import EditProductRawData, NewProductRawData
from src.exceptions.exceptions import ValidationError
from src.helpers.helpers import is_number, is_valid_string, sanitize_string


# Campos do cadastro que devem conter valores numéricos.
NUMBER_FIELDS = ["saldo_min", "cod_sku", "consumo_mensal"]


def build_product_create_dto(raw_data: NewProductRawData) -> ProductCreateDTO:
    """
    Valida os campos do formulário de cadastro e constrói um ProductCreateDTO.

    Campos numéricos são validados com ``is_number`` e os de texto com
    ``is_valid_string``. Textos são sanitizados (``strip`` + maiúsculas) e o
    produto é criado sempre ativo (``product_status=1``).

    Args:
        raw_data: Valores brutos do formulário. Chaves esperadas:
            nome_produto, saldo_min, empresa, cod_sku e consumo_mensal.

    Returns:
        ProductCreateDTO validado e sanitizado, pronto para o ProductService.

    Raises:
        ValidationError: Se algum campo obrigatório estiver ausente ou inválido.
    """
    required_fields: List[str] = [
        "nome_produto",
        "saldo_min",
        "empresa",
        "cod_sku",
        "consumo_mensal",
    ]

    for name_field in required_fields:
        value = raw_data.get(name_field, "")

        if name_field in NUMBER_FIELDS:
            if not is_number(value=value):
                raise ValidationError(f"O campo {name_field} deve ser um número!")

        else:
            if not is_valid_string(value=value):
                raise ValidationError(f"O campo {name_field} deve ser uma string válida!")

    return ProductCreateDTO(
        name=sanitize_string(value=raw_data["nome_produto"]),
        minimun_balance=int(raw_data["saldo_min"]),
        product_firm=sanitize_string(value=raw_data["empresa"]),
        product_code_chb=int(raw_data["cod_sku"]),
        consumption_monthly=float(raw_data["consumo_mensal"]),
        product_status=1,
    )

def build_edit_product_dto(raw_data_edit: EditProductRawData, original_product_dto: ProductDTO) -> ProductDTO:
    """
    Constrói uma nova versão do ProductDTO mesclando valores editados com os originais.

    Apenas nome, empresa, saldo mínimo e status são editáveis. O status vira
    1 quando ``ativo == "Ativo"`` e 0 em qualquer outro caso.

    Args:
        raw_data_edit: Valores brutos coletados do formulário de edição.
        original_product_dto: ProductDTO original a ser editado.

    Returns:
        ProductDTO com os campos editáveis atualizados; demais campos herdados do original.

    Raises:
        ValidationError: Se nome ou empresa forem vazios/inválidos ou se o
            saldo mínimo não for numérico.
    """
    # Validações dos campos editáveis
    if not is_valid_string(value=raw_data_edit["nome_produto"]):
        raise ValidationError("O campo Nome do Produto deve ser uma string válida!")
    
    if not is_valid_string(value=raw_data_edit["empresa"]):
        raise ValidationError("O campo Empresa deve ser uma string válida!")

    if not is_number(raw_data_edit["saldo_min"]):
        raise ValidationError("O campo Saldo Mínimo deve ser um número!")

    return replace(
        original_product_dto,
        name=sanitize_string(value=raw_data_edit["nome_produto"]),
        product_firm=sanitize_string(value=raw_data_edit["empresa"]),
        minimun_balance=int(raw_data_edit["saldo_min"]),
        product_status=1 if raw_data_edit["ativo"] == "Ativo" else 0,
    )
