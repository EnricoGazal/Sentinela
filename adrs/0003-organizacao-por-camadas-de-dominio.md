# ADR-0003: Organização interna por camadas de domínio conectadas por Protocol

## Status

Aceito.

## Contexto

O pipeline tem etapas claramente distintas (normalizar, classificar, ordenar, expor), e regras de
classificação de segurança mudam com frequência. O código precisa permitir adicionar uma regra ou
uma fonte de alerta nova sem editar as classes já testadas.

## Decisão

Organizar `src/sentinela/` por responsabilidade (`dominio`, `ingestao`, `triagem`, `fila`,
`entrada`), onde cada módulo depende do anterior através de um `typing.Protocol`
([Normalizador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L8),
[Classificador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L14),
[Regra](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L18)), nunca de uma classe concreta de outro módulo.

## Alternativas consideradas

- **Arquitetura hexagonal formal** (pastas `dominio/`, `aplicacao/`, `adaptadores/` com portas e
  casos de uso explícitos): descartada por ser mais estrutura do que o tamanho atual do projeto
  justifica — os `Protocol` já dão a inversão de dependência necessária, sem o overhead de pastas
  e interfaces adicionais para um pipeline linear de quatro etapas.
- **Um único módulo com todas as classes**: descartada porque misturaria responsabilidades
  (parsing de formato externo, regra de negócio, ordenação) numa única unidade de mudança,
  dificultando testar uma etapa sem as outras.

## Consequências

**Positivas:** cada módulo é testável isoladamente com dublês simples (ver `tests/test_fila.py`,
que testa `FilaDeInvestigacao` com um `Classificador` de mentira); uma regra ou adaptador novo é
uma classe nova, sem editar as existentes (OCP, ver
[docs/4-solid.md](../docs/4-solid.md)).

**Negativas:** mais um nível de indireção para seguir ao ler o código pela primeira vez — para
entender o que `FilaDeInvestigacao` realmente classifica, é preciso ir até a implementação
concreta de `Classificador` passada a ela, não basta ler `fila.py` sozinho.

## Onde está no código

A estrutura de pastas em [docs/3-arquitetura.md](../docs/3-arquitetura.md) e os `Protocol` citados
acima. Estabelecido pelo PR #2 (núcleo de triagem) e mantido pelos PRs #4, #5 e #9.
