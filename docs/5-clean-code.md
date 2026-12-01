# 5. Clean Code

## Nomes claros

O vocabulário do código é o vocabulário do domínio, em português:
[Alerta](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L32),
[Decisao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L40),
[CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44),
[FilaDeInvestigacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24). Quem lê o código reconhece os
mesmos termos que um analista de segurança usaria, sem precisar traduzir "chain of rules" ou
"investigation queue" de volta pro domínio real.

## Funções pequenas, com uma responsabilidade e poucos parâmetros

[normalizar_evento](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L51),
[montar_classificador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L82) e
[formatar_fila](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L88) fazem uma coisa cada, com no
máximo dois parâmetros. O linter torna isso uma regra, não um hábito: `max-args = 5`,
`max-statements = 25`, `max-branches = 8` e complexidade ciclomática máxima 6
(`[tool.ruff.lint.pylint]` e `[tool.ruff.lint.mccabe]` em `pyproject.toml`).

## Ausência de duplicação relevante

[FirewallAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L19) e
[EmailAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L40) validam campos obrigatórios de formas
parecidas — ambos reaproveitam a mesma função [texto](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L12) em vez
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
[ErroEntrada](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L23) e
[ErroConflito](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/dominio.py#L27) — em vez de deixar exceções genéricas do
Python vazarem. Na CLI, [_ler_texto](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L32) — usado por
[ler_eventos](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L41) e por
[ler_indicadores_maliciosos](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L75) — captura
falhas de leitura de arquivo (`OSError`) e de encoding (`UnicodeDecodeError`); `ler_eventos`
captura também o erro de parsing (`json.JSONDecodeError`). Todas são relançadas como `ErroEntrada`
com uma mensagem no contexto do domínio, e a CLI encerra com `Erro: ...` e código 1, sem
traceback. Um item da lista que não é objeto JSON é rejeitado em
[normalizar_evento](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/entrada/cli.py#L51) e vira aviso daquele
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
desde o PR #2 já nasceu como [CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44) (Chain of
Responsibility — ver [docs/6-gof.md](6-gof.md)): o smell nunca chegou a existir no código, porque
a estrutura certa foi escolhida antes de o segundo `if` aparecer.
