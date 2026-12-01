# ADR-0004: Implantação como processo único (CLI ou `uvicorn`), com log estruturado em stdout/stderr

## Status

Aceito.

## Contexto

O Sentinela precisa ser executável de duas formas (lote via linha de comando, sob demanda via
HTTP) e precisa que cada decisão de prioridade seja auditável depois do fato — um requisito de
confiabilidade (ver [docs/2-qualidade.md](../docs/2-qualidade.md)).

## Decisão

- Implantar como um único processo: o comando `sentinela` (entry point declarado em
  `pyproject.toml`) para uso em lote, ou `uvicorn sentinela.entrada.api:app` para uso como serviço
  HTTP.
- Não gravar logs em arquivo nem enviar a um coletor externo: cada decisão e cada evento rejeitado
  são emitidos como uma linha JSON em stderr; stdout (CLI) ou o corpo da resposta (API) carregam
  só o resultado para quem pediu a triagem, nunca os logs — deixando a coleta de logs (se
  necessária) para a infraestrutura que rodar o processo, prática comum em contêineres.

## Alternativas consideradas

- **Empacotar como contêiner com um coletor de logs embutido** (ex.: Fluentd/Vector no mesmo
  contêiner): descartada por complexidade desnecessária para um projeto acadêmico sem
  infraestrutura de observabilidade real para consumir esses logs.
- **Gravar logs em arquivo local**: descartada porque exigiria rotação e limpeza, sem ganho sobre
  simplesmente emitir para stdout/stderr e deixar quem orquestra o processo decidir o destino.

## Consequências

**Positivas:** zero configuração para rodar localmente (`sentinela arquivo.json` ou `uvicorn ...`
já funcionam); logs estruturados em JSON são consumíveis por qualquer coletor padrão, se um dia
existir um.

**Negativas:** sem um coletor real configurado, os logs são efêmeros (só existem enquanto o
terminal ou o processo estiver ativo) — aceitável para o escopo acadêmico deste trabalho, mas seria
o primeiro ponto a revisar antes de um uso real em produção.

## Onde está no código

[main](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L119) e [app](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/api.py#L15) chamam
[configurar_logging](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/observabilidade.py#L29), que escreve em
stderr via `logging.StreamHandler`, sem nenhum destino configurável além desse. A emissão em si
roda dentro do Decorator
[ClassificadorObservado](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/observabilidade.py#L71) (ver
[docs/6-gof.md](../docs/6-gof.md#decorator-estrutural)), não como uma chamada solta em `main`/`app`.
Entry point `sentinela` declarado em `pyproject.toml`. Implementado pelos PR #5 (CLI) e #9 (API e
observabilidade).

## Errata

O título e a alternativa "gravar logs em arquivo local" falam em "stdout/stderr". O destino dos
logs estruturados é **somente stderr**, como diz a seção Decisão: stdout fica reservado para a
fila impressa pela CLI. Esta errata corrige a descrição; a decisão não muda. O texto original foi
mantido, seguindo a regra do `CONTRIBUTING.md` de não reescrever ADR aceito.
