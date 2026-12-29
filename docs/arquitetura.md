# Arquitetura

O Batch-Control é uma aplicação desktop em camadas. Cada camada conhece apenas a de baixo, e os dados trocados entre elas são DTOs imutáveis ou dicionários tipados (`TypedDict`).

## Camadas

```mermaid
flowchart TD
    subgraph GUI["GUI — src/gui"]
        APP[BatchControlApp] --> SIDEBAR[Sidebar]
        APP --> APPCTRL[AppController]
        PF[ProductFrame] --> NPF[NewProductFrame]
        PF --> EPF[EditProductFrame]
        PF --> PT[ProductTable]
        PF --> TLF[TopLevelFilter]
        PF --> FF["FieldFactory (busca com debounce)"]
    end

    APPCTRL --> PC[ProductController]
    PC -- cria e recebe callbacks --> PF
    PC --> IW[FactoryInteractionWindow]
    PC --> FORMS["forms/product_form<br/>build_product_create_dto<br/>build_edit_product_dto"]
    PC --> PS[ProductService]
    PS --> HELP["helpers<br/>conversões e diff_product_dto"]
    PS --> SL["model/stock_level<br/>sort_level"]
    PS --> PR[ProductRepository]
    PR --> CONN["data/connection_db<br/>get_connection"]
    CONN --> DB[("SQLite<br/>data/test_batch_control.db")]
```

| Camada | Onde | Responsabilidade | Não faz |
|---|---|---|---|
| GUI | `src/gui/components/**`, `app.py` | Cria e posiciona widgets, coleta valores brutos (`*RawData`), dispara callbacks | Não importa service nem repository |
| Controller | `app_controller.py`, `product_frame/product_controller.py` | Recebe callbacks, chama forms e service, captura exceções e mostra diálogos | Não acessa SQL |
| Forms | `src/forms` | Valida e sanitiza strings do formulário e monta `ProductCreateDTO`/`ProductDTO` | Não acessa banco |
| Service | `src/service/product_service.py` | Regras de negócio, conversão dict → DTO, cálculo do nível de estoque | Não conhece widgets |
| Repository | `src/repository` | SQL parametrizado, tradução de erros do SQLite, retorno em `TypedDict` | Não aplica regra de negócio |
| Dados | `data/connection_db.py` | Abre conexão, faz commit/rollback e fecha | — |

Componentes de apoio usados por várias camadas: `src/dtos`, `src/exceptions`, `src/helpers`, `src/model`, `src/interface` (contrato `Entity` e protocols dos callbacks), `src/settings` (modo de execução) e `src/paths.py` (caminhos).

### Inversão de dependência na GUI

Os frames não importam o controller. O `ProductController` cria o `ProductFrame` passando os próprios métodos como callbacks, tipados por `Callable` ou pelos protocols de `src/interface/protocols.py` (`SaveEditProductProtocol`, `DeleteProductProtocol`, `SearchProductByNameProtocol`). O frame repassa esses callbacks aos subcomponentes (formulários, tabela, campo de busca).

### Import circular evitado em `src/repository/__init__.py`

`helpers` importa `repository.types_repository`, e `repository.product_repository` importa `helpers`. Para evitar o ciclo, o `__init__` do pacote `repository` exporta seus nomes sob demanda via `__getattr__` (PEP 562).

## Inicialização

```mermaid
sequenceDiagram
    participant M as main.py
    participant P as src/paths.py
    participant S as SplashScreen
    participant L as Loader
    participant PS as ProductService
    participant A as BatchControlApp

    M->>P: get_path()
    P-->>M: BatchControlPath (dev ou prod)
    M->>S: SplashScreen(batch_control_paths) + mainloop()
    S->>L: Loader(on_progress, batch_control_path)
    S->>L: after(100 ms) → run()
    L->>L: _step_connect: ProductRepository + ProductService
    L->>PS: get_cards_low_stock()
    PS-->>L: List[ProductCardDTO]
    L->>L: _step_load_batches (lista vazia)
    L->>L: _step_prepare_interface (valida serviços)
    L-->>S: AppContext
    S->>S: destroy()
    alt erro BatchControlError
        M->>M: FactoryInteractionWindow.error_window
    else sucesso
        M->>A: BatchControlApp(context).run()
        A->>A: AppController cria ProductController (frame ainda não exibido)
    end
```

- O Loader roda na thread da GUI (agendado por `after`), não em background. O redesenho da splash é forçado com `update()` a cada etapa.
- `AppContext` carrega `services.product` e `dashboard_data.low_stock_products`, que vira a lista inicial da tabela de produtos.
- `ProductService.get_cards_low_stock` lança `ProductNotFoundError` quando nenhum produto está na faixa de estoque baixo. O Loader não trata esse caso, então a aplicação não abre com um banco sem produtos nessa situação.

- `get_path()` roda antes da splash, fora do tratamento de erros: uma falha ali encerra o programa sem janela de erro.
- **Estado atual:** `data/connection_db.py` ainda importa `data_path`, removida de `src/paths.py`. Por isso `main.py` falha com `ImportError` já nos imports; o fluxo acima descreve o código da inicialização, que só volta a executar quando essa dependência for resolvida.

### Caminhos e configuração

`src/settings` descobre o modo de execução e não importa `src/paths.py`; a dependência é só no sentido contrário. `src/paths.py` monta um `BatchControlPath` (`root`, `data_base`, `log`), imutável.

| Função | O que faz | Chamada na inicialização? |
|---|---|---|
| `get_path` | Caminhos padrão do modo atual, em cache. Não lê o `.env` nem cria pastas | Sim, por `main.py` |
| `prepare_environment` | Em produção, cria as pastas do usuário. Em desenvolvimento, não cria nada | Não: `Loader._make_dir` existe, mas está fora de `run()` |
| `have_env_file` | Carrega o `.env` e troca as pastas de dados e de log | Não: `Loader._env_configs` existe, mas está fora de `run()` |

