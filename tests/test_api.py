from fastapi.testclient import TestClient

from sentinela.entrada.api import app

cliente = TestClient(app)


def test_health_responde_ok():
    resposta = cliente.get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_triagem_ordena_alertas_por_prioridade():
    eventos = [
        {"origem": "firewall", "event_id": "fw-1", "action": "allow", "src_ip": "203.0.113.7"},
        {
            "origem": "email",
            "message_id": "em-1",
            "verdict": "suspicious",
            "sender_domain": "normal.example",
        },
    ]

    resposta = cliente.post("/triagem", json=eventos)
    corpo = resposta.json()

    assert resposta.status_code == 200
    assert [item["identificador"] for item in corpo["fila"]] == ["em-1", "fw-1"]
    assert corpo["avisos"] == []


def test_triagem_relata_evento_invalido_como_aviso_sem_quebrar():
    eventos = [{"origem": "satelite", "event_id": "1"}]

    resposta = cliente.post("/triagem", json=eventos)
    corpo = resposta.json()

    assert resposta.status_code == 200
    assert corpo["fila"] == []
    assert len(corpo["avisos"]) == 1
