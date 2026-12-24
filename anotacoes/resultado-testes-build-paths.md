# Resultado dos testes: retornos de `_build_paths`

**Data:** 24/12/2026  
**Arquivo testado:** `src/paths.py`  
**Suíte nova:** `test/test_paths.py`  
**Comando:** `python3 -m pytest test/test_paths.py -v --noconftest`

---

## 1. Em uma frase

`_build_paths()` devolve um `BatchControlPath` com três pastas (`root`, `data_base`, `log`), ou interrompe a execução com erro quando a sobrescrita por `.env` está ligada e o caminho informado é inválido.

---

## 2. Resultado da execução

| Métrica | Valor |
|---------|-------|
| Testes coletados | 31 |
| Passou | **30** |
| Falhou | **1** |
| Tempo | 0,12 s |

A falha restante é um furo de contrato em `BATCH_CONFIG`, descrito na seção 6.

A suíte completa (`python3 -m pytest test/`) **não coleta**. O `conftest.py` importa o repositório, e `data/connection_db.py` pede `data_path`, que hoje não existe em `src/paths.py`. Por isso os testes de paths rodaram com `--noconftest`.

---

## 3. Como `_build_paths` decide o retorno

```mermaid
flowchart TD
    A["_build_paths()"] --> B["Lê o .env via env_path()"]
    B --> C["batch_mode(): modo + BATCH_CONFIG"]
    C --> D{"sys.frozen?"}
    D -->|Não| E["get_path_dev_mode()"]
    D -->|Sim| F["get_path_prod_mode()"]
    E --> G{"BATCH_CONFIG ativa sobrescrita?"}
    F --> G
    G -->|Não| H["Devolve o BatchControlPath padrão"]
    G -->|Sim| I["_replace_path()"]
    I --> J{"Caminhos do .env válidos?"}
    J -->|Sim| K["Devolve BatchControlPath com data_base e/ou log trocados"]
    J -->|Não| L["BootloaderError"]
```

O retorno de sucesso é sempre este dataclass:

```python
BatchControlPath(root=..., data_base=..., log=...)
```

`root` **não** é sobrescrito pelo `.env`. Só `data_base` (`BATCH_CONTROL_DB`) e `log` (`BATCH_CONTROL_LOG`) podem mudar.

---

## 4. Retornos possíveis observados

### 4.1 Sucesso: modo desenvolvimento, sem sobrescrita

Condição: código-fonte (`sys.frozen` ausente) e `BATCH_CONFIG` ausente ou `"0"`.

```text
BatchControlPath(
    root=/home/luismonteiro/Projetos/Batch-Control,
    data_base=/home/luismonteiro/Projetos/Batch-Control/data,
    log=/home/luismonteiro/Projetos/Batch-Control/log,
)
```

`BATCH_CONFIG=0` ignora `BATCH_CONTROL_DB` mesmo quando essa variável aponta para uma pasta válida.

### 4.2 Sucesso: modo produção, sem sobrescrita

Condição: `sys.frozen=True`.

Com `XDG_DATA_HOME=/tmp/xdg`:

```text
BatchControlPath(
    root=/tmp/xdg/BatchControlApp,
    data_base=/tmp/xdg/BatchControlApp/data,
    log=/tmp/xdg/BatchControlApp/log,
)
```

Sem `XDG_DATA_HOME`:

```text
BatchControlPath(
    root=~/.local/share/BatchControlApp,
    data_base=~/.local/share/BatchControlApp/data,
    log=~/.local/share/BatchControlApp/log,
)
```

`_build_paths()` **não cria** essas pastas. A criação fica em `prepare_environment()`.

### 4.3 Sucesso: sobrescrita ligada (`BATCH_CONFIG=1`)

| Entrada | Retorno |
|---------|---------|
| Sem `BATCH_CONTROL_DB` e sem `BATCH_CONTROL_LOG` | Mantém o padrão do modo |
| Só `BATCH_CONTROL_DB` = pasta absoluta existente | Troca só `data_base` |
| Só `BATCH_CONTROL_LOG` = pasta absoluta existente | Troca só `log` |
| As duas variáveis válidas | Troca `data_base` e `log` |
| `BATCH_CONTROL_LOG=""` | Não troca `log` (string vazia é falsa) |
| Valor com espaços em volta | Remove os espaços e aceita |
| Valor `~/pasta` | Expande o `~` e aceita, se a pasta existir |
| Produção + `BATCH_CONTROL_DB` válido | Mantém `root`/`log` de produção e troca `data_base` |