Fluxo de `have_env_file`:

```mermaid
flowchart TD
    A["load_dotenv(env_path())"] --> B{"BATCH_CONFIG vale 1?"}
    B -->|"Não, ou ausente"| E[BootloaderError]
    B -->|Sim| C{"BATCH_CONTROL_DB ou<br/>BATCH_CONTROL_LOG preenchida?"}
    C -->|Não| D[Mantém os caminhos recebidos]
    C -->|Sim| F{"Pasta absoluta e existente?"}
    F -->|Não| E
    F -->|Sim| G[Novo BatchControlPath com as pastas trocadas]
```

- Variáveis já definidas no ambiente têm prioridade sobre as do `.env`.
- `BATCH_CONFIG` precisa valer `1`. Ausência ou qualquer outro valor, inclusive `0`, lança `BootloaderError`. A regra fica apenas em `src/paths.py` (`_value_is_valid` e `have_env_file`).
- O `BatchControlPath` guardado no Loader ainda não chega ao repositório, que recebe só o nome do banco (`DATABASE_NAME`).

## Navegação

`BatchControlApp` exibe a `Sidebar` e a `Homepage` (logo). Ao clicar em **Produtos**, a sidebar marca o botão e chama `AppController.on_click_product_button`, que destrói a homepage e posiciona o `ProductFrame` (`place(x=190, y=0)`). **Lotes** chama `on_click_batch_button`, que ainda não faz nada.

## Fluxos de produto

### Cadastro

```mermaid
sequenceDiagram
    actor U as Usuário
    participant NPF as NewProductFrame
    participant PC as ProductController
    participant F as build_product_create_dto
    participant PS as ProductService
    participant PR as ProductRepository

    U->>NPF: "Salvar Produto"
    NPF->>PC: _on_click_save_product()
    PC->>NPF: get_raw_values() → NewProductRawData
    PC->>F: valida e sanitiza
    F-->>PC: ProductCreateDTO (ou ValidationError)
    PC->>PS: create_product(dto)
    PS->>PR: sku_exists(cod_sku)
    PS->>PR: create(Product)
    PR-->>PS: id
    PS-->>PC: id
    PC->>U: janela de sucesso / erro
```

Erros tratados no controller: `ValidationError`, `DuplicateSkuError` e `DatabaseOperationError`. Depois do cadastro, o formulário não é limpo e a tabela não é recarregada.

### Edição

1. O botão **Editar** da `ProductTable` chama `ProductController.edit_product_mode(product_id)`.
2. O controller busca o `ProductDTO` (`ProductService.get_product_by_id`), guarda-o como original e, se o frame está em `ProductFrameState.NEW_PRODUCT`, troca o formulário de cadastro pelo `EditProductFrame`.
3. Em **Salvar Alterações**, `build_edit_product_dto` mescla os campos editáveis (nome, empresa, saldo mínimo, status) com o original.
4. Se o status mudou, o controller consulta `ProductService.has_balance` e bloqueia a alteração quando há saldo.
5. Se o DTO editado é igual ao original, exibe um alerta. Caso contrário, pede confirmação e chama `ProductService.update_product`, que usa `diff_product_dto` para gerar a lista `(coluna, valor)` e chama `ProductRepository.update`.
6. Em caso de sucesso, volta ao formulário de cadastro e recarrega a tabela com os produtos de estoque baixo.

### Exclusão

O botão de lixeira do `EditProductFrame` chama `_on_click_delete_product(id)`. Após confirmação, `ProductService.delete_product` verifica `has_balance` e lança `ProductHasBalanceError` se houver saldo; caso contrário, chama `ProductRepository.delete`.

### Busca por nome

```mermaid
sequenceDiagram
    actor U as Usuário
    participant E as Campo de busca (FieldFactory)
    participant PC as ProductController
    participant PS as ProductService
    participant PT as ProductTable

    U->>E: digita (KeyRelease)
    E->>E: debounce 300 ms (mín. 2 caracteres)
    E->>PC: search_product_by_name(texto)
    PC->>PC: lê filtro de bloqueados (ProductFrame.get_status_filter)
    PC->>PS: get_product_cards_by_name / get_all_product_cards_by_name
    PS-->>PC: List[ProductCardDTO] (ou ProductNotFoundError → mensagem na tabela)
    E->>PC: trigger_search_product_by_name(SearchObjectTransfer)
    PC->>PT: update_products_cards(cards)
```

Quando o campo é esvaziado com BackSpace, o campo de busca envia um `SearchObjectTransfer(None, None)` e o controller recarrega os produtos com estoque baixo.

## Classificação de estoque

`src/model/stock_level.py::sort_level(saldo_atual, saldo_min)`:

| Condição | Nível | Ícone na tabela |
|---|---|---|
| saldo = 0 ou saldo ≤ mínimo | `CRITICO` | `circle-alert_red.png` |
| mínimo < saldo ≤ 1,5x mínimo | `ALERTA` | `circle-alert_yellow.png` |
| saldo > 1,5x mínimo | `NORMAL` | `circle-alert_green.png` |

`StockLevel.SEM_ESTOQUE` está declarado, mas não é retornado. A consulta de estoque baixo do repositório usa o mesmo limite (`saldo_atual <= saldo_min * 1.5`).

## Janelas de interação

`src/gui/interaction_window.py` concentra os diálogos. `FactoryInteractionWindow` tem `alert_window`, `error_window`, `success_window` e `confirm_window`. Todos são modais (`grab_set` + `wait_window`): a chamada só retorna depois que o usuário fecha a janela, e `get_action()` informa se o botão principal foi clicado.
