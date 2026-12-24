# Batch Control — O que falta depois da refatoração do banco

Guia de estudo, um passo de cada vez.

Branch `main`, commit `59607f3`, dezembro de 2026.

Fonte: `pendencias-refatoracao-banco.pdf`

---

## Resumo em uma frase

O `schema.sql` novo está pronto e na main, mas os arquivos `.db` ainda estão no formato antigo. Por isso o app não abre hoje (erro `no such column: saldo_produto`). A Parte 1 deste guia resolve isso; o resto são ajustes de regra, documentação e preparação para o executável.

## Isso já foi testado

Numa cópia temporária da main, recriei o banco de teste com o schema novo e os mesmos dados. Resultado: 66 testes passaram (mais 1 falha esperada, explicada na Parte 3), o app abriu e os saldos de todos os lotes ficaram idênticos aos do banco antigo. Ou seja: o caminho descrito aqui funciona.

**Como ler:** cada item traz Onde mexer, Por que mexer, o código de exemplo e Como conferir se deu certo. Faça na ordem: cada parte depende da anterior.

| Parte | Assunto | Urgência |
|-------|---------|----------|
| 1 | Fazer o app abrir de novo (PRAGMA, criação do banco, seed) | Agora: bloqueia tudo |
| 2 | Alinhar as regras do Python com os triggers | Logo depois |
| 3 | Bugs que a auditoria de testes já tinha achado | Quando der |
| 4 | Documentação desatualizada | Quando der |
| 5 | Preparar para o executável | Mais para frente |
| 6 | Checklist final e comandos úteis | Consulta |

---

## Parte 1: fazer o app abrir de novo

Lembrete de como o app chega no banco. Toda consulta passa por estas camadas, e é por isso que uma mudança no banco aparece lá em cima, na tela:

```text
Tela (GUI) -> Controller -> Service -> Repository -> get_connection() -> arquivo .db
```

### 1.1 Ligar as chaves estrangeiras (`PRAGMA foreign_keys`)

**Onde:** `data/connection_db.py`, função `get_connection`, logo depois do `connect(path_db)` (linha 49).

**Por que:** o SQLite vem com a checagem de chaves estrangeiras desligada, e essa configuração não fica salva no arquivo: precisa ser ligada em toda conexão. Sem ela, o banco aceita um lote apontando para um produto que não existe, e o `REFERENCES` do schema vira só enfeite.

```python
connection = connect(path_db)
connection.execute("PRAGMA foreign_keys = ON")     # vale só para esta conexão
cursor = connection.cursor()
```

Aproveite e apague, na docstring do mesmo arquivo (linha 17), a frase que diz que o `PRAGMA foreign_keys` não é ativado.

**Como conferir:** rode no terminal o teste abaixo. Com o PRAGMA ligado, ele precisa dar erro `FOREIGN KEY constraint failed`.

```python
python -c "
from data.connection_db import get_connection
with get_connection('test_batch_control.db') as cur:
    cur.execute(\"INSERT INTO lotes (cod_produto, lote, quantidade_entrada)\"
                \" VALUES (-1, 'X', 1)\")
"
```

> **Atenção:** faça esse teste só depois do item 1.3 (banco recriado). Como dá erro, o `get_connection` faz rollback e nada fica gravado.

### 1.2 Criar o banco a partir do schema na tela de carregamento

**Onde:** arquivo novo `data/database_setup.py` e `src/bootstrap/loader.py` (lista `steps`, linha 52).

**Por que:** hoje o app só sabe abrir um banco que já existe. A ideia é: na primeira vez, o app cria o arquivo e roda o `schema.sql` nele; nas próximas, ele vê que o banco já está pronto e não faz nada.

Como o app sabe se o banco já está pronto? Todo arquivo SQLite tem um número guardado dentro dele chamado `user_version`. Ele começa em 0 e o SQLite nunca mexe nele: quem decide o que ele significa é você. A convenção aqui é: 0 = banco vazio, 1 = schema versão 1 aplicado.

