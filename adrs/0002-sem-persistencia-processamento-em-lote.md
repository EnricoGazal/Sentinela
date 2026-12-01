# ADR-0002: Sem persistência — processamento em lote, sem estado entre execuções

## Status

Aceito.

## Contexto

Cada chamada ao Sentinela (via CLI ou API) recebe uma lista de eventos e devolve uma fila
ordenada. Caberia guardar os alertas processados em um banco, para deduplicar entre execuções ou
montar um histórico de tendência.

## Decisão

O sistema não persiste nada. Cada lote é processado inteiramente em memória, do recebimento dos
eventos até a fila de saída; nada sobrevive ao fim da chamada.

## Alternativas consideradas

- **Banco relacional para histórico de alertas**: descartada porque o problema que este trabalho
  resolve é a ordem de investigação de um lote, não um repositório histórico de segurança; adicionar
  um banco agora seria complexidade sem um requisito real que a justifique (nenhum dos
  atributos de qualidade do [docs/2-qualidade.md](../docs/2-qualidade.md) depende de histórico).
- **Cache em memória entre chamadas** (ex.: deduplicar por `identificador` entre execuções da
  API): descartada pelo mesmo motivo, e porque introduziria estado compartilhado entre
  requisições, complicando testes e execução concorrente sem benefício comprovado.

## Consequências

**Positivas:** nenhuma etapa do pipeline faz I/O de rede ou disco — é o que permite o desempenho
medido em [docs/2-qualidade.md](../docs/2-qualidade.md) (10 mil alertas em 56,7 ms); também
simplifica testes, já que não há estado para popular ou limpar entre eles.

**Negativas:** o Sentinela não consegue, sozinho, deduplicar um alerta já visto numa execução
anterior nem produzir um relatório de tendência ao longo do tempo. Se esse requisito aparecer, esta
decisão precisa ser substituída por uma nova ADR.

## Onde está no código

Nenhum módulo em `src/sentinela/` importa um driver de banco ou grava em disco; a função
[main](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L119) e o endpoint
[triar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L47) recebem a entrada, processam e devolvem/imprimem a
saída, sem nenhum passo intermediário de gravação. Verdadeiro desde o primeiro código do projeto
(PR #2).
