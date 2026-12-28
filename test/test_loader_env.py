"""Testes de ``have_env_file``, ``Loader._make_dir`` e ``Loader._env_configs``."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from src.exceptions import BootloaderError
from src.paths import (
    DATA_DIR,
    BatchControlPath,
    get_path_dev_mode,
    have_env_file,
)


ENV_KEYS = (
    "BATCH_CONFIG",
    "BATCH_CONTROL_DB",
    "BATCH_CONTROL_LOG",
    "BATCH_CONTROL_ENV",
    "XDG_DATA_HOME",
)


def _ensure_data_path() -> None:
    """O Loader importa o repositório, que ainda pede ``data_path``."""
    import src.paths as paths_module

    if not hasattr(paths_module, "data_path"):
        paths_module.data_path = lambda name: DATA_DIR / name


_ensure_data_path()

from src.bootstrap.loader import Loader  # noqa: E402


@pytest.fixture
def isolated_env(monkeypatch, tmp_path):
    """Limpa as variáveis de paths e impede a leitura do ``.env`` real."""
    saved = {key: os.environ.get(key) for key in ENV_KEYS}
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    empty_env = tmp_path / "isolated.env"
    empty_env.write_text("", encoding="utf-8")
    monkeypatch.setattr("src.paths.env_path", lambda: empty_env)
    yield
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _loader(paths: BatchControlPath | None = None) -> Loader:
    return Loader(
        on_progress=lambda message, progress: None,
        batch_control_path=paths or get_path_dev_mode(),
    )


class TestHaveEnvFile:
    def test_without_batch_config_raises_bootloader_error(self, isolated_env):
        with pytest.raises(BootloaderError, match="Não foi encontrado a variável de controle"):
            have_env_file(get_path_dev_mode())

    def test_batch_config_one_without_path_vars_returns_same_paths(
        self, isolated_env, monkeypatch
    ):
        current = get_path_dev_mode()
        monkeypatch.setenv("BATCH_CONFIG", "1")

        result = have_env_file(current)

        assert result == current

    def test_replaces_database_and_log_when_dirs_are_valid(
        self, isolated_env, monkeypatch, tmp_path
    ):
        custom_db = tmp_path / "db"
        custom_log = tmp_path / "log"
        custom_db.mkdir()
        custom_log.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        monkeypatch.setenv("BATCH_CONTROL_LOG", str(custom_log))

        result = have_env_file(get_path_dev_mode())

        assert result is not None
        assert result.data_base == custom_db
        assert result.log == custom_log
        assert result.root == get_path_dev_mode().root

    def test_relative_database_path_raises(self, isolated_env, monkeypatch):
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", "test_batch_control.db")

        with pytest.raises(BootloaderError, match="caminho absoluto"):
            have_env_file(get_path_dev_mode())

    def test_batch_config_zero_raises_bootloader_error(
        self, isolated_env, monkeypatch, tmp_path
    ):
        custom_db = tmp_path / "db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "0")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))

        with pytest.raises(BootloaderError, match="deve ser 1"):
            have_env_file(get_path_dev_mode())

    def test_reads_batch_config_from_dotenv_file(self, isolated_env, monkeypatch, tmp_path):
        """``have_env_file`` deve ler o ``.env`` apontado por ``env_path()``."""
        env_file = tmp_path / ".env"
        custom_db = tmp_path / "db"
        custom_db.mkdir()
        env_file.write_text(
            "BATCH_CONFIG=1\n"
            f"BATCH_CONTROL_DB={custom_db}\n",
            encoding="utf-8",
        )
        monkeypatch.setattr("src.paths.env_path", lambda: env_file)

        result = have_env_file(get_path_dev_mode())

        assert result is not None
        assert result.data_base == custom_db


class TestLoaderMakeDir:
    def test_dev_mode_creates_nothing(self, isolated_env, monkeypatch, tmp_path):
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
        loader = _loader()

        loader._make_dir()

        assert not (tmp_path / "xdg").exists()

    def test_prod_mode_creates_user_directories(
        self, isolated_env, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
        loader = _loader()

        loader._make_dir()

        root = tmp_path / "xdg" / "BatchControlApp"
        assert root.is_dir()
        assert (root / "data").is_dir()
        assert (root / "log").is_dir()

    def test_prod_mode_raises_when_directory_cannot_be_created(
        self, isolated_env, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
        (tmp_path / "xdg").write_text("bloqueia", encoding="utf-8")
        loader = _loader()

        with pytest.raises(BootloaderError, match="criar as pastas"):
            loader._make_dir()


class TestLoaderEnvConfigs:
    def test_propagates_error_when_batch_config_is_missing(
        self, isolated_env
    ):
        loader = _loader()

        with pytest.raises(BootloaderError, match="Não foi encontrado a variável de controle"):
            loader._env_configs()

    def test_updates_paths_when_env_override_is_valid(
        self, isolated_env, monkeypatch, tmp_path
    ):
        custom_db = tmp_path / "db"
        custom_db.mkdir()
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", str(custom_db))
        loader = _loader()

        loader._env_configs()

        assert loader.batch_control_path.data_base == custom_db

    def test_propagates_error_when_env_path_is_invalid(
        self, isolated_env, monkeypatch
    ):
        monkeypatch.setenv("BATCH_CONFIG", "1")
        monkeypatch.setenv("BATCH_CONTROL_DB", "relativo.db")
        loader = _loader()

        with pytest.raises(BootloaderError, match="caminho absoluto"):
            loader._env_configs()

    def test_propagates_error_when_batch_config_is_zero(
        self, isolated_env, monkeypatch
    ):
        monkeypatch.setenv("BATCH_CONFIG", "0")
        loader = _loader()

        with pytest.raises(BootloaderError, match="deve ser 1"):
            loader._env_configs()