```python
# data/database_setup.py
import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1


def ensure_database(db_path: Path, schema_path: Path) -> None:
    """Cria as tabelas do banco se ele ainda estiver vazio (user_version = 0)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)           # se o arquivo não existe, nasce vazio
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

**Por que o BEGIN/COMMIT?** Eles transformam o schema inteiro numa coisa só: ou tudo é criado e a versão vira 1, ou, se der erro no meio, nada fica gravado. Sem isso, um erro na linha 120 do schema deixaria um banco pela metade.

No Loader, a nova etapa entra em primeiro lugar, antes de conectar:

```python
# src/bootstrap/loader.py
from data.database_setup import ensure_database
from src.paths import data_path

steps = [
    ("Preparando banco de dados...", self._step_prepare_database),           # nova
    ("Conectando ao banco...", self._step_connect),
    ("Carregando produtos...", self._step_load_cards_low_stock),
    ...
]

def _step_prepare_database(self) -> None:
    ensure_database(data_path(DATABASE_NAME), data_path("schema.sql"))
```

> **Atenção:** os `.db` de hoje já têm tabelas, mas o `user_version` deles é 0 (ninguém nunca mudou). Se você ligar essa etapa sem apagar os arquivos antigos, ela vai tentar criar tudo de novo e dar `table produtos already exists`. Por isso o item 1.3 vem junto.

**Como conferir:** apague o `.db`, abra o app e depois rode `sqlite3 data/batch_control.db "PRAGMA user_version"`. Tem que aparecer 1. Abra o app de novo: não pode dar erro, porque a etapa pula a criação.

### 1.3 Recriar os dois bancos (e criar um seed para o de teste)

**Onde:** `data/batch_control.db`, `data/test_batch_control.db` e dois arquivos novos: `data/seed_test.sql` e `data/create_test_db.py`.

**Por que:** os dois arquivos ainda têm a tabela `lotes` antiga (com `saldo_atual`) e as views antigas. O de produção está vazio: é só apagar que o item 1.2 recria. O de teste é diferente: os testes de estoque baixo esperam produtos específicos (MCB201 com saldo 150, V720-D crítico), então ele precisa nascer com dados. É isso que um seed faz: um arquivo de INSERTs que enche um banco recém-criado.

#### A armadilha do seed com trigger

O trigger `trg_movimentacao_entrada` cria a ENTRADA sozinho quando um lote é inserido. Então o seed deve ter só produtos, lotes e as saídas. Se ele trouxer as ENTRADAs prontas, cada lote fica com entrada em dobro e o saldo dobra. Exemplo:

| Lote LT2024001 | Seed só com o lote | Seed com lote + ENTRADA pronta |
|----------------|--------------------|--------------------------------|
| ENTRADA criada pelo trigger | 500 | 500 |
| ENTRADA vinda do seed | - | 500 |
| SAIDA vinda do seed | 150 | 150 |
| Saldo calculado na view | 350 (certo) | 850 (errado) |

**Passo A:** converter os dados antigos uma única vez. No banco antigo cada lote tem `quantidade_entrada` e `saldo_atual`. No novo, o saldo é calculado, então a diferença entre os dois vira uma SAIDA. O comando `ATTACH` deixa o SQLite ler dois arquivos ao mesmo tempo (o antigo ganha o apelido `old`).

```bash
# rodar da raiz do projeto, ANTES de apagar o banco de teste antigo
mv data/test_batch_control.db /tmp/old_test.db
python - <<'EOF'
import sqlite3
from data.database_setup import ensure_database
from src.paths import data_path
ensure_database(data_path("test_batch_control.db"), data_path("schema.sql"))
conn = sqlite3.connect(data_path("test_batch_control.db"))
conn.executescript("""
ATTACH '/tmp/old_test.db' AS old;
INSERT INTO produtos (id_produto, nome_produto, empresa, saldo_min,
                       cod_sku, consumo_mensal, ativo)
    SELECT id_produto, nome_produto, empresa, saldo_min,
           cod_sku, consumo_mensal, ativo
    FROM old.produtos;
INSERT INTO lotes (id_lote, cod_produto, lote, nota_fiscal,
                    data_fabricacao, data_validade, quantidade_entrada)
    SELECT id_lote, cod_produto, lote, nota_fiscal,
           data_fabricacao, data_validade, quantidade_entrada
    FROM old.lotes;                       -- o trigger cria as 14 ENTRADAs aqui
INSERT INTO movimentacao (id_lote, quantidade, tipo_movimentacao, observacao)
    SELECT id_lote, quantidade_entrada - saldo_atual, 'SAIDA', 'Saída de teste'
    FROM old.lotes WHERE saldo_atual < quantidade_entrada;
""")
conn.commit()
conn.close()
EOF
```

**Passo B:** salvar o seed em arquivo. O modo `.mode insert` do sqlite3 imprime cada linha como um INSERT. Repare no filtro que tira as ENTRADAs:

```bash
sqlite3 data/test_batch_control.db \
  ".mode insert produtos"     "SELECT * FROM produtos;" \
  ".mode insert lotes"        "SELECT * FROM lotes;" \
  ".mode insert movimentacao" \
      "SELECT * FROM movimentacao WHERE tipo_movimentacao <> 'ENTRADA';" \
  > data/seed_test.sql
