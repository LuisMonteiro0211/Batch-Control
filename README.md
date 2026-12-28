# Batch-Control

Aplicação desktop para gerenciamento e rastreamento de lotes de produção, com controle de inventário e histórico de movimentações.

A interface é feita em CustomTkinter e os dados ficam em um banco SQLite local. Hoje o módulo de **produtos** está funcional. O módulo de **lotes** tem apenas a interface esboçada, e as **movimentações** existem só no banco.

## Funcionalidades atuais

**Inicialização**
- Tela de splash com barra de progresso enquanto os serviços e os dados iniciais são carregados.
- Se o carregamento falhar com um erro da aplicação, uma janela de erro é exibida e a janela principal não abre.

**Produtos** (menu lateral → *Produtos*)
- Tabela inicial com os produtos ativos cujo saldo está em até 1,5x o saldo mínimo, com ícone por nível de estoque: vermelho (crítico, saldo ≤ mínimo), amarelo (alerta, ≤ 1,5x o mínimo) e verde (normal).
- Cadastro de produto: nome, fabricante, saldo mínimo, código CHB (SKU) e consumo mensal, com validação dos campos e bloqueio de código duplicado.
- Busca por nome com atualização automática da tabela enquanto se digita (a partir de 2 caracteres). Ao apagar a busca, a tabela volta aos produtos com estoque baixo.
- Filtro (botão de funil) para incluir produtos bloqueados na busca.
- Edição de nome, empresa, saldo mínimo e status (ativo/inativo), com confirmação. Consumo, código e datas aparecem somente para leitura.
- Exclusão de produto com confirmação, bloqueada quando o produto possui saldo.

**Lotes** (menu lateral → *Lotes*)
- Ainda não implementado: o botão do menu não abre nenhuma tela. Os componentes visuais (`BatchFrame`, `NewBatchFrame`, `BatchTable`) existem, mas não estão ligados à aplicação.

## Stack

| Item | Uso |
|---|---|
| Python ≥ 3.10 (declarado no `pyproject.toml`) | Linguagem |
| [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) 5.2.2 | Interface gráfica (sobre Tkinter) |
| Pillow ≥ 10 | Carregamento e redimensionamento de ícones |
| SQLite (`sqlite3` da biblioteca padrão) | Banco de dados local |
| pytest ≥ 8 | Testes |

