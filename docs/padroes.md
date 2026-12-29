# Padrões do projeto

Convenções observadas no código e no histórico do Git. Elas descrevem o que o projeto já faz; não são regras novas.

## Commits

O histórico segue [Conventional Commits](https://www.conventionalcommits.org/) com a descrição em português:

```
tipo(escopo): descrição no presente, em minúscula
```

Exemplos reais:

```
feat(product): impede a exclusão de produto que ainda possui saldo ativo.
fix(gui): evita disparo repetido do trigger ao limpar a busca por nome
refactor(repository): retorna rowcount em update/delete e ajusta busca por nome.
docs(product): documenta criação de produto e normaliza saldo nulo
chore(test): atualiza banco de dados de testes.
```

**Tipos** (contagem nos 176 commits até `f3df01a`):

| Tipo | Commits | Uso no projeto |
|---|---|---|
| `feat` | 91 | Funcionalidade nova ou comportamento novo |
| `refactor` | 35 | Reorganização sem mudar comportamento (tipagem, extração, renomeação) |
| `chore` | 19 | Configuração, dependências, banco de testes, `.gitignore` |
| `fix` | 13 | Correção de bug |
| `test` | 5 | Criação ou atualização de testes |
| `docs` | 5 | Docstrings e documentação (há 1 commit com `doc`) |

**Escopos mais usados:** `gui` (81), `product` (32), `test`, `helpers`, `repository`, `forms`, `factory`, `service`, `exceptions`. O escopo costuma ser a camada ou o pacote afetado (`gui`, `repository`, `helpers`); `product` é usado para mudanças que atravessam as camadas no fluxo de produtos. Alguns commits não têm escopo (`feat: ...`, `test: ...`).

**Descrição:** verbo na 3ª pessoa do presente ("adiciona", "corrige", "implementa", "remove"). Os commits mais antigos usavam inicial maiúscula e ponto final; os mais recentes usam minúscula e, na maioria, sem ponto.

**Rodapé:** os commits trazem `Co-authored-by: Cursor <cursoragent@cursor.com>`.

**Atualização do banco de testes:** mudanças em `data/test_batch_control.db` vão em commits próprios, `chore(test): atualiza banco de dados de testes.`

**Branches:** o trabalho é feito em branches com prefixo de tipo (`feat/filter-blocked-products`, `feat/product-delete-button`, `refactor-dtos`) e integrado à `main`.

## Docstrings e comentários

- Idioma: português do Brasil, inclusive em mensagens de erro e textos da interface. Nomes de classes, métodos e campos de DTO são em inglês; colunas do banco e chaves dos dicionários brutos (`*RawData`, `TypedDict` do repositório) são em português.
- Formato Google: linha de resumo, parágrafo opcional e seções `Args:`, `Returns:`, `Raises:` (e `Yields:` em geradores).
- **Módulo:** docstring no topo com "Módulo de/do ..." e, quando útil, as seções `Métodos públicos:`, `Uso recomendado:` (exemplos `>>>`) e `Observações:`.
- **Classe:** os argumentos do construtor vão em `Args:` na docstring da classe; `__init__` não leva docstring própria.
- **Métodos privados** (`_build_widgets`, `_layout_widgets`, etc.): docstring de uma linha.
- Comentários de linha só quando explicam algo que o código não mostra, com `# ` seguido de espaço.

## Estrutura dos componentes da GUI

Os frames seguem o mesmo esqueleto:

```python
class AlgumFrame(CTkFrame):
    def __init__(self, master, ...callbacks):
        super().__init__(master)
        # guarda callbacks
        self._setup_ui()            # ou chamadas diretas abaixo

    def _configure_layout(self): ...   # tamanho, cores, borda
    def _build_widgets(self): ...      # cria widgets
    def _layout_widgets(self): ...     # posiciona (place com coordenadas fixas)
```

- Cores e fontes vêm sempre de `src.gui.theme` (`COLORS`, `FONTS`); `FONTS` só pode ser acessado depois que a janela raiz existe.
- Campos de entrada são criados pela `FieldFactory`, que devolve um `FormField` (wrapper com `get()`/`clear()`). Campos somente leitura devolvem `CTkEntry` direto.
- Ícones são carregados por nome com `icon_button`/`resize_image` (`src/helpers/image_helper.py`) a partir de `src/icons`.
- Diálogos ao usuário passam sempre pela `FactoryInteractionWindow`.
- Estados de tela usam enum (`ProductFrameState`) em vez de strings.

## Exceções

Todas as exceções da aplicação herdam de `BatchControlError` (`src/exceptions/exceptions.py`):

```
BatchControlError
├── NoChangesError
├── ValidationError
│   ├── InvalidDateError
│   └── NoSearchValueError        (declarada, ainda não lançada)
├── RepositoryError
│   ├── ProductNotFoundError
│   ├── DuplicateSkuError         (guarda .cod_sku)
│   ├── DatabaseOperationError
│   ├── DeleteProductError
│   └── UpdateProductError
├── ProductHasBalanceError
└── BootloaderError
```

Fluxo de tratamento:

| Camada | O que faz com erros |
|---|---|
| Repository | Captura `sqlite3.IntegrityError` → `DuplicateSkuError` e `sqlite3.DatabaseError` → `DatabaseOperationError`, sempre com `raise ... from e`. Lança `ProductNotFoundError` em consultas de item único sem resultado. |
| Forms | Lança `ValidationError` com mensagem pronta para o usuário. |
| Service | Lança erros de regra de negócio (`DuplicateSkuError`, `ProductHasBalanceError`, `NoChangesError`, `ProductNotFoundError`) e repassa os do repositório. |
| Controller | Captura as exceções específicas e mostra `str(e)` em `FactoryInteractionWindow.error_window`. |
| Boot | `SplashScreen.start` captura qualquer `BatchControlError` do Loader; `main.py` exibe a janela de erro e não abre a aplicação. `get_path()` roda antes da splash e não tem esse tratamento. |

Para importar: `from src.exceptions import ...` cobre as exceções de uso comum. `InvalidDateError` e `NoSearchValueError` só estão disponíveis em `src.exceptions.exceptions`.

## DTOs

Ficam em `src/dtos` e são `@dataclass(frozen=True)`, ou seja, imutáveis. Para alterar, gera-se uma cópia com `dataclasses.replace` (é assim que o service preenche `stock_level` e que o form monta o produto editado).

| DTO | Produzido por | Consumido por | Observação |
|---|---|---|---|
| `ProductCreateDTO` | `build_product_create_dto` | `ProductService.create_product` | Sem id e sem datas |
| `ProductDTO` | `ProductService.get_product_by_id`, `build_edit_product_dto` | `EditProductFrame`, `ProductService.update_product` | id, `created_at` e `updated_at` obrigatórios |
| `ProductCardDTO` | `ProductService` (buscas e estoque baixo) | `ProductTable` | `stock_level` preenchido pelo service |
| `SearchObjectTransfer` | Campo de busca (`FieldFactory.create_search_entry`) | `ProductController.trigger_search_product_by_name` | `(None, None)` significa busca limpa |
| `BatchDTO` | `NewBatchFrame.get_values_from_frame` | Ninguém ainda | Campos de negócio em string |

`ProductCreateDTO` e `ProductDTO` herdam os campos de negócio de `_ProductBaseDTO`.

Tipos auxiliares que **não** são DTOs, mas fazem parte do mesmo fluxo:
- `NewProductRawData` / `EditProductRawData` (`src/forms/product_form_types.py`): `TypedDict` com os valores brutos (strings) da GUI.
- `FullProductData` / `ProductCardDict` (`src/repository/types_repository.py`): `TypedDict` com as linhas retornadas pelo repositório.
- `Product` (`src/model/product.py`): modelo com os nomes das colunas, usado na inserção.

## Testes

- pytest, com arquivos `test/test_*.py` (e `test/connection_test.py`, também coletado pelo padrão `*_test.py`).
- Os testes de repositório e serviço usam o banco `data/test_batch_control.db` diretamente, sem fixtures nem banco temporário.
- Nomes no padrão `test_sucess_*` / `test_error_*` para os casos de sucesso e de erro.
