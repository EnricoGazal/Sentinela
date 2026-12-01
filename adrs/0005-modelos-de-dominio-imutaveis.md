# ADR-0005: Modelos de domínio como dataclasses imutáveis (`frozen`, `slots`)

## Status

Aceito.

## Contexto

`Alerta`, `Decisao` e `ContextoTriagem` passam por várias etapas do pipeline (normalização,
decoração de reputação, classificação, ordenação). Se qualquer etapa pudesse alterar um desses
objetos no lugar, um bug em uma regra poderia corromper silenciosamente o alerta visto pelas
regras seguintes na cadeia.

## Decisão

Representar `Alerta` e `Decisao` ([dominio.py](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32)) e
`ContextoTriagem` ([triagem.py](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L9)) como
`@dataclass(frozen=True, slots=True)`: imutáveis depois de criados, e sem `__dict__` por
instância. Mudar um campo (ex.: marcar um contexto como malicioso) cria um objeto novo via
`dataclasses.replace`, nunca modifica o original.

## Alternativas consideradas

- **Dataclasses mutáveis comuns**: descartada porque permitiria que uma regra alterasse o
  `Alerta` ou o `Decisao` de outra por engano, um bug sutil e difícil de rastrear numa cadeia de
  responsabilidade onde várias regras veem o mesmo contexto.
- **Dicionários simples (`dict`) em vez de dataclasses**: descartada por perder checagem de tipo e
  autocompletar, e por exigir validação manual de quais chaves existem a cada uso.

## Consequências

**Positivas:** um `Alerta` é seguro para compartilhar entre regras sem risco de mutação acidental;
`slots=True` reduz o custo de memória por instância, relevante no caminho de desempenho medido em
[docs/2-qualidade.md](../docs/2-qualidade.md); instâncias são hasheáveis e comparáveis por valor,
o que simplifica asserções em teste (`assert alerta == Alerta(...)`, usado em todo
`tests/test_triagem.py`).

**Negativas:** qualquer mudança de estado (como `ClassificadorComReputacao` marcando um contexto
como malicioso) precisa passar por `dataclasses.replace`, uma indireção a mais do que simplesmente
atribuir um campo — ver
[ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68).

## Onde está no código

[Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32) e [Decisao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L40) em
`dominio.py`; o uso de `replace` em
[ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68). Presente desde
o primeiro código do projeto (PR #2).