> O ambiente do autor usa Python 3.14. Veja a seção [Status e roadmap](#status-e-roadmap) sobre a compatibilidade com versões anteriores.

## Requisitos

- Python com o módulo `tkinter` disponível. Em algumas distribuições Linux ele vem em um pacote separado (ex.: `python3-tkinter` no Fedora, `python3-tk` no Debian/Ubuntu).
- `pip` e `venv`.

## Instalação

Na raiz do repositório:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # instala customtkinter, pillow e pytest
```

O `requirements.txt` lista só `customtkinter`, `darkdetect` e `packaging` e **não inclui Pillow nem pytest**. Se for usá-lo, instale-os junto:

```bash
pip install -r requirements.txt pillow pytest
```

## Como rodar

```bash
python main.py
```

Rode a partir da raiz do repositório, para que os imports `src.*` e `data.*` funcionem. O `.vscode/launch.json` já traz configurações de execução e depuração.

O banco usado pela aplicação é definido em `src/bootstrap/loader.py` (`DATABASE_NAME`). Hoje ele aponta para `data/test_batch_control.db`, porque é o único banco em `data/` que tem as views exigidas pelo repositório (veja [docs/modelo-de-dados.md](docs/modelo-de-dados.md)).

## Como rodar os testes

```bash
python -m pytest
```

O `pyproject.toml` já configura `pythonpath = ["."]` e `testpaths = ["test"]`.

Observações:
- Os testes usam o banco real `data/test_batch_control.db`. `test_create_product` insere e remove um produto, o que altera o arquivo do banco.
- **Parte da suíte está desatualizada em relação ao código:** `test_product_forms.py` importa `build_product_dto`, que não existe mais, e interrompe a coleta. Com `--continue-on-collection-errors`, há falhas em `test_helpers.py`, `test_product_lower.py` e `test_product_repository.py`. Hoje passam apenas os testes de conexão e parte dos testes do repositório.

## Estrutura de pastas

```
Batch-Control/
├── main.py                   # Ponto de entrada: splash → janela principal
├── pyproject.toml            # Metadados, dependências e configuração do pytest
├── requirements.txt          # Dependências (sem Pillow e pytest)
├── data/
│   ├── connection_db.py      # Context manager get_connection (commit/rollback)
│   ├── batch_control.db      # Banco sem as views exigidas pelo código
│   └── test_batch_control.db # Banco com dados de exemplo e views (usado pela app e pelos testes)
├── src/
│   ├── paths.py              # Caminhos absolutos (ícones e dados)
│   ├── bootstrap/            # Loader, AppContext, AppServices, DashboardData
│   ├── gui/                  # Janelas, controllers e componentes CustomTkinter
│   │   ├── app.py            # BatchControlApp (janela principal)
│   │   ├── app_controller.py # Navegação entre telas
│   │   ├── splash_screen.py
│   │   ├── interaction_window.py  # Diálogos de alerta/erro/sucesso/confirmação
│   │   ├── theme/            # Cores e fontes
│   │   └── components/       # Sidebar, tabelas, factories e telas de produto/lote
│   ├── forms/                # Validação dos dados brutos da GUI → DTOs
│   ├── service/              # Regras de negócio (ProductService)
│   ├── repository/           # Acesso ao SQLite (ProductRepository) e TypedDicts
│   ├── dtos/                 # DTOs imutáveis trocados entre camadas
│   ├── model/                # Modelo Product e classificação de estoque
│   ├── interface/            # Interface Entity e protocols de callbacks
│   ├── exceptions/           # Hierarquia de exceções da aplicação
│   ├── helpers/              # Conversões, validações e utilitários de imagem
│   └── icons/                # Ícones PNG da interface
├── test/                     # Testes pytest
├── docs/                     # Documentação detalhada
└── anotacoes/                # Notas, guias e relatórios
```

## Arquitetura em camadas

```
gui (frames)  →  controller  →  forms  →  service  →  repository  →  SQLite
```

- **GUI** (`src/gui`): monta os widgets e repassa as ações do usuário por callbacks. Não acessa service nem banco.
- **Controller** (`AppController`, `ProductController`): recebe os callbacks, usa os forms para validar, chama o service e exibe o resultado em janelas de interação.
- **Forms** (`src/forms`): validam e sanitizam os dados brutos (strings) e montam os DTOs.
- **Service** (`ProductService`): aplica as regras de negócio (SKU único, saldo antes de excluir, diferença de campos na edição, nível de estoque) e converte os resultados em DTOs.
- **Repository** (`ProductRepository`): executa o SQL e traduz os erros do SQLite para exceções da aplicação.

Detalhes, diagramas e fluxos em [docs/arquitetura.md](docs/arquitetura.md).

## Documentação

- [docs/arquitetura.md](docs/arquitetura.md): camadas, inicialização e fluxos de produto.
- [docs/modelo-de-dados.md](docs/modelo-de-dados.md): tabelas, views, triggers e mapeamento para os DTOs.
- [docs/padroes.md](docs/padroes.md): convenção de commits, docstrings, exceções e DTOs.
- [anotacoes/README.md](anotacoes/README.md): notas, guias em PDF/Markdown e relatórios.

## Status e roadmap

Em desenvolvimento (versão `0.1.0`).

- **Produtos:** cadastro, busca, filtro, edição e exclusão implementados.
- **Lotes:** só a interface esboçada; falta ligá-la à aplicação e criar service e repository de lotes. `BatchDTO`, `sanitize_date` e `InvalidDateError` já existem para esse fluxo.
- **Lotes a vencer no dashboard:** o `Loader` reserva `expiring_batches`, mas ainda atribui uma lista vazia.
- **Movimentações:** a tabela `movimentacao` existe no banco, sem código que a use.
- **Banco de produção:** `data/batch_control.db` não tem as views `products_information`, `products_card` e `saldo_produto`; por isso a aplicação usa o banco de testes.
- **Compatibilidade de versão:** `src/bootstrap/loader.py` anota `Callable[[str, float]]` (sem tipo de retorno). Até o Python 3.13 essa anotação é avaliada na definição da função e deve lançar `TypeError`; no 3.14 as anotações são avaliadas sob demanda. Isso ainda não foi testado em versões anteriores à 3.14.
- **Testes:** a suíte precisa ser atualizada (veja [Como rodar os testes](#como-rodar-os-testes)).

Pendências registradas pelo autor: [anotacoes/TODO.md](anotacoes/TODO.md).

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).
