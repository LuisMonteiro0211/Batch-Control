"""
Módulo dos caminhos absolutos do projeto.

No desenvolvimento, raiz, dados e log ficam no repositório.
Na produção, os três ficam na pasta de dados do usuário.
Os caminhos não dependem do diretório atual.

Funções públicas:
    - get_path(): Caminhos padrão do modo atual (resultado em cache).
    - have_env_file(): Lê o ``.env`` e troca as pastas de dados e de log.
    - prepare_environment(): Cria as pastas do usuário no modo produção.
    - icon_path() e env_path(): Localizam os ícones e o ``.env``.

Observações:
    - ``get_path`` não lê o ``.env`` nem cria pastas. Isso cabe a
      ``have_env_file`` e a ``prepare_environment``.
"""

from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from os import environ, getenv
import sys
from enum import Enum

from dotenv import load_dotenv
from src.exceptions import BootloaderError
from src.settings import BatchMode, detect_run_mode

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
ICONS_DIR = SRC_DIR / "icons"
DATA_DIR = PROJECT_ROOT / "data"

class EnvName(Enum):
    """
    Nomes das variáveis de ambiente lidas por este módulo.

    Attributes:
        env_database_path: Pasta que substitui a de dados.
        env_log_path: Pasta que substitui a de log.
        env_config: Variável de controle; precisa valer 1 para as outras
            duas serem usadas.
    """

    env_database_path = "BATCH_CONTROL_DB"
    env_log_path = "BATCH_CONTROL_LOG"
    env_config = "BATCH_CONFIG"

@dataclass(frozen=True)
class BatchControlPath:
    """
    Conjunto de pastas usadas por uma execução.

    Attributes:
        root: Pasta raiz da aplicação.
        data_base: Pasta dos arquivos de dados, inclusive o banco.
        log: Pasta dos arquivos de log.
    """

    root: Path
    data_base: Path
    log: Path


def _is_frozen() -> bool:
    """
    Informa se o programa está empacotado como executável.

    Returns:
        bool: True quando ``sys.frozen`` é verdadeiro.
    """
    return getattr(sys, "frozen", False)


def _bundle_root() -> Path:
    """
    Retorna a pasta de onde saem os arquivos empacotados.

    No executável essa pasta é ``sys._MEIPASS``. No código-fonte é a
    raiz do repositório.

    Returns:
        Path: Pasta raiz do bundle ou do repositório.
    """
    if _is_frozen():
        return Path(getattr(sys, "_MEIPASS"))
    else:
        return Path(__file__).resolve().parent.parent


