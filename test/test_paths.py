"""Testes dos retornos possíveis em torno de ``_build_paths``.

Cada cenário isola o ``.env`` e as variáveis de ambiente para que o
arquivo real do repositório não altere o resultado.
"""

from __future__ import annotations

import os
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from src.exceptions import BootloaderError
from src.paths import (
    DATA_DIR,
    ICONS_DIR,
    PROJECT_ROOT,
    BatchControlPath,
    _build_paths,
    _bundle_root,
    _normalize_path,
    _replace_path,
    env_path,
    get_path,
    get_path_dev_mode,
    get_path_prod_mode,
    icon_path,
    prepare_environment,
)
from src.settings import BatchMode, detect_run_mode


ENV_KEYS = (
    "BATCH_CONFIG",
    "BATCH_CONTROL_DB",
    "BATCH_CONTROL_LOG",
    "BATCH_CONTROL_ENV",
    "XDG_DATA_HOME",
)


@pytest.fixture
def isolated_paths(monkeypatch, tmp_path):
    """Aponta ``env_path`` para um ``.env`` vazio e limpa as variáveis.

    ``load_dotenv`` grava direto em ``os.environ``, fora do monkeypatch.
    Por isso o fixture restaura as chaves no teardown.
    """
    saved = {key: os.environ.get(key) for key in ENV_KEYS}
    env_file = tmp_path / ".env"
    env_file.write_text("", encoding="utf-8")
    monkeypatch.setattr("src.paths.env_path", lambda: env_file)
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    get_path.cache_clear()
    yield env_file
    get_path.cache_clear()
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _dev_defaults() -> BatchControlPath:
    return BatchControlPath(
        root=PROJECT_ROOT,
        data_base=DATA_DIR,
        log=PROJECT_ROOT / "log",
    )


def _prod_defaults(base: Path) -> BatchControlPath:
    root = base / "BatchControlApp"
    return BatchControlPath(
        root=root,
        data_base=root / "data",
        log=root / "log",
    )