Exemplo com as duas pastas customizadas:

```text
BatchControlPath(
    root=/home/luismonteiro/Projetos/Batch-Control,
    data_base=/tmp/.../custom_db,
    log=/tmp/.../custom_log,
)
```

### 4.4 Erro: sobrescrita ligada e caminho inválido

Nesses casos a função **não devolve** `BatchControlPath`. Ela lança `BootloaderError`.

| Entrada | Mensagem observada |
|---------|--------------------|
| `BATCH_CONTROL_DB=test_batch_control.db` | `BATCH_CONTROL_DB deve ser um caminho absoluto. Valor recebido: test_batch_control.db` |
| `BATCH_CONTROL_DB="   "` | `Favor informar uma caminho válido.` |
| Pasta absoluta que não existe | `BATCH_CONTROL_DB deve ser um diretório válido. Verificar o caminho informado ...` |
| Caminho absoluto de um **arquivo** | Mesma mensagem de diretório inválido |
| `BATCH_CONTROL_LOG=log` | `BATCH_CONTROL_LOG deve ser um caminho absoluto. Valor recebido: log` |
| DB válido + log relativo | Falha no log, depois de já ter lido o DB |

### 4.5 Erro: `BATCH_CONFIG` que não é número

`file_env()` faz `int(BATCH_CONFIG)`. Se o valor for `sim` ou `""`, `_build_paths()` sobe `ValueError`, não `BootloaderError`.

### 4.6 Cache de `get_path()`

`get_path()` chama `_build_paths()` uma vez e guarda o resultado (`lru_cache`).

1. Primeira chamada: calcula e devolve o dataclass.  
2. Segunda chamada: devolve o **mesmo objeto**, mesmo que o ambiente tenha mudado.  
3. Depois de `get_path.cache_clear()`: recalcula com o ambiente novo.

---

## 5. Tabela dos testes

| # | Teste | Resultado | O que confirma |
|---|-------|-----------|----------------|
| 1 | `test_dev_mode_returns_repository_paths` | PASSOU | Padrão DEV |
| 2 | `test_batch_config_zero_keeps_dev_defaults` | PASSOU | `"0"` não sobrescreve |
| 3 | `test_prod_mode_returns_user_data_paths` | PASSOU | Padrão PROD com XDG |
| 4 | `test_prod_mode_without_xdg_uses_home_local_share` | PASSOU | Fallback `~/.local/share` |
| 5 | `test_build_paths_does_not_create_directories` | PASSOU | Não cria `log/` |
| 6 | `test_config_on_without_path_vars_keeps_defaults` | PASSOU | Flag ligada sem caminhos |
| 7 | `test_overrides_only_database_dir` | PASSOU | Troca só `data_base` |
| 8 | `test_overrides_only_log_dir` | PASSOU | Troca só `log` |
| 9 | `test_overrides_database_and_log` | PASSOU | Troca os dois |
| 10 | `test_prod_mode_also_applies_env_override` | PASSOU | Sobrescrita também em PROD |
| 11 | `test_empty_log_var_does_not_override` | PASSOU | Log vazio é ignorado |
| 12 | `test_dotenv_file_can_enable_override` | PASSOU | `.env` liga a flag |
| 13 | `test_strips_spaces_around_absolute_dir` | PASSOU | `strip()` no caminho |
| 14 | `test_expands_user_home` | PASSOU | Expande `~` |
| 15 | `test_relative_database_path_raises` | PASSOU | Recusa caminho relativo |
| 16 | `test_whitespace_database_path_raises` | PASSOU | Recusa só espaços |
| 17 | `test_missing_database_dir_raises` | PASSOU | Recusa pasta inexistente |
| 18 | `test_database_path_that_is_a_file_raises` | PASSOU | Recusa arquivo |
| 19 | `test_relative_log_path_raises` | PASSOU | Recusa log relativo |
| 20 | `test_valid_db_and_invalid_log_raises_on_log` | PASSOU | Falha no segundo campo |
| 21 | `test_invalid_batch_config_raises_value_error` | PASSOU | `BATCH_CONFIG=sim` → `ValueError` |
| 22 | `test_normalize_accepts_existing_absolute_dir` | PASSOU | `_normalize_path` aceita pasta |
| 23 | `test_normalize_rejects_empty` | PASSOU | `_normalize_path` recusa vazio |
| 24 | `test_replace_path_without_vars_returns_same_object` | PASSOU | Sem vars, devolve o mesmo conjunto |
| 25 | `test_get_path_dev_and_prod_shapes` | PASSOU | Formato DEV/PROD |
| 26 | `test_env_path_in_dev_points_to_repository_dotenv` | PASSOU | `.env` na raiz |
| 27 | `test_env_path_in_frozen_points_to_bundle` | PASSOU | `.env` em `_MEIPASS` |
| 28 | `test_get_path_caches_first_result` | PASSOU | Cache segura o primeiro retorno |
| 29 | `test_get_path_rebuilds_after_cache_clear` | PASSOU | Recalcula após limpar cache |
| 30 | `test_real_dotenv_current_values_fail_because_db_is_relative` | PASSOU | `.env` atual quebra `_build_paths` |
| 31 | `test_batch_config_two_should_not_enable_override` | **FALHOU** | `"2"` ativa a sobrescrita |

