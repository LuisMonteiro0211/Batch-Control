# Fluxo: Main → Settings → Paths

## Main

Chama a função (em **Settings**) que descobre se o programa está rodando como executável ou não.

## Decisão: é executável?

### Sim
- Verifica/cria os diretórios com base nos caminhos do **Path**.

### Não
- Retorna os caminhos usados pelo sistema no **modo Dev**.

## Sobrescrita via `.env`

Caso exista um `.env`, chama a função do **Path** que sobrescreve os caminhos padrões.

## Resultado final

Um **Dataclass** com os caminhos padrões do sistema durante o momento.

## Diagrama

```mermaid
flowchart TD
    A[Main] --> B["Settings: descobre se é executável"]
    B -->|Sim| C["Verifica/cria diretórios com base nos caminhos do Path"]
    B -->|Não| D["Retorna caminhos usados no modo Dev"]
    C --> E{Tem .env?}
    D --> E
    E -->|Sim| F["Função do Path sobrescreve os caminhos padrões"]
    E -->|Não| G
    F --> G["Dataclass com os caminhos padrões do sistema"]
```
