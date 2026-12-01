# ADR-0001: Monolito modular em um único pacote Python

## Status

Aceito.

## Contexto

O Sentinela precisa normalizar alertas de duas fontes, classificá-los por prioridade e devolver
uma fila ordenada. O time é de 4 a 6 integrantes, trabalhando em um projeto acadêmico com prazo
curto, sem equipe de operações dedicada e sem requisito de escala além de lotes processados sob
demanda.

## Decisão

Implementar o sistema como um único pacote Python (`sentinela`), implantável como um processo
(CLI ou servidor `uvicorn`), organizado internamente por módulos de responsabilidade única
conectados por `Protocol` — não como serviços distribuídos.

## Alternativas consideradas

- **Microsserviços** (um serviço por etapa do pipeline): descartada porque nenhuma etapa tem perfil
  de carga ou disponibilidade diferente das demais que justifique escalar ou implantar
  separadamente; o custo de operar múltiplos serviços (rede, versionamento de contrato, deploy
  coordenado) não tem contrapartida em benefício para este escopo.
- **Arquitetura orientada a eventos** (broker de mensagens entre ingestão e classificação):
  descartada porque os eventos chegam em lote, não como fluxo contínuo que exija desacoplamento
  assíncrono.

## Consequências

**Positivas:** um único processo para entender, testar e implantar; sem latência de rede entre as
etapas do pipeline; o time inteiro revisa o mesmo código, sem fronteiras de contrato entre
serviços.

**Negativas:** nenhuma parte do sistema escala nem falha independentemente — se o processo cai, CLI
e API caem juntas. Se um dia a ingestão precisar de throughput muito maior que a classificação,
esta decisão precisará ser revisitada.

## Onde está no código

Toda a lógica vive em `src/sentinela/`, sem fronteiras de processo internas — ver
[docs/3-arquitetura.md](../docs/3-arquitetura.md). Implementado a partir do PR #2 (núcleo de
triagem), sobre a configuração do repositório do PR #1, e mantido pelos PRs seguintes.

## Errata

A consequência negativa acima diz que "se o processo cai, CLI e API caem juntas". Isso não é
exato: a CLI e a API rodam em processos separados (a CLI termina a cada lote; a API é um processo
`uvicorn`), então a queda de uma não derruba a outra. O que elas compartilham é o código e a versão
implantada — um defeito no núcleo afeta as duas — e o núcleo não escala separadamente dos pontos
de entrada. A decisão deste ADR não muda; ver [docs/3-arquitetura.md](../docs/3-arquitetura.md).
O texto original foi mantido, seguindo a regra do `CONTRIBUTING.md` de não reescrever ADR aceito.
