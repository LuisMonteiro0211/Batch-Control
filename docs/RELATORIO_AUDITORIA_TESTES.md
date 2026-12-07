# Relatório de auditoria de testes — Batch-Control

**Branch:** `test/logic-audit`  
**Worktree (isolado):** `/home/luismonteiro/Projetos/Batch-Control-test-audit`  
**Repo principal:** `/home/luismonteiro/Projetos/Batch-Control` (inalterado pelo agente)  
**Data:** 30/11/2025  

---

## 1. Resumo executivo

| Métrica | Antes | Depois |
|---------|-------|--------|
| Arquivos de teste | 5 (+ connection_test) | 9 + `conftest.py` |
| Suíte coletável | Não | Sim |
| Bugs documentados | 0 | **5** (seção 3) |
| `xfail` de regressão | 0 | 1 |

```bash
cd /home/luismonteiro/Projetos/Batch-Control-test-audit
python -m pytest test/ -v
```

---

## 2. Alterações

- Corrigidos imports (`build_product_create_dto`), `ProductDTO` completo, testes de estoque alinhados ao `test_batch_control.db`.
- Novos: `test_stock_level`, `test_helpers_extended`, `test_product_service`, `test_repository_logic`, `conftest.py`.

---

## 3. Furos de lógica

### P0 — `ProductRepository.update()` só aplica o primeiro campo

`return` dentro do `for` em `update()`. Teste: `test_update_applies_all_fields_in_diff_list` (`xfail strict`).

### P1 — `sku_exists()` depende da view `products_information`

Produto sem lote pode não ser detectado como SKU existente.

### P1 — `delete`/`update` com ID inexistente retornam `0` sem `ProductNotFoundError`

Testes: `test_delete_product_id_inexistente_retorna_zero_sem_excecao`.

### P1 — `has_balance()` não valida saldo &gt; 0

Qualquer linha na view basta.

### P2 — `SEM_ESTOQUE` não é usado; saldo 0 → `CRITICO`

---

## 4. Worktree para o agente

```bash
# Listar worktrees
cd /home/luismonteiro/Projetos/Batch-Control && git worktree list

# Trabalhar só na auditoria
cd /home/luismonteiro/Projetos/Batch-Control-test-audit

# Remover depois de mergear o PR
git worktree remove /home/luismonteiro/Projetos/Batch-Control-test-audit
git branch -d test/logic-audit   # após merge
```

---

*Atualize este arquivo apenas no worktree de testes.*