---

## 6. Achados

### P0 — o `.env` atual impede `_build_paths()` de devolver caminhos

O arquivo `.env` do repositório contém:

```text
BATCH_CONFIG = 1
BATCH_CONTROL_DB = 'test_batch_control.db'
BATCH_CONTROL_LOG = ''
```

Com o ambiente limpo, a chamada real foi:

```text
BootloaderError: BATCH_CONTROL_DB deve ser um caminho absoluto. Valor recebido: test_batch_control.db
```

`main.py` chama `get_path()` na inicialização. Com esse `.env`, a aplicação não chega a montar os caminhos.

Há dois desencontros:

1. O código exige **pasta absoluta existente**.  
2. O `.env` informa o **nome relativo de um arquivo** de banco.

`BATCH_CONTROL_LOG` vazio não causa erro, porque string vazia é ignorada.

### P1 — `BATCH_CONFIG=2` liga a sobrescrita

A docstring de `file_env()` diz: verdadeiro **somente** quando `BATCH_CONFIG` vale `"1"`.

O código faz:

```python
return bool(int(have_env))
```

| `BATCH_CONFIG` | Docstring | Resultado real |
|----------------|-----------|----------------|
| ausente | False | False |
| `"0"` | False | False |
| `"1"` | True | True |
| `"2"` | False | **True** |
| `"sim"` | False | **ValueError** |

O teste 31 falhou porque, com `"2"`, `_build_paths()` trocou `data_base` para a pasta customizada.

### P1 — a suíte antiga não importa

Dois bloqueios apareceram antes dos testes de paths:

1. `src/__init__.py` importava `replace_path`, nome que não existe mais (`_replace_path`). Esse import foi corrigido para a suíte conseguir carregar `src`.  
2. `data/connection_db.py` importa `data_path`, que não está em `src/paths.py`. Por isso `pytest test/` ainda não coleta.

### P2 — `_build_paths` não garante que `log/` exista

No modo DEV o retorno aponta para `PROJECT_ROOT / "log"`. Essa pasta não existe no repositório hoje. A função devolve o caminho mesmo assim.

---

## 7. Ajuste feito só para conseguir importar

Em `src/__init__.py`, o import quebrado de `replace_path` foi removido. Sem isso, qualquer `import src...` falhava com:

```text
ImportError: cannot import name 'replace_path' from 'src.paths'
```

Nenhuma regra de `_build_paths` foi alterada.

---

## 8. Resumo

- Sucesso devolve `BatchControlPath(root, data_base, log)`.  
- DEV usa a raiz do repositório. PROD usa a pasta de dados do usuário.  
- `BATCH_CONFIG=1` permite trocar `data_base` e `log` por pastas absolutas existentes.  
- Caminho relativo, vazio, inexistente ou arquivo gera `BootloaderError`.  
- O `.env` atual faz `_build_paths()` falhar.  
- `BATCH_CONFIG=2` liga a sobrescrita, contra a docstring.  
- 30 testes passaram. 1 teste de contrato falhou.
