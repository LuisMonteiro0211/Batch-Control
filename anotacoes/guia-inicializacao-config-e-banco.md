# Batch Control — Guia de inicialização, configuração e scripts

Como nasce o banco, o `.env` e a instalação do projeto.

Um lugar de verdade: settings + paths + bootstrap.

`main` · dezembro de 2026

Fonte: `guia-inicializacao-config-e-banco.pdf`

---

## Por que este guia existe

Depois da refatoração do `schema.sql`, falta fazer a aplicação saber criar o banco, ler configuração do `.env` e repetir o mesmo fluxo por scripts. Este PDF junta isso num pacote só — o que você decidiu fazer agora, antes de avançar em lotes. Complementa o PDF `pendencias-refatoracao-banco` (schema, triggers e regras de negócio).

### Estado atual do código (referência)

| Arquivo | Hoje |
|---------|------|
| `src/bootstrap/loader.py` | `DATABASE_NAME` fixo em `test_batch_control.db`; sem criar banco |
| `src/paths.py` | Só `DATA_DIR = projeto/data`; sem pasta de usuário para executável |
| `data/connection_db.py` | Sem `PRAGMA foreign_keys = ON` |
| `.env` | Não existe; `.gitignore` só ignora pasta `.env/` |

| Passo | O que construir | Ordem |
|-------|-----------------|-------|
| A | settings + `.env.example` + load no main | 1º |
| B | `database_dir()` em paths (dev agora, exe depois) | Com A |
| C | `ensure_database` + 1ª etapa do Loader | Depois de A/B |
| D | `PRAGMA foreign_keys` no `get_connection` | Com C |
| E | `create_test_db` + setup + `seed_test.sql` | Depois de C |
| F | `batch_control.db` na app; `test_…` nos testes | Ajuste final |

**Regra de ouro:** um módulo `src/settings.py` define nome do banco e pasta; Loader, testes e scripts importam dali.

---

## Visão: três peças que nascem juntas

| Peça | Responsabilidade | Arquivos |
|------|------------------|----------|
| Config | Valores por máquina / ambiente | `.env`, `.env.example`, `settings.py` |
| Bootstrap | Estrutura antes das consultas | `database_setup.py`, Loader |
| Scripts | Mesmo fluxo fora da GUI | `create_test_db.py`, `setup.sh` |

### Fluxo na abertura (alvo)

```text
main.py
  └─ carrega .env → settings
        └─ Loader.run()
             1. Preparando banco... → ensure_database(caminho, schema.sql)
             2. Conectando...       → ProductRepository(settings.db_filename)
             3. Carregando dados... → views (saldo_produtos, products_card, ...)
             └─ get_connection → PRAGMA foreign_keys = ON
```

> **Dica:** `schema.sql` = planta da casa; `ensure_database` = pedreiro na primeira visita; `.env` = endereço da casa em cada máquina.

---

## Passo A — Configuração com `.env`

### A.1 Arquivos `.env.example` e `.env`

**Onde:** raiz: `.env.example` (commitado), `.env` (local). Módulo `src/settings.py`.

**Por que:** o nome do banco está hardcoded no Loader; com `.env` você troca dev/prod sem editar código.

Variáveis mínimas (cresça depois):

```bash
# .env.example
BATCH_CONTROL_ENV=dev
BATCH_CONTROL_DB_NAME=batch_control.db
# BATCH_CONTROL_DATA_DIR=   # opcional
```

Significado:

- `BATCH_CONTROL_ENV`: `dev` | `test` | `prod` — escolhe defaults.
- `BATCH_CONTROL_DB_NAME`: só o nome do arquivo, não o caminho completo.
- `BATCH_CONTROL_DATA_DIR`: opcional; se vazio, usa Passo B.

No início de `main.py`:

```python
from src.settings import load_settings
load_settings()   # lê .env; se faltar variável, usa default no código
```

`python-dotenv` (opcional): `pip install python-dotenv` ou parse manual do `.env`.