```

**Passo C:** um script para recriar o banco de teste quando quiser. Daqui para frente você não precisa mais do banco antigo: o seed é a fonte dos dados de teste, assim como o schema é a fonte da estrutura.

```python
# data/create_test_db.py   (rodar com: python -m data.create_test_db)
import sqlite3
from data.database_setup import ensure_database
from src.paths import data_path

db = data_path("test_batch_control.db")
db.unlink(missing_ok=True)                       # apaga o antigo
ensure_database(db, data_path("schema.sql"))     # cria a estrutura (user_version = 1)
conn = sqlite3.connect(db)
conn.executescript(data_path("seed_test.sql").read_text(encoding="utf-8"))
conn.commit()
conn.close()
```

> **Atenção:** não crie o banco de teste com `sqlite3 arquivo.db < schema.sql`. Assim o `user_version` fica 0 e, na hora que o app abrir, o item 1.2 tenta criar as tabelas de novo e quebra. Use sempre o `ensure_database`.

**Banco de produção:** é só `rm data/batch_control.db`. O Loader recria vazio. Lembre que hoje o Loader usa `DATABASE_NAME = "test_batch_control.db"` (linha 18); troque para o de produção quando for usar de verdade.

**Como conferir:** veja a seção 1.4.

### 1.4 Conferir que a Parte 1 deu certo

```bash
.venv/bin/python -m pytest -q        # esperado: 66 passed, 1 xfailed
git restore data/test_batch_control.db   # os testes alteram o .db: volta ao salvo
```

- Antes da Parte 1: 62 passaram e 4 falharam. As 4 falhas eram todas de estoque baixo, por causa da coluna `saldo_produto` que não existe no banco antigo.
- Abra o app: a tela de carregamento deve passar por `Preparando banco de dados...` e a home deve mostrar 3 cards de estoque baixo.
- O `git restore` só funciona se o banco novo estiver commitado. Faça um commit com o schema, o seed e o `.db` novo de teste juntos.

---

## Parte 2: alinhar as regras do Python com os triggers

O banco agora é a segunda camada de proteção (os triggers). A primeira continua sendo o Python, que mostra uma mensagem amigável antes de o banco barrar. As duas precisam seguir a mesma regra, senão o usuário vê um erro técnico em vez da mensagem bonita.

### 2.1 Excluir produto: checar lote, e não só saldo

**Onde:** `src/service/product_service.py`, `delete_product` (linha 80) e um método novo `has_batches` no `ProductRepository`.

**Por que:** o trigger `trg_bloqueio_delete_produto_por_lote` barra o delete se o produto tem qualquer lote, mesmo com saldo 0. Já o service só pergunta `has_balance` (saldo maior que 0). Resultado: um produto com lote zerado passa no Python, chega no banco e estoura um `IntegrityError`, em vez da mensagem amigável.

```python
# ProductRepository
def has_batches(self, cod_sku: int) -> bool:
    """True se o produto tem pelo menos um lote cadastrado."""
    with get_connection(self._database_name) as cursor:
        cursor.execute("SELECT 1 FROM lotes WHERE cod_produto = ? LIMIT 1", (cod_sku,))
        return cursor.fetchone() is not None
