# Teste que falhou

**Teste:** `test_batch_config_two_should_not_enable_override`  
**Arquivo:** `test/test_paths.py`  
**Resultado:** falhou

## O erro

O teste colocou `BATCH_CONFIG=2`.

A regra escrita no código diz: só o valor `1` liga a troca de pastas.

O código fez outra coisa. Com `BATCH_CONFIG=2`, ele ligou a troca e mudou a pasta de dados.

## O que o teste esperava

Com `BATCH_CONFIG=2`, `_build_paths()` deveria manter a pasta padrão:

```text
/home/luismonteiro/Projetos/Batch-Control/data
```

## O que aconteceu

`_build_paths()` trocou a pasta de dados para a pasta de teste:

```text
/tmp/.../custom_db
```

## Por que isso acontece

Em `src/settings/settings.py`, a função `file_env()` faz:

```python
return bool(int(have_env))
```

`int("2")` vira `2`.  
`bool(2)` vira verdadeiro.  
Por isso o valor `2` liga a troca, mesmo sem ser `1`.
