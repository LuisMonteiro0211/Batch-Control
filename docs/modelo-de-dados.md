# Modelo de dados

O banco é SQLite, acessado por `data/connection_db.py::get_connection(nome_do_arquivo)`, que resolve o arquivo em `data/`. Não há scripts de criação ou migração no repositório: o schema descrito aqui foi lido dos próprios arquivos `.db`.

## Arquivos de banco

| Arquivo | Conteúdo | Uso |
|---|---|---|
| `data/test_batch_control.db` | Tabelas, triggers, **views** e dados de exemplo (13 produtos, 14 lotes, 24 movimentações) | Usado pela aplicação (`Loader.DATABASE_NAME`) e pelos testes |
| `data/batch_control.db` | Só tabelas, índices e triggers, sem dados e **sem views** | Não é usado; o `ProductRepository` falharia nele, pois lê das views |

## Diagrama

```mermaid
erDiagram
    produtos ||--o{ lotes : "cod_sku = lotes.cod_produto"
    lotes ||--o{ movimentacao : "(cod_produto, lote) = (cod_produto, cod_lote)"

    produtos {
        INTEGER id_produto PK
        TEXT nome_produto "NOT NULL"
        TEXT empresa
        INTEGER saldo_min "DEFAULT 0"
        INTEGER cod_sku "NOT NULL UNIQUE"
        REAL consumo_mensal "DEFAULT 0"
        INTEGER ativo "DEFAULT 1"
        TEXT data_cadastro "DEFAULT CURRENT_TIMESTAMP"
        TEXT data_atualizacao "DEFAULT CURRENT_TIMESTAMP"
    }
    lotes {
        INTEGER id_lote PK
        INTEGER cod_produto "NOT NULL, FK produtos.cod_sku"
        TEXT lote "NOT NULL"
        TEXT nota_fiscal
        TEXT data_fabricacao
        TEXT data_validade
        INTEGER quantidade_entrada "DEFAULT 0"
        INTEGER saldo_atual "DEFAULT 0"
        TEXT data_cadastro
        TEXT data_atualizacao
    }
    movimentacao {
        INTEGER id_movimentacao PK
        INTEGER cod_lote "NOT NULL"
        INTEGER cod_produto "NOT NULL"
        INTEGER quantidade "NOT NULL"
        TEXT tipo_movimentacao "NOT NULL (ENTRADA/SAIDA nos dados)"
        TEXT observacao
        TEXT data_criacao
        TEXT data_atualizacao
    }
```

## Tabelas

### `produtos`
Catálogo de produtos. `cod_sku` é a chave de negócio (único) e é chamado de "Código CHB" na interface. `ativo` é 1 (ativo) ou 0 (bloqueado).

### `lotes`
Lotes de um produto, ligados por `cod_produto → produtos.cod_sku` (e não pelo `id_produto`). Restrição `UNIQUE (cod_produto, lote)` e índice `idx_lotes_cod_produto`. Cada lote guarda o próprio `saldo_atual`.

### `movimentacao`
Entradas e saídas por lote. A chave estrangeira composta `(cod_produto, cod_lote) → lotes(cod_produto, lote)` compara `cod_lote` (INTEGER) com `lote` (TEXT). Índice `idx_movimentacao_cod_lote`. Nenhum código da aplicação lê ou grava esta tabela ainda.

### Chaves estrangeiras
`get_connection` não executa `PRAGMA foreign_keys = ON`, então o SQLite **não** verifica as chaves estrangeiras declaradas.

## Triggers

`trg_produtos_atualizacao`, `trg_lotes_atualizacao` e `trg_movimentacao_atualizacao` atualizam `data_atualizacao` com `CURRENT_TIMESTAMP` após qualquer `UPDATE` na linha. As datas são texto no formato `AAAA-MM-DD HH:MM:SS` (UTC, padrão do SQLite).

## Views (somente em `test_batch_control.db`)

| View | Definição resumida | Usada por |
|---|---|---|
| `products_information` | `produtos.*` + `lotes.saldo_atual`, com **INNER JOIN** em lotes e `GROUP BY cod_sku` | `get_all`, `get_by_id`, `get_by_cod_sku` (e `sku_exists`) |
| `products_card` | `id_produto, cod_sku, nome_produto, empresa, saldo_min, ativo, saldo_atual` com **LEFT JOIN** em lotes e `GROUP BY cod_sku` | Busca por nome e produtos com estoque baixo |
| `saldo_produto` | `id_produto, cod_sku, saldo_atual` com LEFT JOIN em lotes, `GROUP BY id_produto, cod_sku, saldo_atual` | `has_balance` |
| `produto_view`, `lote_view`, `movimentacao_view` | `SELECT *` de cada tabela | Não usadas pelo código |

Comportamentos dessas views que afetam a aplicação:
- Por causa do INNER JOIN, `products_information` não lista produtos sem lote. Esses produtos aparecem na busca (via `products_card`), mas `get_by_id` lança `ProductNotFoundError` ao tentar editá-los.
- `saldo_atual` nas views é uma coluna sem agregação dentro de `GROUP BY`: o SQLite devolve o saldo de **um** dos lotes do produto, não a soma.
- Em `products_card`, produtos sem lote têm `saldo_atual` NULL. O helper `current_balance_from_db` converte esse valor para 0 na exibição.

## Do banco à GUI

```
linha SQLite (tuple)
   │  helpers.row_to_full_product_data / row_to_product_card_dict
   ▼
TypedDict (FullProductData / ProductCardDict)          ← src/repository/types_repository.py
   │  helpers.dict_to_product_dto / dict_to_product_card_dto (+ sort_level no service)
   ▼
DTO (ProductDTO / ProductCardDTO)                       ← src/dtos/product_dto.py
```

No caminho inverso, o cadastro monta um `Product` (`src/model/product.py`, com nomes iguais às colunas) a partir do `ProductCreateDTO`. A edição envia ao repositório uma lista `(coluna, valor)` gerada por `diff_product_dto`.

### Mapeamento de nomes

| Coluna (`produtos`) | `Product` | `ProductDTO` / `ProductCreateDTO` | `ProductCardDTO` | Chave em `*RawData` (forms) |
|---|---|---|---|---|
| `id_produto` | `id` | `id` | `product_id` | — |
| `nome_produto` | `nome_produto` | `name` | `product_name` | `nome_produto` |
| `empresa` | `empresa` | `product_firm` | `product_firm` | `empresa` |
| `saldo_min` | `saldo_min` | `minimun_balance` | `minimun_balance` | `saldo_min` |
| `cod_sku` | `cod_sku` | `product_code_chb` | `product_code_chb` | `cod_sku` |
| `consumo_mensal` | `consumo_mensal` | `consumption_monthly` | — | `consumo_mensal` |
| `ativo` | `ativo` (bool) | `product_status` (int) | `status` | `ativo` ("Ativo"/"Inativo", só na edição) |
| `data_cadastro` | `data_cadastro` | `created_at` (datetime) | — | — |
| `data_atualizacao` | `data_atualizacao` | `updated_at` (datetime) | — | — |
| `lotes.saldo_atual` (via view) | — | — | `current_balance` | — |

Em `ProductCardDict`, a coluna `cod_sku` vira a chave `codigo_sku`.