def _user_data_exe_dir() -> Path:
    """
    Retorna a pasta de dados do usuário para o modo produção.

    Usa ``XDG_DATA_HOME`` quando essa variável existe. Caso contrário,
    usa ``~/.local/share``.

    Returns:
        Path: Pasta ``BatchControlApp`` dentro dos dados do usuário.
    """
    base = Path(environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "BatchControlApp"


def _data_base_exe_dir() -> Path:
    """
    Retorna a pasta de dados do modo produção.

    Returns:
        Path: Subpasta ``data`` de ``_user_data_exe_dir``.
    """
    data_base_dir = _user_data_exe_dir()
    return data_base_dir / "data"


def _log_exe_dir() -> Path:
    """
    Retorna a pasta de log do modo produção.

    Returns:
        Path: Subpasta ``log`` de ``_user_data_exe_dir``.
    """
    log_dir = _user_data_exe_dir()
    return log_dir / "log"


def get_path_dev_mode() -> BatchControlPath:
    """
    Monta os caminhos usados quando o programa roda a partir do código-fonte.

    Returns:
        BatchControlPath: Raiz do repositório, ``data/`` e ``log/`` do projeto.
    """
    return BatchControlPath(
        root=PROJECT_ROOT,
        data_base=DATA_DIR,
        log=PROJECT_ROOT / "log",
    )


def get_path_prod_mode() -> BatchControlPath:
    """
    Monta os caminhos usados quando o programa roda como executável.

    Returns:
        BatchControlPath: Pastas de dados e de log do usuário.
    """
    return BatchControlPath(
        root=_user_data_exe_dir(),
        data_base=_data_base_exe_dir(),
        log=_log_exe_dir()
    )


def _ensure_app_dirs() -> None:
    """
    Cria as pastas da aplicação no modo produção.

    Usa os caminhos de ``get_path_prod_mode``. Pastas que já existem
    são mantidas.

    Raises:
        BootloaderError: Se o sistema operacional impedir a criação.
    """
    app_paths = get_path_prod_mode()

    try:
        for path in (app_paths.root, app_paths.data_base, app_paths.log):
            path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise BootloaderError("Não foi possível criar as pastas do projeto") from e


def prepare_environment() -> BatchMode:
    """
    Prepara as pastas da aplicação quando o modo é produção.

    Em desenvolvimento nenhuma pasta é criada.

    Returns:
        BatchMode: Modo detectado para esta execução.

    Raises:
        BootloaderError: Se a criação das pastas falhar no modo produção.
    """
    mode = detect_run_mode()
    if mode is BatchMode.PROD_MODE:
        _ensure_app_dirs()
    return mode


def icon_path(icon_file_name: str) -> Path:
    """
    Retorna o caminho absoluto de um ícone.

    Em desenvolvimento o arquivo fica em ``src/icons``. No executável
    empacotado o arquivo fica na raiz do bundle.

    Args:
        icon_file_name: Nome do arquivo da imagem de ícone.

    Returns:
        Path: Caminho para a imagem de ícone.
    """
    if _is_frozen():
        return _bundle_root() / icon_file_name
    return ICONS_DIR / icon_file_name

def env_path() -> Path:
    """
    Retorna o caminho esperado do arquivo ``.env``.

    Em desenvolvimento o arquivo fica na raiz do repositório. No
    executável fica na raiz do bundle. A existência não é verificada.

    Returns:
        Path: Caminho para o ``.env``.
    """
    if _is_frozen():
        return _bundle_root() / ".env"
    else:
        return PROJECT_ROOT / ".env"

def _normalize_path(path: str, env_name: str) -> Path:
    """
    Valida e normaliza o caminho de pasta informado em uma variável.

    Remove espaços das pontas e expande ``~``. A pasta precisa existir:
    ela não é criada aqui.

    Args:
        path: Valor lido da variável de ambiente.
        env_name: Nome da variável, citado nas mensagens de erro.

    Returns:
        Path: Caminho absoluto de uma pasta existente.

    Raises:
        BootloaderError: Se o valor estiver em branco, se ``~`` não puder
            ser expandido, se o caminho for relativo ou se não for uma
            pasta existente.
    """

    if path.strip():
        normalized = Path(path.strip())

        try:
            normalized = normalized.expanduser()

        except RuntimeError as e:
            raise BootloaderError(
                f"Caminho informado inválido {e}"
            )
        
    else:
        raise BootloaderError(
            f"Favor informar uma caminho válido."
        )

    if not normalized.is_absolute():
        raise BootloaderError(
            f"{env_name} deve ser um caminho absoluto. Valor recebido: {path}"
        )

    if not normalized.is_dir():
        raise BootloaderError(
            f"{env_name} deve ser um diretório válido. Verificar o caminho informado {path}"
        )

    return normalized


def _replace_path(current_path: BatchControlPath) -> BatchControlPath:
    """
    Troca as pastas de dados e de log pelas variáveis de ambiente.

    Lê ``BATCH_CONTROL_DB`` e ``BATCH_CONTROL_LOG``. Variável ausente ou
    vazia mantém a pasta atual. ``root`` nunca muda.

    Args:
        current_path: Caminhos usados como base.

    Returns:
        BatchControlPath: Cópia com as trocas, ou o próprio
            ``current_path`` se nenhuma variável estiver preenchida.

    Raises:
        BootloaderError: Se algum caminho for recusado por
            ``_normalize_path``.
    """
    database_path = getenv(
        EnvName.env_database_path.value, 
        None)
    log_path = getenv(
        EnvName.env_log_path.value,
        None
    )

    new_paths = current_path
    if database_path:
        database_path = _normalize_path(
            path=database_path,
            env_name=EnvName.env_database_path.value
        )
        new_paths = replace(
            new_paths,
            data_base=Path(database_path)
        )
    if log_path:
        log_path = _normalize_path(
            path=log_path,
            env_name=EnvName.env_log_path.value
        )
        new_paths = replace(
            new_paths,
            log=Path(log_path)
        )

    return new_paths

def _build_paths() -> BatchControlPath:
    """
    Escolhe os caminhos padrão conforme o modo de execução.

    Não lê variáveis de configuração; as trocas de pasta são feitas por
    ``have_env_file``.

    Returns:
        BatchControlPath: Caminhos de produção ou de desenvolvimento.
    """
    if detect_run_mode() is BatchMode.PROD_MODE:
        return get_path_prod_mode()
    return get_path_dev_mode()


def _value_is_valid(value: str) -> bool:
    """
    Valida o valor de ``BATCH_CONFIG``.

    Args:
        value: Texto lido da variável.

    Returns:
        bool: Sempre True; valor inválido lança exceção em vez de
            retornar False.

    Raises:
        BootloaderError: Se o valor não for inteiro ou for diferente de 1,
            inclusive ``"0"``.
    """
    
    try:
        new_value = int(value)
    
        if not new_value == 1:
            raise BootloaderError(
                f"O valor da variável para ativar deve ser 1. Valor informado: {value}"
        )

        return True 

    except ValueError as e:
        raise BootloaderError(
            f"Favor informar o número 1 para ativar as configurações de ambiente. Valor informado: {value}"
        )


def have_env_file(current_path: BatchControlPath):
    """
    Carrega o ``.env`` e aplica as pastas configuradas nele.

    Variáveis já definidas no ambiente têm prioridade sobre as do arquivo.
    A falta do arquivo não gera erro por si só: o que é exigido é a
    variável ``BATCH_CONFIG``, venha ela do arquivo ou do ambiente.

    Args:
        current_path: Caminhos padrão que podem ser substituídos.

    Returns:
        BatchControlPath: Caminhos após as trocas. São iguais aos recebidos
            quando nenhuma pasta foi informada.

    Raises:
        BootloaderError: Se ``BATCH_CONFIG`` não existir ou não valer 1
            (``"0"`` também é recusado), ou se uma pasta informada for
            inválida.
    """
    load_dotenv(str(env_path()))

    value_env_config = getenv(
        EnvName.env_config.value,
        False
    )

    if isinstance(value_env_config, str):
        have_env_config = _value_is_valid(value_env_config)

    else:
        raise BootloaderError(
            f"Não foi encontrado a variável de controle {EnvName.env_config.value}. Favor verificar arquivo .env"
        )

    if have_env_config:
        new_paths = _replace_path(
            current_path=current_path
        )

        return new_paths
        

@lru_cache(maxsize=1)
def get_path() -> BatchControlPath:
    """
    Retorna os caminhos padrão da execução atual.

    O resultado fica em cache: mudanças posteriores no ambiente só valem
    depois de ``get_path.cache_clear()``.

    Returns:
        BatchControlPath: Caminhos montados por ``_build_paths``.
    """
    return _build_paths()