```

**Por que `SELECT 1 ... LIMIT 1`?** Você só quer saber se existe. O SQLite para no primeiro lote que achar, em vez de contar todos. E `fetchone()` devolve `(1,)` ou `None`, que vira `True` ou `False`.

No service, troque a pergunta do delete para `has_batches`. Não apague o `has_balance`: a tela de edição ainda usa ele (próximo item). Repare que `has_batches` recebe o `cod_sku` (é ele que a tabela `lotes` guarda), e não o id do produto.

**Como conferir:** cadastre um produto, um lote para ele e uma SAIDA que zere o saldo. Tente excluir: tem que aparecer a sua mensagem, e não um erro do SQLite.

### 2.2 A regra de bloquear produto conflita com a de excluir

**Onde:** `src/gui/components/product_frame/product_controller.py`, linha 183. Ao mudar o status (ativar/bloquear), o controller chama `has_balance` e, se houver saldo, mostra `Não é possível bloquear um produto com saldo ativo`.

Juntando com a regra nova de exclusão, fica assim:

| Situação do produto | Excluir | Bloquear |
|---------------------|---------|----------|
| Sem nenhum lote | Pode | Pode |
| Com lote, saldo 0 | Não (trigger) | Pode |
| Com lote, saldo maior que 0 | Não (trigger) | Não (controller) |

**Por que isso importa:** antes da refatoração o `has_balance` devolvia True para todo produto (o bug do LEFT JOIN), então ninguém conseguia bloquear nada e o conflito ficava escondido. Agora ele funciona, e a última linha da tabela aparece de verdade.

> **Decisão sua:** um produto com estoque deve poder ser bloqueado? Se sim (por exemplo, para parar de vender um produto com recall), tire a checagem da linha 183. Se não ("primeiro zere o estoque, depois bloqueie"), está certo como está; só vale deixar a mensagem mais clara, dizendo o que o usuário precisa fazer.

### 2.3 Estoque baixo agora mostra produtos sem lote

**Onde:** `product_repository.py`, linha 278 (`get_active_product_cards_lower_minimum_balance`).

**O que mudou:** a view antiga usava INNER JOIN, então um produto sem lote sumia da lista. A nova usa LEFT JOIN + COALESCE, então ele aparece com saldo 0, e 0 é sempre menor que o mínimo. Exemplo: cadastrou o produto hoje e ainda não chegou nenhum lote, e ele já aparece como crítico na home.

Ligado a isso (a auditoria chamou de P2): o nível `SEM_ESTOQUE` existe no enum `StockLevel`, mas nunca é usado. Saldo 0 hoje vira `CRITICO`.

> **Decisão sua:** produto sem lote deve aparecer na home? Se não, adicione `AND saldo_produto > 0` no WHERE ou use o `SEM_ESTOQUE` para saldo 0 e mostre esse caso diferente na tela. Lembre que mudar isso muda o que os testes de estoque baixo esperam.

---

## Parte 3: bugs que a auditoria de testes já tinha achado

Vêm do `anotacoes/RELATORIO_AUDITORIA_TESTES.md`. Não têm a ver com o banco novo, mas estão abertos:

| Prioridade | Problema | Situação |
|------------|----------|----------|
| P0 | `ProductRepository.update()`: o `return` está dentro do `for`, então só o primeiro campo alterado é salvo. | Aberto |
| P1 | `delete`/`update` com um id que não existe devolvem 0 e não levantam `ProductNotFoundError`. | Aberto |
| P1 | `has_balance()` devolvia True para qualquer produto. | Resolvido na refatoração |
| P1 | `sku_exists()` não achava produto sem lote (a view usava INNER JOIN). | Resolvido pela view nova (LEFT JOIN); vale um teste |
| P2 | `SEM_ESTOQUE` nunca usado. | Ver item 2.3 |

Sobre o 1 xfailed nos testes: é o bug P0. O teste está marcado com `@pytest.mark.xfail(strict=True)`, que significa "eu sei que este teste falha". Quando você corrigir o update, o teste vai passar, e com `strict=True` isso conta como erro (XPASS). É de propósito: o pytest avisa para você tirar a marcação.

Ideia da correção do P0: monte o SET com todos os campos e rode um UPDATE, devolvendo o `rowcount` só no final:

```python
campos = ", ".join(f"{nome} = ?" for nome, _ in list_to_update)
valores = [valor for _, valor in list_to_update]
cursor.execute(f"UPDATE produtos SET {campos} WHERE id_produto = ?", (*valores, id))
return cursor.rowcount          # fora do for
```

> **Atenção:** os nomes dos campos entram na string do SQL. Garanta que `list_to_update` só contenha nomes de colunas que vêm do seu código (do DTO), nunca texto digitado pelo usuário, porque nome de coluna não pode ir como parâmetro `?`.

---

## Parte 4: documentação desatualizada

Documentação errada é pior que nenhuma: daqui a 3 meses você (ou uma IA) vai confiar nela. O que ficou para trás:

| Arquivo | O que está velho |
|---------|------------------|
| `docs/modelo-de-dados.md` | Praticamente tudo: lotes com `saldo_atual`, views antigas e sem os triggers novos. Vale reescrever olhando o `schema.sql`. |
| `docs/arquitetura.md` | Linha 158: a consulta de estoque baixo ainda fala em `saldo_atual`. |
| `anotacoes/RELATORIO_AUDITORIA_TESTES.md` | Fala do worktree `Batch-Control-test-audit`, que já foi removido. Atualize a tabela de bugs (Parte 3). |

> **Dica:** para achar o que sobrou, rode `rg -n -w saldo_atual docs`. O `-w` busca só a palavra inteira, então não pega `saldo_atual_total`, por exemplo.

---

## Parte 5: para depois (quando for gerar o executável)

Nada disso é urgente: só passa a importar quando você gerar o `.exe`/binário com o PyInstaller. Fica aqui para você já entender o porquê.

### 5.1 O banco não pode morar dentro da pasta do programa

Pastas como `C:\Program Files` não deixam o usuário comum gravar arquivos, e uma atualização do programa apagaria o banco junto. O lugar certo é a pasta de dados do usuário:

```python
import os, sys
from pathlib import Path

