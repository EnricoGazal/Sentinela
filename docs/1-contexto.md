# 1. Contexto

## O problema e para quem

Um analista de segurança recebe alertas de várias fontes — firewall, filtro de e-mail — cada uma
com seu próprio formato e vocabulário. Sem uma triagem automática, o analista investiga na ordem
de chegada, o que é arbitrário: um e-mail suspeito entregue na caixa de entrada é mais urgente do
que uma ameaça que o firewall já bloqueou sozinho, mas chega misturado no mesmo fluxo. O Sentinela
resolve isso para o analista (ou para o time de segurança que o opera): recebe alertas brutos de
diferentes fontes, normaliza, classifica por prioridade e devolve a fila na ordem de investigação.

## Escopo

**Entra:**
- normalização de eventos de firewall e e-mail para um formato único
  ([Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32));
- classificação de prioridade por regras encadeadas, considerando reputação de indicador
  ([CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44),
  [ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68));
- ordenação da fila de investigação ([FilaDeInvestigacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24));
- duas formas de acionar o sistema: linha de comando
  ([main](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L119)) e API HTTP
  ([app](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L15));
- observabilidade mínima: log estruturado de cada decisão e health check
  ([registrar_decisao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/observabilidade.py#L45),
  [health](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L42)).

**Fica de fora:**
- persistência (o sistema processa um lote e devolve o resultado; nada é salvo em banco — ver
  [ADR-0002](../adrs/0002-sem-persistencia-processamento-em-lote.md));
- ingestão em tempo real (filas de mensagens, streaming) — a entrada é um lote de eventos por
  chamada, seja via arquivo (CLI) ou corpo HTTP (API);
- novas fontes de alerta além de firewall e e-mail (o design permite adicionar, mas nenhuma outra
  foi implementada);
- autenticação/autorização na API — fora do escopo de uma disciplina de arquitetura de software,
  e não é o problema que este trabalho se propõe a resolver.

## Projeto novo

Este não é um reaproveitamento do Projeto Integrador do grupo: o Sentinela foi criado
especificamente para este trabalho final de Padrões e Arquitetura de Software.
