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
- [ClassificadorObservado](../src/sentinela/observabilidade.py#ClassificadorObservado): um
  Decorator (ver [docs/6-gof.md](6-gof.md#decorator-estrutural)) que envolve o classificador real
  e chama [registrar_decisao](../src/sentinela/observabilidade.py#registrar_decisao) no momento
  exato em que cada alerta é classificado — tanto [main](../src/sentinela/entrada/cli.py#main)
  quanto [triar](../src/sentinela/entrada/api.py#triar) usam o mesmo Decorator, sem duplicar o
  laço de log.
- [registrar_rejeicoes](../src/sentinela/observabilidade.py#registrar_rejeicoes): eventos que
  falham na normalização (campo inválido, origem desconhecida) também geram log — o evento
  descartado não some sem rastro, vira uma linha `evento_rejeitado` em nível `WARNING`.
- [novo_id_triagem](../src/sentinela/observabilidade.py#novo_id_triagem): cada execução (uma
  chamada da CLI, ou uma requisição à API) gera um identificador que aparece em toda linha de log
  daquela execução — sem ele, as linhas de requisições simultâneas à API se misturariam.
- [health](../src/sentinela/entrada/api.py#health): endpoint `GET /health`, devolve `{"status":
  "ok"}` sempre que o processo está respondendo — o mínimo que uma ferramenta de orquestração
  (ou um simples `curl` em CI/CD) precisa pra decidir se o serviço está saudável.

## Exemplo real

```json
{"timestamp": "2026-12-01T02:12:51.626888+00:00", "nivel": "INFO", "evento": "alerta_triado", "id_triagem": "b8ed650e236d4a88bde3d0f0abfc164f", "origem": "firewall", "identificador": "fw-1", "indicador": "203.0.113.7", "prioridade": "alta", "motivo": "Indicador malicioso em evento não bloqueado"}
```

Esse log, por si só, responde "qual alerta, de qual fonte, recebeu qual prioridade e por quê, em
qual execução" — sem precisar reprocessar o lote original. O `id_triagem` é o mesmo devolvido no
campo `id_triagem` da resposta de `POST /triagem`, então dá pra cruzar a resposta da API com as
linhas de log que ela gerou.

## O que ficou de fora (de propósito)

Não há métricas (contadores, histogramas) nem exportação para um coletor externo (Prometheus,
OpenTelemetry) — o escopo deste trabalho é demonstrar o padrão no ponto onde ele resolve um
problema real do sistema (auditar uma decisão), não montar uma pilha de observabilidade completa.
