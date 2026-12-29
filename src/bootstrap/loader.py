"""
Módulo do carregador (Loader) executado pela tela de splash.

Instancia repositório e serviços, carrega os dados iniciais e informa o
progresso de cada etapa por callback.
"""

from typing import List
from src.bootstrap.app_context import AppContext
from src.bootstrap.app_service import AppServices
from src.exceptions import BootloaderError
from src.interface import LoaderProgressProtocol
from src.service.product_service import ProductService
from src.repository.product_repository import ProductRepository
from src.dtos.product_dto import ProductCardDTO
from src.paths import have_env_file, prepare_environment, BatchControlPath

# Banco usado pela aplicação. Hoje aponta para o banco de testes, que é o
# único em data/ que possui as views exigidas pelo ProductRepository.
DATABASE_NAME = "test_batch_control.db"
class Loader:
    """
    Executa, em sequência, as etapas de inicialização da aplicação.

    Args:
        on_progress: Callback chamado antes de cada etapa com a mensagem a
            exibir e o progresso (0 a 1) ao fim dela.
        batch_control_path: Caminhos padrão da execução. Só
            ``_env_configs`` os altera; o repositório ainda não os usa.
    """

    def __init__(self, on_progress: LoaderProgressProtocol, 
        batch_control_path: BatchControlPath) -> None:
        self._on_progress: LoaderProgressProtocol = on_progress
        self.context: AppContext = AppContext()
        self.batch_control_path: BatchControlPath = batch_control_path

    def run(self) -> AppContext:
        """
        Executa as etapas de inicialização em ordem.

        Etapas:
            1. Instancia ProductRepository e ProductService (a conexão com o
               banco só é aberta nas consultas).
            2. Carrega os cards de produtos com estoque baixo.
            3. Define a lista de lotes a vencer (ainda vazia).
            4. Verifica se os serviços necessários à interface existem.

        ``_make_dir`` e ``_env_configs`` ainda não fazem parte da sequência:
        as pastas não são criadas e o ``.env`` não é lido na inicialização.

        Returns:
            AppContext: Contexto preenchido com serviços e dados do dashboard.

        Raises:
            BootloaderError: Se os serviços não tiverem sido carregados.
            BatchControlError: Erros das camadas inferiores são propagados
                (ex.: ProductNotFoundError quando não há produtos com
                estoque baixo).
        """
        steps = [
            ("Conectando ao banco...", self._step_connect),
            ("Carregando produtos...", self._step_load_cards_low_stock),
            ("Carregando lotes...", self._step_load_batches),
            ("Preparando interface...", self._step_prepare_interface)
        ]
        

        total_steps = len(steps)

        for index, (message, step_function) in enumerate(steps):
            progress = (index +1) / total_steps
            self._on_progress(message, progress)
            step_function()

        return self.context

    def _make_dir(self):
        """Cria as pastas do usuário no modo produção; ainda não é chamado por ``run``."""
        prepare_environment()

    def _env_configs(self):
        """Aplica as pastas do ``.env`` aos caminhos; ainda não é chamado por ``run``."""
        env_file = have_env_file(
            current_path=self.batch_control_path
        )

        if env_file:
            self.batch_control_path = env_file

    def _step_connect(self):
        """Cria o repositório e o serviço de produtos e registra no contexto."""
        product_repository = ProductRepository(database_name=DATABASE_NAME)
        product_service = ProductService(product_repository=product_repository)

        self.context.services = AppServices(product=product_service) #Preparando o contexto para a aplicação

    def _step_load_cards_low_stock(self):
        """Carrega os cards de produtos com estoque baixo para o dashboard."""
        if not self.context.services:
            raise BootloaderError("Serviços não foram carregados.")

        if not self.context.services.product:
            raise BootloaderError("Serviço de produtos não foi carregado.")

        products_lower_minimum_balance: List[ProductCardDTO] = self.context.services.product.get_cards_low_stock()
        self.context.dashboard_data.low_stock_products = products_lower_minimum_balance
        
    def _step_load_batches(self):
        """Etapa reservada aos lotes; por enquanto apenas define uma lista vazia."""
        self.context.dashboard_data.expiring_batches = []

    def _step_prepare_interface(self):
        """Valida que o serviço de produtos está disponível para a interface."""
        if self.context.services is None:
            raise BootloaderError("Serviços não foram carregados.")

        if self.context.services.product is None:
            raise BootloaderError("Serviço de produtos não foi carregado.")