def user_data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ["APPDATA"])                     # C:\Users\voce\AppData\Roaming
    else:
        base = Path.home() / ".local" / "share"                 # /home/voce/.local/share
    return base / "BatchControl"
```

### 5.2 O `schema.sql` precisa ir junto no executável

O PyInstaller só empacota o código Python. O `schema.sql` tem que ir com `--add-data`. Quando o programa roda, os arquivos ficam numa pasta temporária, cujo caminho está em `sys._MEIPASS`:

```bash
pyinstaller main.py --add-data "data/schema.sql:data"              # no Windows o separador é ;
```

```python
def resource_path(relativo: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))            # no executável ou rodando normal
    return base / relativo
```

Resumindo: o schema vem de `resource_path` (somente leitura, vai junto no programa) e o `.db` vai para `user_data_dir` (onde dá para gravar, e sobrevive às atualizações).

### 5.3 Migrações: quando o banco de produção tiver dados

Hoje você pôde apagar e recriar porque produção está vazia. Depois que tiver dados reais, nunca mais faça isso. Uma mudança no schema vira uma migração: um passo que altera o banco existente. O `user_version` diz quais passos já rodaram:

```python
MIGRACOES = {
    2: "ALTER TABLE produtos ADD COLUMN fornecedor TEXT;",
    3: "CREATE INDEX idx_lotes_validade ON lotes(data_validade);",
}

versao = conn.execute("PRAGMA user_version").fetchone()[0]
for numero in sorted(MIGRACOES):
    if numero > versao:                          # só roda o que falta
        conn.executescript(
            f"BEGIN; {MIGRACOES[numero]} PRAGMA user_version = {numero}; COMMIT;"
        )
