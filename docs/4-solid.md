# 4. SOLID

## SRP — Single Responsibility Principle

[FirewallAdapter](../src/sentinela/ingestao.py#FirewallAdapter) só sabe interpretar o formato de
evento do firewall; [EmailAdapter](../src/sentinela/ingestao.py#EmailAdapter) só sabe interpretar
o do e-mail. Cada um muda por um motivo só: se o formato do firewall mudar, só `FirewallAdapter`
precisa mudar — `EmailAdapter` e todo o resto do pipeline ficam intactos.

**Efeito:** sem essa separação, um `Normalizador` único com um `if origem == firewall / elif
origem == email` cresceria a cada fonte nova e misturaria os motivos de mudança de formatos
completamente independentes em uma classe só.

## OCP — Open/Closed Principle

Quando o grupo precisou priorizar e-mail suspeito acima de ameaça bloqueada (PR #3, commit
`2452d45`), a mudança inteira foi uma classe nova —
[EmailSuspeitoNaCaixa](../src/sentinela/triagem.py#EmailSuspeitoNaCaixa) — adicionada à lista de
regras passada para [CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras).
**`CadeiaDeRegras` em si não foi tocada nessa mudança** (ver o diff do commit `2452d45`: só
`EmailSuspeitoNaCaixa` foi acrescentada, nada foi removido ou alterado na classe que já existia).

**Efeito:** evitou que adicionar uma regra de negócio exigisse editar — e arriscar quebrar — a
classe que orquestra todas as outras regras.

## LSP — Liskov Substitution Principle

[FilaDeInvestigacao](../src/sentinela/fila.py#FilaDeInvestigacao) recebe qualquer
[Classificador](../src/sentinela/triagem.py#Classificador): tanto uma
[CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras) pura quanto uma
[ClassificadorComReputacao](../src/sentinela/triagem.py#ClassificadorComReputacao) que a envolve
satisfazem o mesmo contrato (`classificar(contexto) -> Decisao`) e são intercambiáveis sem que
`FilaDeInvestigacao` precise saber qual delas está recebendo — é o que `tests/test_fila.py` exercita,
passando uma `ClassificadorComReputacao` onde o tipo declarado é só `Classificador`.

**Efeito:** `fila.py` nunca precisa de um `isinstance` ou de lógica condicional por tipo de
classificador — qualquer implementação do protocolo funciona.

## ISP — Interface Segregation Principle

Os protocolos do projeto são pequenos e de um método só:
[Normalizador.normalizar](../src/sentinela/ingestao.py#Normalizador),
[Regra.avaliar](../src/sentinela/triagem.py#Regra),
[Classificador.classificar](../src/sentinela/triagem.py#Classificador),
[Reputacao.e_malicioso](../src/sentinela/triagem.py#Reputacao). Nenhuma implementação é forçada a
existir métodos que não usa.

**Efeito:** `ReputacaoLocal` ([ReputacaoLocal](../src/sentinela/triagem.py#ReputacaoLocal)) só
precisa implementar `e_malicioso` — se o projeto tivesse uma interface única e genérica de
"fonte de dados de segurança", `ReputacaoLocal` teria que implementar métodos que não fazem
sentido pra ela.

## DIP — Dependency Inversion Principle

[ClassificadorComReputacao](../src/sentinela/triagem.py#ClassificadorComReputacao) depende de
[Classificador](../src/sentinela/triagem.py#Classificador) e
[Reputacao](../src/sentinela/triagem.py#Reputacao) — abstrações — não de
`CadeiaDeRegras` ou `ReputacaoLocal` concretas. Da mesma forma,
[FilaDeInvestigacao](../src/sentinela/fila.py#FilaDeInvestigacao) depende só de `Classificador`.
É a descrição que o próprio PR #4 já citava: "a fila depende de um protocolo `Classificador`, não
de implementações concretas".

**Efeito:** os testes trocam a implementação real por dublês simples sem tocar o código de
produção (ver `tests/test_fila.py`, que usa uma `ClassificadorComReputacao` real mas poderia usar
qualquer outra implementação do protocolo).
