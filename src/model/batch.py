from dataclasses import dataclass
from typing import Optional
from datetime import datetime
@dataclass(frozen=True)
class Batch:
    cod_produto: int
    lote: str
    nota_fiscal: int
    data_fabricacao: datetime
    data_validade: datetime
    quantidade_entrada: int

    id_lote: Optional[int] = None
    data_cadastro: Optional[datetime] = None
    data_atualizacao: Optional[datetime] = None
