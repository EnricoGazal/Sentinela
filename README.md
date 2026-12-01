# Sentinela

Triagem automatizada de alertas de segurança.

Trabalho final de Padrões e Arquitetura de Software, PUC-Campinas, 2026-2.

## O problema

Um time de segurança recebe alertas de fontes diferentes — firewall, e-mail — cada uma com seu
próprio formato. Não dá pra investigar tudo na ordem em que chega: um e-mail suspeito que caiu na
caixa de entrada é mais urgente do que uma ameaça que o firewall já bloqueou sozinho. O Sentinela
normaliza esses alertas para um formato único, decide a prioridade de cada um e devolve a fila na
ordem em que devem ser investigados.

## Integrantes

| Nome | GitHub |
|---|---|
| Enrico Gazal Regazzini | [@EnricoGazal](https://github.com/EnricoGazal) |
| Lucas Joaquim de Souza | [@lucasjoaquims](https://github.com/lucasjoaquims) |
| Lucas Ferro | [@Luc7s](https://github.com/Luc7s) |
| Gabriel Jesus Vilares | [@gabriel1324-afk](https://github.com/gabriel1324-afk) |
| Eduardo Borsatto | [@edubborsatto](https://github.com/edubborsatto) |

## Como instalar e rodar

Requer Python 3.12+.

```bash
pip install -e ".[dev]"
```

### Linha de comando

```bash
cat > eventos.json << 'EOF'
[
  {"origem": "firewall", "event_id": "fw-01", "action": "deny", "src_ip": "198.51.100.23"},
  {"origem": "email", "message_id": "em-01", "verdict": "suspicious", "sender_domain": "evil.example"}
]
EOF
sentinela eventos.json
```

### API

```bash
uvicorn sentinela.entrada.api:app --reload
curl -s localhost:8000/health
curl -s -X POST localhost:8000/triagem -H 'content-type: application/json' \
  -d '{"eventos": [{"origem": "firewall", "event_id": "fw-01", "action": "deny", "src_ip": "198.51.100.23"}], "maliciosos": []}'
```

`POST /triagem` recebe `{"eventos": [...], "maliciosos": [...]}` (lote de até 1000 eventos;
`maliciosos` é opcional) e devolve `{"id_triagem": "...", "fila": [...], "avisos": [...]}` — o
`id_triagem` correlaciona a resposta com as linhas de log dessa execução.

### Testes e lint

```bash
ruff check . && ruff format --check . && pytest && python scripts/docs.py verificar
```

## Mapa da documentação

- [docs/1-contexto.md](docs/1-contexto.md) — o problema, pra quem, e o escopo
- [docs/2-qualidade.md](docs/2-qualidade.md) — atributos de qualidade e o trade-off assumido
- [docs/3-arquitetura.md](docs/3-arquitetura.md) — estilo, diagramas C4 e de sequência
- [adrs/](adrs/) — as decisões de arquitetura (ADRs)
- [docs/4-solid.md](docs/4-solid.md) — os 5 princípios SOLID no código
- [docs/5-clean-code.md](docs/5-clean-code.md) — práticas de Clean Code e o linter
- [docs/6-gof.md](docs/6-gof.md) — os padrões GoF aplicados
- [docs/7-transversal.md](docs/7-transversal.md) — o padrão transversal (observabilidade)
- [docs/8-conclusao.md](docs/8-conclusao.md) — o que funcionou, o que não, e referências
- [diagrams/](diagrams/) — fontes dos diagramas (Mermaid)

## Fluxo de trabalho do grupo

Veja [`CONTRIBUTING.md`](CONTRIBUTING.md).
