# 4. SOLID

## SRP — Single Responsibility Principle

[FirewallAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L19) só sabe interpretar o formato de
evento do firewall; [EmailAdapter](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L40) só sabe interpretar
o do e-mail. Cada um muda por um motivo só: se o formato do firewall mudar, só `FirewallAdapter`
precisa mudar — `EmailAdapter` e todo o resto do pipeline ficam intactos.

**Efeito:** sem essa separação, um `Normalizador` único com um `if origem == firewall / elif
origem == email` cresceria a cada fonte nova e misturaria os motivos de mudança de formatos
completamente independentes em uma classe só.

## OCP — Open/Closed Principle

Quando o grupo precisou priorizar e-mail suspeito acima de ameaça bloqueada (PR #3, commit
`2452d45`), a mudança inteira foi uma classe nova —
[EmailSuspeitoNaCaixa](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L29) — adicionada à lista de
regras passada para [CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44).
**`CadeiaDeRegras` em si não foi tocada nessa mudança** (ver o diff do commit `2452d45`: só
`EmailSuspeitoNaCaixa` foi acrescentada, nada foi removido ou alterado na classe que já existia).

**Efeito:** evitou que adicionar uma regra de negócio exigisse editar — e arriscar quebrar — a
classe que orquestra todas as outras regras.

## LSP — Liskov Substitution Principle

[FilaDeInvestigacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24) recebe qualquer
[Classificador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L14): tanto uma
[CadeiaDeRegras](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L44) pura quanto uma
[ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68) que a envolve
satisfazem o mesmo contrato (`classificar(contexto) -> Decisao`) e são intercambiáveis sem que
`FilaDeInvestigacao` precise saber qual delas está recebendo — é o que `tests/test_fila.py` exercita,
passando uma `ClassificadorComReputacao` onde o tipo declarado é só `Classificador`.

**Efeito:** `fila.py` nunca precisa de um `isinstance` ou de lógica condicional por tipo de
classificador — qualquer implementação do protocolo funciona.

## ISP — Interface Segregation Principle

Os protocolos do projeto são pequenos e de um método só:
[Normalizador.normalizar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/ingestao.py#L8),
[Regra.avaliar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L18),
[Classificador.classificar](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L14),
[Reputacao.e_malicioso](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L56). Nenhuma implementação é forçada a
existir métodos que não usa.

**Efeito:** `ReputacaoLocal` ([ReputacaoLocal](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L60)) só
precisa implementar `e_malicioso` — se o projeto tivesse uma interface única e genérica de
"fonte de dados de segurança", `ReputacaoLocal` teria que implementar métodos que não fazem
sentido pra ela.

## DIP — Dependency Inversion Principle

[ClassificadorComReputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L68) depende de
[Classificador](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L14) e
[Reputacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/triagem.py#L56) — abstrações — não de
`CadeiaDeRegras` ou `ReputacaoLocal` concretas. Da mesma forma,
[FilaDeInvestigacao](https://github.com/EnricoGazal/Sentinela/blob/4fb26484ef64d821f20dff44a4a70258ad9e6ea7/src/sentinela/fila.py#L24) depende só de `Classificador`.
É a descrição que o próprio PR #4 já citava: "a fila depende de um protocolo `Classificador`, não
de implementações concretas".

**Efeito:** os testes trocam a implementação real por dublês simples sem tocar o código de
produção (ver `tests/test_fila.py`, que usa uma `ClassificadorComReputacao` real mas poderia usar
qualquer outra implementação do protocolo).
