# 6. Padrões GoF

Referência: catálogo do [Refactoring Guru](https://refactoring.guru/pt-br/design-patterns).

## Chain of Responsibility (comportamental)

**Problema concreto:** a prioridade de um alerta depende de várias regras independentes
(entrega maliciosa, e-mail suspeito, evento suspeito), que precisam ser avaliadas em ordem até
uma se aplicar — sem que isso vire um `if/elif` que cresce a cada regra nova (ver
[docs/5-clean-code.md](5-clean-code.md#code-smell-evitado-desde-o-início)).

**Onde está:** [Regra](../src/sentinela/triagem.py#Regra) (o protocolo),
[EntregaMaliciosa](../src/sentinela/triagem.py#EntregaMaliciosa),
[EmailSuspeitoNaCaixa](../src/sentinela/triagem.py#EmailSuspeitoNaCaixa),
[EventoSuspeito](../src/sentinela/triagem.py#EventoSuspeito) e
[CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras), que percorre as regras na ordem
recebida e para na primeira que devolver uma `Decisao`.

```mermaid
classDiagram
    class Regra {
        <<Protocol>>
        +avaliar(contexto) Decisao
    }
    class EntregaMaliciosa
    class EmailSuspeitoNaCaixa
    class EventoSuspeito
    class CadeiaDeRegras {
        -_regras: tuple~Regra~
        +classificar(contexto) Decisao
    }
    Regra <|.. EntregaMaliciosa
    Regra <|.. EmailSuspeitoNaCaixa
    Regra <|.. EventoSuspeito
    CadeiaDeRegras o-- Regra
```

**Benefício:** uma regra nova é uma classe nova na lista passada a `CadeiaDeRegras` — provado na
prática pelo PR #3 (ver [docs/4-solid.md](4-solid.md#ocp--openclosed-principle)).

**Custo:** a correção depende da ordem das regras na tupla, e isso não é garantido pelo tipo —
colocar `EventoSuspeito` antes de `EmailSuspeitoNaCaixa` faria a regra mais genérica capturar o
caso antes da mais específica, sem nenhum erro de compilação ou de tipo avisando. `tests/test_triagem.py`
é o que garante essa ordem hoje, não a estrutura do código.

## Decorator (estrutural)

**Problema concreto:** a prioridade de um alerta deve subir se o indicador (IP ou domínio) tem
reputação maliciosa conhecida — mas essa checagem é uma preocupação adicional, não parte da regra
de classificação em si, e precisa poder ser ligada ou desligada sem duplicar a cadeia de regras.

**Onde está:** [ClassificadorComReputacao](../src/sentinela/triagem.py#ClassificadorComReputacao)
envolve qualquer [Classificador](../src/sentinela/triagem.py#Classificador) (tipicamente uma
`CadeiaDeRegras`), consulta a [Reputacao](../src/sentinela/triagem.py#Reputacao) e repassa um
`ContextoTriagem` com `malicioso` atualizado para o classificador interno — sem alterar a cadeia.
O mesmo padrão se repete uma segunda vez, para uma preocupação diferente: o padrão transversal de
observabilidade ([docs/7-transversal.md](7-transversal.md)) é implementado como mais um Decorator,
[ClassificadorObservado](../src/sentinela/observabilidade.py#ClassificadorObservado), que envolve
qualquer `Classificador` (inclusive um já decorado com reputação) e registra cada decisão em log
antes de devolvê-la — dois Decorators empilhados, cada um agregando uma preocupação sem que
nenhum saiba da existência do outro.

```mermaid
classDiagram
    class Classificador {
        <<Protocol>>
        +classificar(contexto) Decisao
    }
    class CadeiaDeRegras
    class ClassificadorComReputacao {
        -_classificador: Classificador
        -_reputacao: Reputacao
        +classificar(contexto) Decisao
    }
    class ClassificadorObservado {
        -_classificador: Classificador
        -_logger: Logger
        -_id_triagem: str
        +classificar(contexto) Decisao
    }
    Classificador <|.. CadeiaDeRegras
    Classificador <|.. ClassificadorComReputacao
    Classificador <|.. ClassificadorObservado
    ClassificadorComReputacao o-- Classificador
    ClassificadorObservado o-- Classificador
```

**Benefício:** `CadeiaDeRegras` não sabe que reputação existe; `ClassificadorComReputacao` poderia
ser removida (classificando sem reputação) ou substituída por outra decoração sem tocar em
nenhuma `Regra`.

**Custo:** mais um nível de indireção para depurar — entender por que um alerta recebeu
determinada prioridade exige olhar a cadeia, o decorador de reputação e o decorador de
observabilidade, não um só lugar. Com dois Decorators empilhados, a ordem em que são montados
também importa: em [main](../src/sentinela/entrada/cli.py#main),
`ClassificadorObservado` envolve o `ClassificadorComReputacao` já pronto, nunca o contrário — se
fosse ao contrário, o log registraria a decisão antes da reputação ser considerada.

## Strategy (comportamental)

**Problema concreto:** cada fonte de alerta (firewall, e-mail) tem seu próprio formato, e o
código que recebe um evento bruto não deveria precisar saber os detalhes de cada formato para
decidir como interpretá-lo.

**Onde está:** [Normalizador](../src/sentinela/ingestao.py#Normalizador) é o protocolo comum;
[FirewallAdapter](../src/sentinela/ingestao.py#FirewallAdapter) e
[EmailAdapter](../src/sentinela/ingestao.py#EmailAdapter) são estratégias intercambiáveis,
escolhidas em tempo de execução pelo campo `origem` do evento, no dicionário `_ADAPTADORES` de
[normalizar_evento](../src/sentinela/entrada/cli.py#normalizar_evento).

```mermaid
classDiagram
    class Normalizador {
        <<Protocol>>
        +normalizar(evento) Alerta
    }
    class FirewallAdapter
    class EmailAdapter
    Normalizador <|.. FirewallAdapter
    Normalizador <|.. EmailAdapter
    class normalizar_evento {
        _ADAPTADORES: dict~Origem, Normalizador~
    }
    normalizar_evento --> Normalizador : escolhe por Origem
```

**Benefício:** uma fonte de alerta nova (ex.: IDS) é uma classe `Normalizador` nova e uma entrada
no dicionário — nenhuma mudança em `normalizar_evento` nem nas regras de classificação.

**Custo:** se um valor novo for adicionado ao enum
[Origem](../src/sentinela/dominio.py#Origem) sem uma entrada correspondente em `_ADAPTADORES`, o
erro só aparece em tempo de execução (`KeyError`), não em tempo de checagem de tipo — o Python
não garante que o dicionário cubra todos os valores do enum.