> **Atenção:** adicione `.env` ao `.gitignore`. Commite só `.env.example`.

**Como conferir:** copie `.env.example` → `.env`, altere `BATCH_CONTROL_DB_NAME` e confira `database_path()`.

### A.2 settings como único lugar de verdade

**Onde:** `src/settings.py`: `db_filename()`, `database_path()`, `schema_path()`.

**Por que:** evita strings diferentes em Loader, conftest e `create_test_db`.

```python
def db_filename() -> str: ...
def database_path() -> Path: ...
def schema_path() -> Path: ...   # PROJECT_ROOT / "data" / "schema.sql"
```

| Consumidor | Em vez de |
|------------|-----------|
| `loader.py` | `DATABASE_NAME` fixo |
| `conftest.py` | `"test_batch_control.db"` espalhado |
| `create_test_db.py` | caminho montado na mão |

**Como conferir:** `rg -n test_batch_control` — só seed, docs e settings.

---

## Passo B — Onde o arquivo `.db` mora

**Dev:** `PROJECT_ROOT / "data"` continua ok.

**Executável:** o `.db` não fica só ao lado do `.exe` (permissões, atualização apaga dados).

| Recurso | Local |
|---------|-------|
| `schema.sql` | Pacote somente leitura (`sys._MEIPASS` no exe) |
| Arquivo `.db` | Pasta gravável do usuário |

```python
# Linux: ~/.local/share/BatchControl/
# Windows: %APPDATA%\BatchControl\

def user_data_dir() -> Path: ...
def database_dir() -> Path:
    # 1) BATCH_CONTROL_DATA_DIR do .env
    # 2) se frozen (exe): user_data_dir()
    # 3) senão: DATA_DIR (dev)
```

### B.1 Evoluir `paths.py`

**Onde:** `database_dir()`, `schema_path()`, `resource_path()`.

**Por que:** no PyInstaller só muda a condição dentro de `database_dir`; Loader não precisa saber.

```python
def resource_path(relative: str) -> Path:
    import sys
    base = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
    return base / relative
```

> **Dica:** schema no repo em `data/schema.sql`; `.db` nunca dentro de `_MEIPASS`.

**Como conferir:** no dev, `database_dir()` deve ser igual a `data/`.

---

## Passo C — `ensure_database` e Loader

### C.1 `database_setup.py`

**Onde:** `data/database_setup.py` (ou em `src/bootstrap/`).

**Por que:** hoje o app só abre arquivo existente; na 1ª vez precisa rodar `schema.sql`.

`PRAGMA user_version`: 0 = vazio para este fluxo; 1 = schema v1 aplicado.

```python
SCHEMA_VERSION = 1

def ensure_database(db_path: Path, schema_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            schema = schema_path.read_text(encoding="utf-8")
            conn.executescript(
                f"BEGIN;\n{schema}\nPRAGMA user_version = {SCHEMA_VERSION};\nCOMMIT;"
            )
    finally:
        conn.close()
```

> **Atenção:** `.db` antigos têm schema velho e `user_version` 0. Sem apagar, dá `table already exists`. Backup, apague, deixe o app recriar.

**Como conferir:** apague `batch_control.db`, abra app, `PRAGMA user_version` → 1.

### C.2 Loader: Preparando banco de dados...

**Onde:** `src/bootstrap/loader.py`, lista `steps`.

**Por que:** estrutura antes de `SELECT` em `saldo_produto`.

```python
steps = [
    ("Preparando banco de dados...", self._step_prepare_database),
    ("Conectando ao banco...", self._step_connect),
    ...
]

def _step_prepare_database(self) -> None:
    ensure_database(database_path(), schema_path())
```

**Como conferir:** splash mostra `Preparando banco...` como primeira mensagem.

---

## Passo D — `PRAGMA foreign_keys`

### D.1 `get_connection`

**Onde:** `data/connection_db.py` após `connect()`.

