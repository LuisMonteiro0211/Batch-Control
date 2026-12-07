"""
Módulo de DTO de lote.

Define a estrutura imutável para transporte de dados de lotes. Por
enquanto só é produzida pelo formulário NewBatchFrame; ainda não há
service nem repository de lotes.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class BatchDTO:
    """
    Dados de um lote digitados no formulário de cadastro.

    Todos os campos de negócio são strings, exatamente como coletados dos
    campos de entrada. Os campos opcionais (id, created_at, updated_at) são
    reservados para lotes já existentes no banco.
    """

    batch: str
    code_chb: str
    manufacturer_date: str
    expiration_date: str
    product_firm: str
    product: str
    quantity: str
    nf: str

    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
