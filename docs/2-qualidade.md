# 2. Atributos de qualidade

Classificação segundo a ISO/IEC 25010:2023 (capítulo 2 do livro da disciplina).

## Manutenibilidade

**Por que este, e não outro:** regras de classificação de segurança mudam com frequência — um
novo tipo de ataque vira uma nova regra, quase sempre antes que o resto do sistema precise mudar.
Se adicionar uma regra exigisse editar uma classe central, cada mudança arriscaria quebrar as
regras existentes.

**Decisão de arquitetura:** a organização interna separa alertas, regras de classificação e
ordenação da fila em módulos independentes conectados por abstrações (`Protocol`), não por
implementações concretas — ver [ADR-0003](../adrs/0003-organizacao-por-camadas-de-dominio.md).

**Medida observável:** uma nova regra de classificação é uma classe nova que implementa
[Regra](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L18), sem exigir nenhuma alteração em
[CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44) — confirmado pelos testes existentes
em `tests/test_triagem.py`, que continuam passando sem modificação quando uma regra nova é
adicionada (ver `EmailSuspeitoNaCaixa`, adicionada na PR #3 sem alterar `CadeiaDeRegras`).

## Confiabilidade (auditabilidade da decisão)

**Por que este, e não outro:** uma triagem de segurança que erra silenciosamente é pior do que uma
que não existe — se um alerta recebe prioridade baixa por engano, alguém precisa conseguir
descobrir depois *por quê*, para corrigir a regra e reclassificar.

**Decisão de arquitetura:** cada decisão de prioridade é registrada como log estruturado no
momento em que é tomada, não reconstruída a posteriori — ver
[ADR-0004](../adrs/0004-implantacao-como-processo-unico-uvicorn.md) e
[docs/7-transversal.md](7-transversal.md).

**Medida observável:** toda chamada a
[FilaDeInvestigacao.ordenar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24) feita pela CLI ou pela
API produz uma linha de log por alerta, via o Decorator
[ClassificadorObservado](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/observabilidade.py#L71), contendo
origem, identificador, prioridade, motivo e o `id_triagem` da execução — testado em
`tests/test_observabilidade.py`.

## Eficiência de desempenho

**Por que este, e não outro:** a fila de investigação só é útil se o analista a recebe rápido; um
lote de alertas que demora segundos pra ordenar atrasa a resposta a um incidente em andamento.

**Decisão de arquitetura:** a classificação e a ordenação rodam inteiramente em memória, sem
I/O de rede ou disco no caminho crítico — consequência direta de não haver persistência (ver
[ADR-0002](../adrs/0002-sem-persistencia-processamento-em-lote.md)).

**Medida observável:** em benchmark local do núcleo (ver rodapé), 10.000
[Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32) sintéticos, já normalizados, foram classificados e
ordenados por [FilaDeInvestigacao.ordenar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24) em
**56,7 ms**, chamando a biblioteca diretamente — sem CLI, sem HTTP e sem a etapa de normalização.
Alvo adotado para o núcleo: 10 mil alertas classificados e ordenados em menos de 200 ms.

**Esse número não é o tamanho de lote da API.** Cada `POST /triagem` aceita no máximo
[LIMITE_DE_EVENTOS](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L13) (1000) eventos e responde
422 acima disso. O limite protege o serviço HTTP de corpos de requisição muito grandes; não vem do
desempenho do núcleo, que comporta lotes dez vezes maiores. A CLI não tem esse limite. O tempo de
uma requisição HTTP inclui ainda validação do corpo, normalização, serialização da resposta e
rede, que o benchmark acima não mede.

## Trade-off assumido

Abrir mão de persistência (ADR-0002) para ganhar simplicidade e desempenho tem um custo
real: o Sentinela não consegue, por conta própria, deduplicar um alerta que já foi visto numa
execução anterior, nem produzir um relatório de tendência ao longo do tempo — cada chamada à CLI
ou à API é uma ilha. Decidimos piorar essa capacidade de propósito: o problema que este trabalho
se propõe a resolver é a ordem de investigação de um lote, não um data warehouse de segurança, e
adicionar um banco de dados agora seria complexidade sem benefício para o escopo atual.

---
*Benchmark: `tests/` não cobre esse número (é informativo, não uma asserção), mas pode ser
reproduzido chamando `FilaDeInvestigacao.ordenar` com uma lista de 10 mil
[Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32) sintéticos e medindo com `time.perf_counter`. O valor
absoluto varia conforme a máquina.*
