# 6. Padrões GoF

Referência: catálogo do [Refactoring Guru](https://refactoring.guru/pt-br/design-patterns).

## Chain of Responsibility (comportamental)

**Problema concreto:** a prioridade de um alerta depende de várias regras independentes
(entrega maliciosa, e-mail suspeito, evento suspeito), que precisam ser avaliadas em ordem até
uma se aplicar — sem que isso vire um `if/elif` que cresce a cada regra nova (ver
[docs/5-clean-code.md](5-clean-code.md#code-smell-evitado-desde-o-início)).

**Onde está:** [Regra](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L18) (o protocolo),
[EntregaMaliciosa](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L22),
[EmailSuspeitoNaCaixa](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L29),
[EventoSuspeito](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L37) e
[CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44), que percorre as regras na ordem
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

**Onde está:** [ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68)
envolve qualquer [Classificador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L14) (tipicamente uma
`CadeiaDeRegras`), consulta a [Reputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L56) e repassa um
`ContextoTriagem` com `malicioso` atualizado para o classificador interno — sem alterar a cadeia.
O mesmo padrão se repete uma segunda vez, para uma preocupação diferente: o padrão transversal de
observabilidade ([docs/7-transversal.md](7-transversal.md)) é implementado como mais um Decorator,
[ClassificadorObservado](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/observabilidade.py#L71), que envolve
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
observabilidade, não um só lugar. Com dois Decorators empilhados, a ordem de montagem é uma
escolha consciente: em [main](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L119) e em
[triar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L47), `ClassificadorObservado` envolve o
`ClassificadorComReputacao` já montado. Na camada mais externa, o observador registra exatamente
a decisão que volta para a fila, seja qual for o comportamento das camadas internas.

Com a ordem invertida (`ClassificadorComReputacao` envolvendo `ClassificadorObservado`), o código
atual registraria **a mesma decisão**: `ClassificadorComReputacao` só marca `malicioso` no
contexto *antes* de delegar e devolve, sem alterar, a decisão do classificador interno — a
reputação já teria sido considerada quando o observador fosse chamado. A diferença apareceria se
um Decorator externo ao observador passasse a modificar a decisão *depois* de recebê-la: o log,
por estar por dentro, registraria um valor diferente do que a fila usa. Manter o observador como
camada mais externa evita essa armadilha.

## Adapter (estrutural)

**Problema concreto:** o firewall e o gateway de e-mail entregam eventos com interfaces
incompatíveis entre si e com o resto do sistema. O firewall manda `event_id`, `action`
(`deny`/`allow`/`flag`) e `src_ip`; o e-mail manda `message_id`, `verdict`
(`quarantined`/`delivered`/`suspicious`/`clean`) e `sender_domain`. As regras de classificação e
a fila só sabem trabalhar com [Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32).

**Onde está:** [FirewallAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L19) e
[EmailAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L40) implementam a interface-alvo
[Normalizador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L8) e traduzem o formato de cada fonte para
`Alerta`: renomeiam os campos, convertem o vocabulário de cada fonte para o enum
[Sinal](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L10) e validam o indicador (IP normalizado com `ipaddress`,
domínio em minúsculas). Nenhuma regra e nem a fila conhecem os formatos externos.

```mermaid
classDiagram
    class Normalizador {
        <<Protocol>>
        +normalizar(evento) Alerta
    }
    class FirewallAdapter {
        +normalizar(evento) Alerta
    }
    class EmailAdapter {
        +normalizar(evento) Alerta
    }
    class EventoFirewall {
        event_id
        action
        src_ip
    }
    class EventoEmail {
        message_id
        verdict
        sender_domain
    }
    Normalizador <|.. FirewallAdapter
    Normalizador <|.. EmailAdapter
    FirewallAdapter ..> EventoFirewall : adapta
    EmailAdapter ..> EventoEmail : adapta
```

**Benefício:** quando o formato de uma fonte muda, só o adaptador dela muda (ver
[SRP](4-solid.md#srp--single-responsibility-principle)); o núcleo continua recebendo `Alerta`.

**Custo:** a tradução descarta informação — campos do evento original que não cabem em `Alerta`
(horário, porta, assunto do e-mail) não chegam às regras nem aos logs. Uma regra futura que
precise deles obriga a ampliar `Alerta` e todos os adaptadores.

## Strategy (comportamental)

**Problema concreto:** cada fonte de alerta (firewall, e-mail) tem seu próprio formato, e o
código que recebe um evento bruto não deveria precisar saber os detalhes de cada formato para
decidir como interpretá-lo.

**Onde está:** as mesmas classes da seção anterior cumprem um segundo papel. Como Adapter, cada
uma traduz um formato externo para `Alerta`; como Strategy, as duas são implementações
intercambiáveis de [Normalizador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L8):
[FirewallAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L19) e
[EmailAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L40) são estratégias
escolhidas em tempo de execução pelo campo `origem` do evento, no dicionário `_ADAPTADORES` de
[normalizar_evento](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L51).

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
[Origem](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L5) sem uma entrada correspondente em `_ADAPTADORES`, o
erro só aparece em tempo de execução (`KeyError`), não em tempo de checagem de tipo — o Python
não garante que o dicionário cubra todos os valores do enum.