class TestDefaultsWithoutEnvOverride:
    def test_dev_mode_returns_repository_paths(self, isolated_paths):
        result = _build_paths()

        assert detect_run_mode() is BatchMode.DEV_MODE
        assert result == _dev_defaults()
        assert isinstance(result, BatchControlPath)
        assert result.root.is_absolute()
        assert result.data_base.is_absolute()
        assert result.log.is_absolute()

    def test_batch_config_zero_keeps_dev_defaults(self, isolated_paths, monkeypatch, tmp_path):
        custom_db = tmp_path / "db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "0")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        result = _build_paths()

        assert result == _dev_defaults()

    def test_prod_mode_returns_user_data_paths(self, isolated_paths, monkeypatch, tmp_path):
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))

        result = _build_paths()

        assert result == _prod_defaults(tmp_path / "xdg")

    def test_prod_mode_without_xdg_uses_home_local_share(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
        monkeypatch.delenv("XDG_DATA_HOME", raising=False)

        result = _build_paths()
        expected_root = Path.home() / ".local" / "share" / "BatchControlApp"

        assert result.root == expected_root
        assert result.data_base == expected_root / "data"
        assert result.log == expected_root / "log"

    def test_build_paths_does_not_create_directories(self, isolated_paths, tmp_path):
        log_dir = PROJECT_ROOT / "log"
        existed_before = log_dir.exists()

        result = _build_paths()

        assert result.log == log_dir
        assert log_dir.exists() is existed_before


class TestEnvOverrideSuccess:
    def test_config_on_without_path_vars_keeps_defaults(self, isolated_paths, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "1")

        result = _build_paths()

        assert result == _dev_defaults()

    def test_overrides_only_database_dir(self, isolated_paths, monkeypatch, tmp_path):
        custom_db = tmp_path / "custom_db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        result = _build_paths()

        assert result.root == PROJECT_ROOT
        assert result.data_base == custom_db
        assert result.log == PROJECT_ROOT / "log"

    def test_overrides_only_log_dir(self, isolated_paths, monkeypatch, tmp_path):
        custom_log = tmp_path / "custom_log"
        custom_log.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_LOG", str(custom_log))

        result = _build_paths()

        assert result.root == PROJECT_ROOT
        assert result.data_base == DATA_DIR
        assert result.log == custom_log

    def test_overrides_database_and_log(self, isolated_paths, monkeypatch, tmp_path):
        custom_db = tmp_path / "custom_db"
        custom_log = tmp_path / "custom_log"
        custom_db.mkdir()
        custom_log.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        monkeypatch.setenv("BATCH_CONTROL_LOG", str(custom_log))

        result = _build_paths()

        assert result == BatchControlPath(
            root=PROJECT_ROOT,
            data_base=custom_db,
            log=custom_log,
        )

    def test_prod_mode_also_applies_env_override(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        custom_db = tmp_path / "prod_db"
        custom_db.mkdir()
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        result = _build_paths()
        expected = _prod_defaults(tmp_path / "xdg")

        assert result.root == expected.root
        assert result.data_base == custom_db
        assert result.log == expected.log

    def test_empty_log_var_does_not_override(self, isolated_paths, monkeypatch, tmp_path):
        custom_db = tmp_path / "custom_db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        monkeypatch.setenv("BATCH_CONTROL_LOG", "")

        result = _build_paths()

        assert result.data_base == custom_db
        assert result.log == PROJECT_ROOT / "log"

    def test_dotenv_file_can_enable_override(self, isolated_paths, tmp_path):
        custom_db = tmp_path / "from_dotenv"
        custom_db.mkdir()
        isolated_paths.write_text(
            "BATCH_CONFIG=1\n"
            f"BATCH_CONTROL_DB={custom_db}\n",
            encoding="utf-8",
        )

        result = _build_paths()

        assert result.data_base == custom_db
        assert result.log == PROJECT_ROOT / "log"

    def test_strips_spaces_around_absolute_dir(self, isolated_paths, monkeypatch, tmp_path):
        custom_db = tmp_path / "spaced_db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", f"  {custom_db}  ")

        result = _build_paths()

        assert result.data_base == custom_db

    def test_expands_user_home(self, isolated_paths, monkeypatch, tmp_path):
        monkeypatch.setenv("HOME", str(tmp_path))
        home_db = tmp_path / "db_home"
        home_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", "~/db_home")

        result = _build_paths()

        assert result.data_base == home_db


class TestEnvOverrideErrors:
    def test_relative_database_path_raises(self, isolated_paths, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", "test_batch_control.db")

        with pytest.raises(BootloaderError, match="deve ser um caminho absoluto"):
            _build_paths()

    def test_whitespace_database_path_raises(self, isolated_paths, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", "   ")

        with pytest.raises(BootloaderError, match="caminho válido"):
            _build_paths()

    def test_missing_database_dir_raises(self, isolated_paths, monkeypatch, tmp_path):
        missing = tmp_path / "nao_existe"
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(missing))

        with pytest.raises(BootloaderError, match="deve ser um diretório válido"):
            _build_paths()

    def test_database_path_that_is_a_file_raises(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        db_file = tmp_path / "arquivo.db"
        db_file.write_text("x", encoding="utf-8")
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(db_file))

        with pytest.raises(BootloaderError, match="deve ser um diretório válido"):
            _build_paths()

    def test_relative_log_path_raises(self, isolated_paths, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_LOG", "log")

        with pytest.raises(BootloaderError, match="BATCH_CONTROL_LOG deve ser um caminho absoluto"):
            _build_paths()

    def test_valid_db_and_invalid_log_raises_on_log(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        custom_db = tmp_path / "custom_db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        monkeypatch.setenv("BATCH_CONTROL_LOG", "log-relativo")

        with pytest.raises(BootloaderError, match="BATCH_CONTROL_LOG"):
            _build_paths()

    def test_invalid_batch_config_raises_value_error(self, isolated_paths, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "sim")

        with pytest.raises(ValueError):
            _build_paths()


class TestNormalizeAndReplace:
    def test_normalize_accepts_existing_absolute_dir(self, tmp_path):
        result = _normalize_path(str(tmp_path), "BATCH_CONTROL_DB")
        assert result == tmp_path

    def test_normalize_rejects_empty(self):
        with pytest.raises(BootloaderError, match="caminho válido"):
            _normalize_path("", "BATCH_CONTROL_DB")

    def test_replace_path_without_vars_returns_same_object(
        self, isolated_paths
    ):
        current = get_path_dev_mode()
        result = _replace_path(current)
        assert result == current

    def test_get_path_dev_and_prod_shapes(self, monkeypatch, tmp_path):
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))

        dev = get_path_dev_mode()
        prod = get_path_prod_mode()

        assert dev == _dev_defaults()
        assert prod == _prod_defaults(tmp_path / "xdg")


class TestEnvPathAndCache:
    def test_env_path_in_dev_points_to_repository_dotenv(self):
        assert env_path() == PROJECT_ROOT / ".env"

    def test_env_path_in_frozen_points_to_bundle(self, monkeypatch, tmp_path):
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

        assert env_path() == tmp_path / ".env"

    def test_get_path_caches_first_result(self, isolated_paths, monkeypatch, tmp_path):
        first = get_path()
        custom_db = tmp_path / "depois"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        second = get_path()

        assert first is second
        assert second == _dev_defaults()

    def test_get_path_rebuilds_after_cache_clear(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        get_path()
        custom_db = tmp_path / "depois"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        get_path.cache_clear()

        rebuilt = get_path()

        assert rebuilt.data_base == custom_db


class TestCurrentRepositoryEnv:
    def test_real_dotenv_current_values_fail_because_db_is_relative(self, monkeypatch):
        """O ``.env`` do repositório liga BATCH_CONFIG e informa um nome relativo."""
        saved = {key: os.environ.get(key) for key in ENV_KEYS}
        for key in ENV_KEYS:
            monkeypatch.delenv(key, raising=False)
        get_path.cache_clear()
        try:
            with pytest.raises(BootloaderError, match="caminho absoluto"):
                _build_paths()
        finally:
            get_path.cache_clear()
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


class TestBatchConfigContract:
    def test_batch_config_two_should_not_enable_override(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        """A docstring de file_env diz que só o valor 1 ativa a configuração."""
        custom_db = tmp_path / "custom_db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "2")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        result = _build_paths()

        assert result == _dev_defaults()


@pytest.fixture
def frozen_app(monkeypatch, tmp_path):
    """Simula o executável, com bundle e dados do usuário em ``tmp_path``."""
    bundle = tmp_path / "bundle"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle), raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    return bundle


class TestPrepareEnvironment:
    def test_dev_mode_creates_nothing(self, monkeypatch, tmp_path):
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))

        assert prepare_environment() is BatchMode.DEV_MODE
        assert not (tmp_path / "xdg").exists()

    def test_prod_mode_creates_all_directories(self, frozen_app, tmp_path):
        assert prepare_environment() is BatchMode.PROD_MODE

        expected = _prod_defaults(tmp_path / "xdg")
        assert expected.root.is_dir()
        assert expected.data_base.is_dir()
        assert expected.log.is_dir()

    def test_prod_mode_keeps_existing_files(self, frozen_app, tmp_path):
        prepare_environment()
        db_file = _prod_defaults(tmp_path / "xdg").data_base / "banco.db"
        db_file.write_text("dados", encoding="utf-8")

        prepare_environment()

        assert db_file.read_text(encoding="utf-8") == "dados"

    def test_prod_mode_raises_when_directory_cannot_be_created(
        self, frozen_app, tmp_path
    ):
        """Um arquivo no lugar da pasta de dados impede o ``mkdir``."""
        (tmp_path / "xdg").write_text("x", encoding="utf-8")

        with pytest.raises(BootloaderError, match="criar as pastas") as error:
            prepare_environment()

        assert isinstance(error.value.__cause__, OSError)


class TestIconAndBundle:
    def test_bundle_root_in_dev_is_repository(self):
        assert _bundle_root() == PROJECT_ROOT

    def test_bundle_root_in_frozen_is_meipass(self, frozen_app):
        assert _bundle_root() == frozen_app

    def test_icon_path_in_dev_points_to_icons_dir(self):
        assert icon_path("icone.png") == ICONS_DIR / "icone.png"

    def test_icon_path_in_frozen_points_to_bundle_root(self, frozen_app):
        assert icon_path("icone.png") == frozen_app / "icone.png"

    def test_icons_dir_exists_in_repository(self):
        assert ICONS_DIR.is_dir()


class TestPathObject:
    def test_batch_control_path_is_immutable(self):
        paths = get_path_dev_mode()

        with pytest.raises(FrozenInstanceError):
            paths.log = Path("/outro")

    def test_replace_path_does_not_change_original(
        self, isolated_paths, monkeypatch, tmp_path
    ):
        original = get_path_dev_mode()
        monkeypatch.setenv("BATCH_CONTROL_DB", str(tmp_path))

        result = _replace_path(original)

        assert result.data_base == tmp_path
        assert original == _dev_defaults()

    def test_normalize_rejects_unknown_user_home(self):
        with pytest.raises(BootloaderError, match="Caminho informado inválido"):
            _normalize_path("~usuario_que_nao_existe_xyz/db", "BATCH_CONTROL_DB")
