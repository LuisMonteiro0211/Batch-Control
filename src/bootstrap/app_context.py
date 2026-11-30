"""Módulo do contexto da aplicação montado durante a inicialização."""

from dataclasses import dataclass, field
from src.bootstrap.app_service import AppServices
from src.bootstrap.dashboard_data import DashboardData
from typing import Optional

@dataclass
class AppContext:
    """
    Contexto compartilhado entre a inicialização e a GUI.

    Preenchido pelo Loader e repassado ao BatchControlApp.

    Attributes:
        services: Serviços da aplicação; None até o Loader conectar ao banco.
        dashboard_data: Dados pré-carregados exibidos ao abrir as telas.
    """

    services: Optional[AppServices] = None
    dashboard_data: DashboardData = field(default_factory=DashboardData)