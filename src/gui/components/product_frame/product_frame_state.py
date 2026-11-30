"""Módulo do estado do formulário exibido na tela de produtos."""

from enum import Enum

class ProductFrameState(Enum):
    """
    Formulário ativo no ProductFrame: cadastro (NEW_PRODUCT) ou edição (EDIT_PRODUCT).
    """
    NEW_PRODUCT = "new_product"
    EDIT_PRODUCT = "edit_product"