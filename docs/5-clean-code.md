# 5. Clean Code

## Nomes claros

O vocabulário do código é o vocabulário do domínio, em português:
[Alerta](../src/sentinela/dominio.py#Alerta),
[Decisao](../src/sentinela/dominio.py#Decisao),
[CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras),
[FilaDeInvestigacao](../src/sentinela/fila.py#FilaDeInvestigacao). Quem lê o código reconhece os
mesmos termos que um analista de segurança usaria, sem precisar traduzir "chain of rules" ou
"investigation queue" de volta pro domínio real.

## Funções pequenas, com uma responsabilidade e poucos parâmetros

[normalizar_evento](../src/sentinela/entrada/cli.py#normalizar_evento),
[montar_classificador](../src/sentinela/entrada/cli.py#montar_classificador) e
[formatar_fila](../src/sentinela/entrada/cli.py#formatar_fila) fazem uma coisa cada, com no
máximo dois parâmetros. O linter torna isso uma regra, não um hábito: `max-args = 5`,
`max-statements = 25`, `max-branches = 8` e complexidade ciclomática máxima 6
(`[tool.ruff.lint.pylint]` e `[tool.ruff.lint.mccabe]` em `pyproject.toml`).

## Ausência de duplicação relevante

[FirewallAdapter](../src/sentinela/ingestao.py#FirewallAdapter) e
[EmailAdapter](../src/sentinela/ingestao.py#EmailAdapter) validam campos obrigatórios de formas
parecidas — ambos reaproveitam a mesma função [texto](../src/sentinela/ingestao.py#texto) em vez
de repetir a checagem "é string, não é vazia, tira espaço" em cada um.

## Baixo acoplamento e alta coesão

Cada classe conhece só o protocolo do qual depende, não a implementação concreta do vizinho — ver
[docs/4-solid.md](4-solid.md#dip--dependency-inversion-principle). `ReputacaoLocal` não sabe nada
sobre `CadeiaDeRegras`, e vice-versa.

## Comentários só para explicar o porquê

O projeto quase não tem comentários inline — a maioria do código se explica pelos nomes. Onde há
um comentário, ele existe porque o código sozinho não contaria a decisão por trás. Exemplo real,
em `pyproject.toml`:

```toml
# Os erros seguem o português: o prefixo "Erro" (ErroSentinela) cumpre o papel
# do sufixo "Error" que a regra N818 pede para nomes em inglês.
ignore = ["N818"]
```

Isso não descreve o que a linha faz (óbvio pela própria linha) — explica por que a regra padrão do
linter foi desligada, o que o código não diria sozinho.

## Tratamento de erro explícito

Dois tipos de erro próprios do domínio —
[ErroEntrada](../src/sentinela/dominio.py#ErroEntrada) e
[ErroConflito](../src/sentinela/dominio.py#ErroConflito) — em vez de deixar exceções genéricas do
Python vazarem. Na CLI, [_ler_texto](../src/sentinela/entrada/cli.py#_ler_texto) — usado por
[ler_eventos](../src/sentinela/entrada/cli.py#ler_eventos) e por
[ler_indicadores_maliciosos](../src/sentinela/entrada/cli.py#ler_indicadores_maliciosos) — captura
falhas de leitura de arquivo (`OSError`) e de encoding (`UnicodeDecodeError`); `ler_eventos`
captura também o erro de parsing (`json.JSONDecodeError`). Todas são relançadas como `ErroEntrada`
com uma mensagem no contexto do domínio, e a CLI encerra com `Erro: ...` e código 1, sem
traceback. Um item da lista que não é objeto JSON é rejeitado em
[normalizar_evento](../src/sentinela/entrada/cli.py#normalizar_evento) e vira aviso daquele
evento, sem interromper o lote. Nunca um `except Exception` genérico (a regra `BLE` do ruff,
ligada em `pyproject.toml`, proíbe isso no projeto inteiro).

## O linter

**Ferramenta:** [ruff](https://docs.astral.sh/ruff/) (`ruff check` + `ruff format`), configurado em
`pyproject.toml`.

**Regras ligadas:** `E`/`W` (pycodestyle), `F` (pyflakes), `I` (isort), `N` (pep8-naming), `UP`
(pyupgrade), `B` (bugbear), `SIM` (simplify), `C90` (complexidade ciclomática), `PLR` (funções
grandes/muitos parâmetros), `BLE` (proíbe `except Exception` cego), `RET` (retornos consistentes),
`ERA` (proíbe código comentado), `PT` (estilo pytest), `RUF` (regras próprias do ruff).

**Comando:**

```bash
ruff check . && ruff format --check .
```

**Estado do `main`:** passa sem erro — confirmado localmente antes de cada PR deste grupo, e
verificado automaticamente pelo CI (`.github/workflows/ci.yml`) a partir do PR que o introduziu.

## Code smell evitado desde o início

O catálogo do [Refactoring Guru](https://refactoring.guru/pt-br/smells) chama de **"Switch
Statements"** uma cadeia crescente de `if`/`elif` por tipo ou condição. A classificação de alertas
poderia ter nascido assim ("se é e-mail suspeito, ...; senão se é firewall bloqueado, ..."), mas
desde o PR #2 já nasceu como [CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras) (Chain of
Responsibility — ver [docs/6-gof.md](6-gof.md)): o smell nunca chegou a existir no código, porque
a estrutura certa foi escolhida antes de o segundo `if` aparecer.
