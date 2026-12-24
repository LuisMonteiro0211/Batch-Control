# Batch-Control: roteiro de retomada

Diagnóstico do estado atual e próximos passos: inicialização e módulo de lotes · 06/12/2026

Fonte: `roteiro-retomada.pdf`

---

## Atenção: o programa provavelmente não abre hoje

O `schema.sql` foi refatorado (views `saldo_produtos` e `saldo_lotes`, coluna `saldo_produto`, triggers novas), mas nenhum arquivo `.db` foi recriado a partir dele.

- O repositório consulta `products_card ... WHERE saldo_produto <= ...` (`product_repository.py:279`).
- O `test_batch_control.db` ainda tem as views antigas (`saldo_produto` como view, `lote_view`...) e só os 3 triggers de atualização.
- Resultado: `no such column: saldo_produto`. São os 4 testes que falham (62 passam, 4 falham), e é a primeira query do Loader. A splash quebra em `"Carregando produtos..."`.

Por isso o passo 0 não é código novo, é sincronizar o banco.

---

## Fase 0: Banco como fonte da verdade

Estimativa: meio dia.

1. Criar um script (ex.: `data/init_db.py`) que gera um `.db` do zero a partir do `schema.sql`, mais um `seed.sql` opcional com dados de exemplo.
2. Recriar o `batch_control.db` (produção) e o `test_batch_control.db` com ele. Assim acaba a gambiarra do `DATABASE_NAME = "test_batch_control.db"` no Loader.
3. Ativar `PRAGMA foreign_keys = ON` no `get_connection`. Hoje as FKs do schema não são verificadas, e o módulo de lote depende delas.
4. Fazer os testes usarem um banco temporário criado pelo script (fixture com `tmp_path`), não o arquivo real.

**Pronto quando:** pytest passa inteiro e `python main.py` abre.

---

## Fase 1: Lapidar a inicialização

É o item pendente do `anotacoes/TODO.md` ("lista de verificação de variáveis"). Siga esta ordem.

### 1. Configuração e verificação do ambiente no boot

Tire o `DATABASE_NAME` do Loader e leia do `.env` ou de um `config.py` (ex.: `BATCH_DB=batch_control.db`). Crie uma etapa nova como primeira do Loader, `("Verificando ambiente...", self._step_check_env)`, que confere:

- se o arquivo do banco existe (se não existir: cria via `init_db` ou dá erro claro);
- se as tabelas e views esperadas existem (`SELECT name FROM sqlite_master`). É exatamente isso que teria pego o bug atual;
- se a pasta de ícones existe.

Cada falha vira um `BootloaderError` com mensagem amigável.

### 2. Estoque baixo vazio não pode derrubar o app

Hoje `get_cards_low_stock()` lança `ProductNotFoundError` quando nenhum produto está abaixo do mínimo, e isso fecha o programa. Ter estoque saudável não é erro: devolva `[]`.

### 3. `_step_connect` não conecta

Ele só instancia objetos. Faça um `SELECT 1` de verdade ali, ou junte com o check do item 1.

### 4. Exceções inesperadas na splash

O `start()` só captura `BatchControlError`. Qualquer outra exceção fecha a splash e depois o `get_context()` lança um `RuntimeError`. Capture `Exception` também e embrulhe em `BootloaderError("Erro inesperado: ...")`.

### 5. Detalhes pequenos

- `self._error` é definido depois do `self.after(100, ...)` no `__init__` da splash. Mova para cima.
- `Callable[[str, float]]` sem tipo de retorno: use `Callable[[str, float], None]` (quebra em Python < 3.14).
- `_step_prepare_interface` repete a validação de `_step_load_cards_low_stock`.

---

## Fase 2: Módulo de lote, de baixo para cima

Siga o mesmo caminho do produto, que já funciona: repository → service → form → controller → GUI.

### 1. Alinhar os dados primeiro

Hoje há três definições diferentes de "lote":

| Onde | Campos | Situação |
|------|--------|----------|
| tabela `lotes` | `cod_produto`, `lote`, `nota_fiscal`, `data_fabricacao`, `data_validade`, `quantidade_entrada` | referência |
| `model/Batch` | mesmos campos da tabela | bate |
| `BatchDTO` | `batch`, `code_chb`, `product_firm`, `product`, `quantity`, `nf`... | não bate: `code_chb` e `product_firm` não existem no banco |

Decida o que o formulário realmente coleta. A empresa e o nome do produto vêm do SKU, então provavelmente não precisam ser digitados. Separe um `BatchCreateDTO` (entrada) de um `BatchDTO`/`BatchCardDTO` (exibição com saldo, vindo da view `saldo_lotes`).

### 2. BatchRepository

`create`, `get_by_product`, `get_expiring(days)`, `exists(cod_produto, lote)`. Traduza `IntegrityError` para algo como `DuplicateBatchError` (o `UNIQUE(cod_produto, lote)` vai disparar).

### 3. BatchService

Regras como "produto existe e está ativo", "validade > fabricação" e "lote duplicado".

### 4. `forms/batch_form.py`

`build_batch_create_dto(...)`.

> **Pegadinha:** o `sanitize_date` recusa datas futuras (`helpers.py:193`). Isso serve para fabricação, mas a validade é sempre futura. Você vai precisar de um parâmetro (`allow_future=True`) ou de uma função separada.

### 5. Testes do service e do repository

Antes de tocar na GUI, já com o banco temporário da Fase 0.

### 6. Ligar na aplicação

- `AppServices.batch`, instanciado no Loader;
- `_step_load_batches` chamando `get_expiring()`, o que finalmente preenche o `expiring_batches`;
- um `BatchController` e o `AppController.on_click_batch_button` (hoje é só `pass`);
- callbacks no `BatchFrame`/`NewBatchFrame`, que hoje são só visuais.

---

## Fase 3: Depois

- `movimentacao` (saída, descarte e ajuste). O trigger `trg_movimentacao_entrada` já existe no schema.
- Lotes a vencer na Homepage.
- Corrigir o `requirements.txt` (faltam Pillow e pytest) ou remover e ficar só com o `pyproject`.

---

## Resumindo: o que fazer amanhã

1. Script que recria os `.db` a partir do `schema.sql`, deixando o pytest 100% verde.
2. `DATABASE_NAME` em config, mais a etapa `"Verificando ambiente..."` no Loader.
3. Estoque baixo vazio passa a devolver `[]` em vez de lançar exceção.
4. Só então: alinhar `BatchDTO` com a tabela e começar o `BatchRepository`.

**Dica de fluxo:** uma branch por fase (`fix/db-sync`, `feat/boot-checks`, `feat/batch-repository`...). Fica bem mais fácil retomar depois do que com tudo misturado na main.
