"""
Pacote de inicialização da aplicação.

Reúne o Loader, executado pela splash, e as estruturas que ele preenche
(AppContext, AppServices e DashboardData).
"""

from .loader import Loader
from .app_service import AppServices
from .dashboard_data import DashboardData
from .app_context import AppContext