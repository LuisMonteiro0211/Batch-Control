# Testes separados: `have_env_file`, `_make_dir` e `_env_configs`

**Data:** 27/12/2026  
**Pedido:** só testar. O fluxo ainda não está 100%. Nenhuma função foi corrigida.

---

## 1. O que foi testado

Três funções, cada uma sozinha:

| Função | Arquivo | O que ela faz hoje |
|--------|---------|--------------------|
| `have_env_file` | `src/paths.py` | Lê `BATCH_CONFIG`. Se estiver ligado, troca as pastas. |
| `Loader._make_dir` | `src/bootstrap/loader.py` | Chama `prepare_environment()`. |
| `Loader._env_configs` | `src/bootstrap/loader.py` | Chama `have_env_file` e, se vier caminho novo, atualiza o Loader. |

Essas duas funções do Loader ainda **não** entram em `run()`. Por isso os testes chamam cada uma direto.

Arquivo de teste: `test/test_loader_env.py`

Comando:

```bash
python3 -m pytest test/test_loader_env.py -v --noconftest
```

`--noconftest` foi necessário porque a suíte antiga ainda não importa: `data/connection_db.py` pede `data_path`, e essa função não existe em `src/paths.py`.

Para o Loader conseguir importar, o teste cria um `data_path` temporário. Isso vale só dentro do teste.

---

## 2. Resultado

| Métrica | Valor |
|---------|-------|
| Testes | 12 |
| Passou | **10** |
| Falhou | **2** |

Os 2 que falharam estão os dois em `have_env_file`.

---

## 3. `have_env_file`

Código atual:

```python
def have_env_file(current_path: BatchControlPath):
    load_dotenv(str(env_path))

    have_env_config = bool(
        getenv(
            EnvName.env_config.value,
            False
        )
    )

    if have_env_config:
        new_paths = _replace_path(
            current_path=current_path
        )
        return new_paths
```

### Testes que passaram

| Teste | O que confirma |
|-------|----------------|
| `test_without_batch_config_returns_none` | Sem `BATCH_CONFIG`, devolve `None` |
| `test_batch_config_one_without_path_vars_returns_same_paths` | Com `BATCH_CONFIG=1` e sem pastas novas, devolve o mesmo conjunto |
| `test_replaces_database_and_log_when_dirs_are_valid` | Com pastas absolutas existentes, troca `data_base` e `log` |
| `test_relative_database_path_raises` | Caminho relativo gera `BootloaderError` |

### Testes que falharam

#### Falha 1: `test_batch_config_zero_should_not_replace_paths`

**Entrada:** `BATCH_CONFIG=0` e uma pasta válida em `BATCH_CONTROL_DB`.

**Esperado:** `None`. O valor `0` não deveria ligar a troca.

**Recebido:** um `BatchControlPath` com `data_base` trocado para a pasta de teste.

**Por quê:** o código faz `bool(getenv("BATCH_CONFIG"))`. A string `"0"` não é vazia. Em Python, `bool("0")` é `True`.

#### Falha 2: `test_reads_batch_config_from_dotenv_file`

**Entrada:** um arquivo `.env` com `BATCH_CONFIG=1` e uma pasta válida.

**Esperado:** a função lê o arquivo e troca `data_base`.

**Recebido:** `None`.

**Por quê:** o código chama `load_dotenv(str(env_path))`. `env_path` é a função. Falta chamar `env_path()`. Sem isso, o `.env` não é lido.

---

## 4. `Loader._make_dir`

Código atual:

```python
def _make_dir(self):
    prepare_environment()
```

| Teste | Resultado | O que confirma |
|-------|-----------|----------------|
| `test_dev_mode_creates_nothing` | Passou | No código-fonte, nenhuma pasta nova é criada |
| `test_prod_mode_creates_user_directories` | Passou | No executável, cria `BatchControlApp`, `data` e `log` |
| `test_prod_mode_raises_when_directory_cannot_be_created` | Passou | Se o sistema impedir a criação, sobe `BootloaderError` |

---

## 5. `Loader._env_configs`

Código atual:

```python
def _env_configs(self):
    env_file = have_env_file(
        current_path=self.batch_control_path
    )

    if env_file:
        self.batch_control_path = env_file
```

| Teste | Resultado | O que confirma |
|-------|-----------|----------------|
| `test_keeps_original_paths_when_have_env_file_returns_none` | Passou | Sem config, o Loader mantém o caminho antigo |
| `test_updates_paths_when_env_override_is_valid` | Passou | Com config válida, o Loader troca `data_base` |
| `test_propagates_error_when_env_path_is_invalid` | Passou | Caminho relativo sobe `BootloaderError` |

---

## 6. O que não foi feito

- O fluxo de `main.py`, splash e `Loader.run()` não foi alterado.
- `have_env_file` não foi corrigida.
- `_make_dir` e `_env_configs` continuam fora da lista de etapas do `run()`.

---

## 7. Resumo

- 10 testes passaram.
- 2 testes falharam, os dois em `have_env_file`.
- `BATCH_CONFIG=0` liga a troca, porque `"0"` é texto não vazio.
- O `.env` não é lido, porque falta `env_path()`.
- `_make_dir` e `_env_configs` funcionaram nos cenários testados.