**Por que:** FKs e triggers do schema só protegem com ON.

```python
connection = connect(path_db)
connection.execute("PRAGMA foreign_keys = ON")
cursor = connection.cursor()
```

**Como conferir:** `INSERT` lote com `cod_produto` inválido → `FOREIGN KEY constraint failed`.

> **Atenção:** scripts que usam `sqlite3.connect` direto também precisam do PRAGMA.

---

## Passo E — Scripts

| Script | Função |
|--------|--------|
| `setup.sh` ou README | venv, `pip install -e .[dev]`, `.env`, `create_test_db` |
| `python -m data.create_test_db` | Apaga test db, `ensure_database`, seed |
| `data/seed_test.sql` | produtos, lotes, SAIDAs — sem ENTRADA duplicada |

### E.1 Seed e trigger

**Onde:** `seed_test.sql` + `create_test_db.py`.

**Por que:** pytest precisa dos mesmos dados (MCB201, V720-D). Recriar = um comando.

`trg_movimentacao_entrada` cria ENTRADA ao inserir lote; seed não duplica ENTRADA.

| No seed | Quem cria ENTRADA |
|---------|-------------------|
| INSERT lote | trigger automático |
| SAIDAs | você (ajusta saldo) |

```python
db.unlink(missing_ok=True)
ensure_database(db, schema_path())
conn.executescript(seed.read_text())
```

```bash
#!/usr/bin/env bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp -n .env.example .env
python -m data.create_test_db
```

**Como conferir:** `create_test_db` → `pytest -q` → 66 passed, 1 xfailed (bug update, outro PDF).

### E.2 Testes usam settings

**Onde:** `test/conftest.py`.

**Por que:** string fixa só no settings evita divergência.

`test_database_path()` importado no conftest.

**Como conferir:** `rg -n '"test_batch_control' test/` — poucas ocorrências.

---

## Passo F — Produção vs teste

| Arquivo | Uso |
|---------|-----|
| `batch_control.db` | App (`.env` `BATCH_CONTROL_DB_NAME`) |
| `test_batch_control.db` | pytest + seed |

> **Dica:** enquanto lotes não estão prontos, `.env` pode apontar para `test_batch_control.db` no dev.

---

## Relação com `pendencias-refatoracao-banco.pdf`

| Tópico | Este guia | Outro PDF |
|--------|-----------|-----------|
| PRAGMA, `ensure_database`, seed | Passos C, D, E | Parte 1 |
| `user_data_dir`, PyInstaller | Passo B | Parte 5 |
| `has_batches`, docs, bug update | — | Partes 2–4 |

---

## Checklist

| | Bloco | Item |
|---|-------|------|
| [ ] | A | `.env.example`; `.env` no gitignore; settings + load no main |
| [ ] | B | `database_dir()`, `schema_path()`, `resource_path()` |
| [ ] | C | `ensure_database`; Loader 1ª etapa Preparando banco... |
| [ ] | D | `PRAGMA foreign_keys` |
| [ ] | E | `seed_test.sql`; `create_test_db`; setup; conftest |
| [ ] | F | `batch_control` vs `test_batch_control` |
| [ ] | — | Apagar `.db` antigos uma vez; pytest + abrir app |

---

## Comandos úteis

| Para quê | Comando |
|----------|---------|
| Testar schema | `sqlite3 :memory: ".read data/schema.sql"` |
| Versão do banco | `sqlite3 data/batch_control.db "PRAGMA user_version"` |
| Strings soltas | `rg -n test_batch_control src test` |
| Recriar test db | `python -m data.create_test_db` |
| Testes | `.venv/bin/python -m pytest -q` |

> **Dica:** `:memory:` valida sintaxe do schema sem apagar seus `.db`.

### Depois deste pacote

Volte ao PDF de pendências: `has_batches` no delete, decisões de estoque/bloqueio, `modelo-de-dados.md` e correção do `update()` (P0).
