# 7. Padrão transversal: observabilidade

Categoria do livro da disciplina: observabilidade — logs estruturados e health check (seção 18.5).

## Por que este sistema precisa dele

Uma triagem de segurança que erra sem deixar rastro é inútil para investigar o próprio erro: se um
alerta recebeu prioridade baixa por engano e um incidente real passou despercebido, alguém precisa
conseguir reconstruir, depois do fato, por que aquela decisão foi tomada. E um serviço HTTP
([app](../src/sentinela/entrada/api.py#app)) só é operável se uma ferramenta de orquestração (ou
um humano) conseguir perguntar "você está no ar?" sem precisar enviar um lote de alertas de
verdade.

## Onde está no código

- [FormatadorJSON](../src/sentinela/observabilidade.py#FormatadorJSON) e
  [configurar_logging](../src/sentinela/observabilidade.py#configurar_logging): cada linha de log
  do processo sai como um objeto JSON em stderr (timestamp, nível, evento e dados), não texto
  livre — consumível por qualquer coletor de log padrão.
- [registrar_decisao](../src/sentinela/observabilidade.py#registrar_decisao): chamada para cada
  alerta triado, tanto por [main](../src/sentinela/entrada/cli.py#main) quanto por
  [triar](../src/sentinela/entrada/api.py#triar) — a mesma função de observabilidade cobre os dois
  pontos de entrada, sem duplicação.
- [health](../src/sentinela/entrada/api.py#health): endpoint `GET /health`, devolve `{"status":
  "ok"}` sempre que o processo está respondendo — o mínimo que uma ferramenta de orquestração
  (ou um simples `curl` em CI/CD) precisa pra decidir se o serviço está saudável.

## Exemplo real

```json
{"timestamp": "2026-11-30T23:10:00+00:00", "nivel": "INFO", "evento": "alerta_triado", "origem": "email", "identificador": "em-01", "indicador": "evil.example", "prioridade": "alta", "motivo": "E-mail suspeito que chegou à caixa de entrada"}
```

Esse log, por si só, responde "qual alerta, de qual fonte, recebeu qual prioridade e por quê" —
sem precisar reprocessar o lote original.

## O que ficou de fora (de propósito)

Não há métricas (contadores, histogramas) nem exportação para um coletor externo (Prometheus,
OpenTelemetry) — o escopo deste trabalho é demonstrar o padrão no ponto onde ele resolve um
problema real do sistema (auditar uma decisão), não montar uma pilha de observabilidade completa.
