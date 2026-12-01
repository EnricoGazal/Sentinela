# 8. Conclusão

## O que funcionou

O fluxo de "corrente" (cada PR revisa e continua o anterior, PRs #1 a #5) manteve cada mudança
pequena e revisável — nenhum PR do histórico mistura mais de uma preocupação. A decisão de
depender de `Protocol` desde o início (ver [ADR-0003](../adrs/0003-organizacao-por-camadas-de-dominio.md))
compensou: adicionar a fila ([FilaDeInvestigacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24), PR
#4), a CLI (PR #5) e a observabilidade (PR #9) não exigiu modificar nenhuma classe de
classificação já testada.

## O que não funcionou

A documentação (este `docs/`, os `adrs/`, os diagramas) só foi escrita depois de todo o código já
existir, sob pressão do prazo — apesar de o próprio checklist do PR
(`.github/pull_request_template.md`) já perguntar, em todo PR, se a "documentação e ADR" foram
atualizados. Na prática, essa linha do checklist ficou marcada como "não se aplica" em todos os
PRs de código, e as decisões de arquitetura (monolito modular, sem persistência, dataclasses
imutáveis) foram tomadas implicitamente, sem registro, muito antes de qualquer ADR existir para
justificá-las.

## O que faríamos diferente

Escrever o ADR no mesmo PR que toma a decisão, não depois — é exatamente o que o `CONTRIBUTING.md`
já pedia ("quando o PR aplica um padrão, princípio ou decisão, a descrição cita"), mas que o grupo
não seguiu à risca até este ponto do trabalho. Também teríamos criado `scripts/docs.py` antes da
primeira citação de link relativo em um PR, em vez de depois — o `CONTRIBUTING.md` já citava o
comando `python scripts/docs.py verificar` desde o PR #1, mas o script só foi escrito junto com
esta documentação.

## Referências

- Shvets, A. *Refactoring.Guru* — catálogo de code smells e padrões de projeto.
  <https://refactoring.guru/pt-br>.
- *Estilos Arquiteturais de Software: guia de consulta*. Livro-texto da disciplina Padrões e
  Arquitetura de Software (PUC-Campinas, 2026-2), usado para os capítulos de atributos de qualidade
  (ISO/IEC 25010:2023), estilos de arquitetura, ADRs e padrões transversais citados ao longo
  deste documento.