```

Exemplo: um cliente com o banco na versão 1 que instala a versão nova do programa roda a migração 2 e depois a 3. Um cliente que já estava na 2 roda só a 3. O `schema.sql` continua descrevendo o banco completo, para quem instala do zero.

### 5.4 Ajustes opcionais no schema

- `saldo_min` e `consumo_mensal` não têm `NOT NULL`. Lembra que o CHECK deixa NULL passar? Hoje dá para gravar um produto com `saldo_min` NULL.
- As views `products_card` e `products_information` têm um `GROUP BY` que não faz nada (não há SUM nem COUNT nelas). Pode tirar.
- Nos triggers, `WHEN EXISTS (...) <> 0`: o EXISTS já devolve 1 ou 0, então o `<> 0` sobra.
- Os dois triggers de delete de produto (por lote e por saldo) rodam no mesmo evento, e o SQLite não garante a ordem. Se um produto cair nos dois, qualquer uma das mensagens pode aparecer. Se quiser sempre a mesma mensagem, junte os dois num trigger só.
- Opcional: um prefixo `vw_` nas views (`vw_saldo_lotes`) deixa claro no código o que é view e o que é tabela.

> **Atenção:** se mudar o schema depois de criar o seed, recrie os bancos (`python -m data.create_test_db`) e rode os testes. Enquanto produção estiver vazia, isso basta, sem migração.

---

## Parte 6: checklist final

| | Item | Tarefa |
|---|------|--------|
| [ ] | 1.1 | `PRAGMA foreign_keys = ON` no `get_connection` |
| [ ] | 1.2 | `data/database_setup.py` com `ensure_database` |
| [ ] | 1.2 | Etapa `"Preparando banco de dados..."` como primeira do Loader |
| [ ] | 1.3 | Dados antigos convertidos e `data/seed_test.sql` gerado (sem ENTRADAs) |
| [ ] | 1.3 | `data/create_test_db.py` criado e rodado |
| [ ] | 1.3 | `data/batch_control.db` apagado (o app recria) |
| [ ] | 1.4 | pytest: 66 passed, 1 xfailed; o app abre com 3 cards |
| [ ] | 1.4 | Commit: schema + seed + script + `.db` de teste |
| [ ] | 2.1 | `has_batches` no repository e `delete_product` usando ele |
| [ ] | 2.2 | Decidido: produto com saldo pode ser bloqueado? |
| [ ] | 2.3 | Decidido: produto sem lote aparece no estoque baixo? E o `SEM_ESTOQUE`? |
| [ ] | 3 | Bug do update (P0) corrigido e marcação xfail removida |
| [ ] | 3 | delete/update com id inexistente levantando `ProductNotFoundError` |
| [ ] | 4 | `docs/modelo-de-dados.md`, `arquitetura.md` e relatório de auditoria atualizados |
| [ ] | - | `graphify update .` depois de mexer no código |

---

## Comandos úteis para essa manutenção

> **Dica:** `:memory:` cria um banco só na memória, que some ao fechar. É o jeito mais rápido de ver se o `schema.sql` tem erro de sintaxe antes de recriar os bancos de verdade.

| Para quê | Comando |
|----------|---------|
| Ver o que mudou no schema | `git diff HEAD~1 -- data/schema.sql` |
| Achar quem usa uma coluna | `rg -n -w saldo_produto src test` |
| Subir uma camada (quem chama o método) | `rg -n "has_balance\(" src` |
| Ver as colunas de uma tabela/view | `sqlite3 data/test_batch_control.db "PRAGMA table_info(saldo_lotes)"` |
| Listar triggers e views | `sqlite3 arquivo.db "SELECT type, name FROM sqlite_master WHERE type IN ('trigger','view')"` |
| Conferir se a consulta usa um índice | `sqlite3 arquivo.db "EXPLAIN QUERY PLAN SELECT ..."` |
| Testar o schema sem tocar nos `.db` | `sqlite3 :memory: ".read data/schema.sql"` |
