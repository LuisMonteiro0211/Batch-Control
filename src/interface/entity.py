"""Módulo da interface abstrata de CRUD implementada pelos repositórios."""

from abc import ABC, abstractmethod
from typing import Any, Optional
from typing import List, Tuple


class Entity(ABC):
    """Contrato mínimo de CRUD que todo repositório deve implementar."""

    @abstractmethod
    def create(self, entity: Any) -> Optional[int]:
        """Persiste uma nova entidade e retorna o ID gerado."""
        pass

    @abstractmethod
    def update(self, id: int, list_to_update: List[Tuple[str, Any]]) -> None:
        """Atualiza a entidade com os pares (coluna, valor) informados."""
        pass

    @abstractmethod
    def delete(self, id: int) -> None:
        """Remove a entidade com o ID informado."""
        pass

    @abstractmethod
    def get_all(self) -> List[Any]:
        """Retorna todas as entidades."""
        pass

    @abstractmethod
    def get_by_id(self, id: int) -> Any:
        """Retorna a entidade com o ID informado."""
        pass
