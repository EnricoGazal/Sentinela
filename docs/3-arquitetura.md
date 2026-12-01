# 3. Arquitetura

## Plano macro: monolito modular

O Sentinela é um **monolito modular**: um único processo implantável (CLI ou servidor `uvicorn`),
organizado internamente em módulos com responsabilidade única e acoplados por abstrações, não por
rede. Ver [ADR-0001](../adrs/0001-monolito-modular-em-pacote-unico.md).

**Quando adotar:** o volume e a complexidade do domínio (dois formatos de entrada, um conjunto de
regras de classificação) não justificam o custo operacional de serviços distribuídos — um time de
4 a 6 pessoas consegue entender e implantar o sistema inteiro sem coordenar deploys separados.

**Quando evitar (e por que não se aplica aqui):** um monolito modular vira problema quando partes
do sistema precisam escalar independentemente (ex.: ingestão de milhões de eventos por segundo
exigindo mais instâncias do que a classificação) ou quando times diferentes precisam deployar sem
coordenação. Nenhum dos dois é o caso: o volume é de lotes sob demanda, não um fluxo contínuo em
escala, e um time só mantém o repositório inteiro.

**Custo real:** nenhum componente pode escalar nem falhar isoladamente — se o processo cai, CLI e
API caem juntas. Aceitável porque nenhuma parte tem um perfil de carga ou disponibilidade
diferente das demais.

### Dois estilos considerados e descartados

| Estilo | Por que foi descartado |
|---|---|
| **Microsserviços** (ingestão, triagem e fila como serviços separados) | Nenhuma parte precisa escalar independente das outras; o custo de rede, versionamento de contrato entre serviços e infraestrutura de deploy não tem contrapartida em benefício, para um sistema deste tamanho. |
| **Arquitetura orientada a eventos** (fila de mensagens entre ingestão e classificação, ex. um broker) | Os eventos chegam em lote (arquivo ou corpo HTTP), não como um fluxo contínuo que precise de desacoplamento assíncrono. Introduzir um broker agora seria complexidade sem um problema real de contrapartida (over-engineering). |

## Plano interno: organização por camada de responsabilidade

O código é organizado por responsabilidade, não por uma arquitetura hexagonal ou MVC formal — ver
[ADR-0003](../adrs/0003-organizacao-por-camadas-de-dominio.md). A pasta:

```
src/sentinela/
  dominio.py          # tipos de domínio: Alerta, Decisao, enums, exceções
  ingestao.py          # adaptadores: normalizam formatos externos para Alerta
  triagem.py            # regras de classificação + decoração com reputação
  fila.py                # ordena alertas triados por prioridade
  observabilidade.py      # log estruturado (padrão transversal)
  entrada/
    cli.py                # ponto de entrada via linha de comando
    api.py                # ponto de entrada via HTTP (FastAPI)
```

Cada módulo depende do anterior por uma abstração (`Protocol`), nunca por uma classe concreta de
outro módulo além da camada imediatamente anterior — é o que permite testar `fila.py` com um
`Classificador` falso, sem precisar de `ingestao.py` nem de regras reais (ver
`tests/test_fila.py`).

## C4 — Contexto

```mermaid
graph TD
    Analista["Analista de segurança (pessoa)"]
    Sentinela["Sentinela (sistema)"]
    Firewall["Ferramenta de firewall (sistema externo)"]
    EmailGW["Gateway de e-mail (sistema externo)"]

    Firewall -- "arquivo/chamada: eventos deny/allow/flag" --> Sentinela
    EmailGW -- "arquivo/chamada: eventos verdict" --> Sentinela
    Sentinela -- "fluxo: fila de investigação ordenada" --> Analista
```

## C4 — Contêineres

```mermaid
graph TD
    Analista["Analista de segurança"]
    CLI["CLI sentinela (processo Python)"]
    API["API HTTP (FastAPI/uvicorn)"]
    Core["Núcleo de triagem (biblioteca: dominio, ingestao, triagem, fila)"]
    Logs["Logs estruturados (stdout/stderr)"]

    Analista -- "chamada: linha de comando" --> CLI
    Analista -- "chamada: HTTP POST /triagem" --> API
    CLI -- "chamada" --> Core
    API -- "chamada" --> Core
    CLI -- "fluxo" --> Logs
    API -- "fluxo" --> Logs
```

## C4 — Componentes (dentro do núcleo de triagem)

```mermaid
graph TD
    Ingestao["ingestao.py: FirewallAdapter, EmailAdapter"]
    Dominio["dominio.py: Alerta, Decisao"]
    Triagem["triagem.py: CadeiaDeRegras, ClassificadorComReputacao"]
    Fila["fila.py: FilaDeInvestigacao"]

    Ingestao -- "chamada: normalizar(evento) -> Alerta" --> Dominio
    Triagem -- "chamada: classificar(contexto) -> Decisao" --> Dominio
    Fila -- "chamada: ordenar(alertas)" --> Triagem
    Fila -- "chamada" --> Dominio
```

Correspondência com o código:
[FirewallAdapter](../src/sentinela/ingestao.py#FirewallAdapter),
[EmailAdapter](../src/sentinela/ingestao.py#EmailAdapter),
[Alerta](../src/sentinela/dominio.py#Alerta),
[Decisao](../src/sentinela/dominio.py#Decisao),
[CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras),
[ClassificadorComReputacao](../src/sentinela/triagem.py#ClassificadorComReputacao),
[FilaDeInvestigacao](../src/sentinela/fila.py#FilaDeInvestigacao).

## Diagrama de sequência — triar um lote via CLI

```mermaid
sequenceDiagram
    actor Analista
    participant CLI as cli.main
    participant Ing as FirewallAdapter/EmailAdapter
    participant Triagem as ClassificadorComReputacao
    participant Fila as FilaDeInvestigacao
    participant Log as observabilidade

    Analista->>CLI: sentinela eventos.json
    CLI->>CLI: ler_eventos(caminho)
    loop para cada evento
        CLI->>Ing: normalizar(evento)
        Ing-->>CLI: Alerta
    end
    CLI->>Fila: ordenar(alertas)
    loop para cada alerta
        Fila->>Triagem: classificar(contexto)
        Triagem-->>Fila: Decisao
    end
    Fila-->>CLI: lista de AlertaTriado
    loop para cada AlertaTriado
        CLI->>Log: registrar_decisao(alerta, decisao)
    end
    CLI-->>Analista: fila impressa, ordenada por prioridade
```

Fluxo correspondente no código: [main](../src/sentinela/entrada/cli.py#main) orquestra
[normalizar_todos](../src/sentinela/entrada/cli.py#normalizar_todos),
[FilaDeInvestigacao.ordenar](../src/sentinela/fila.py#FilaDeInvestigacao) e
[registrar_decisao](../src/sentinela/observabilidade.py#registrar_decisao), nessa ordem.

As fontes Mermaid destes diagramas estão em `diagrams/`.
