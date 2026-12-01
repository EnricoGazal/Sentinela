import pytest
from fastapi.testclient import TestClient

from sentinela.entrada.api import LIMITE_DE_EVENTOS, app

cliente = TestClient(app)

FIREWALL = {"origem": "firewall", "event_id": "fw-1", "action": "allow", "src_ip": "203.0.113.7"}
EMAIL = {
    "origem": "email",
    "message_id": "em-1",
    "verdict": "suspicious",
    "sender_domain": "normal.example",
}


def test_health_responde_ok():
    resposta = cliente.get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_triagem_ordena_alertas_por_prioridade():
    resposta = cliente.post("/triagem", json={"eventos": [FIREWALL, EMAIL]})
    corpo = resposta.json()

    assert resposta.status_code == 200
    assert [item["identificador"] for item in corpo["fila"]] == ["em-1", "fw-1"]
    assert [item["prioridade"] for item in corpo["fila"]] == ["alta", "baixa"]
    assert corpo["avisos"] == []


def test_triagem_usa_indicadores_maliciosos_informados():
    resposta = cliente.post("/triagem", json={"eventos": [FIREWALL], "maliciosos": ["203.0.113.7"]})
    item = resposta.json()["fila"][0]

    assert resposta.status_code == 200
    assert item["prioridade"] == "alta"
    assert item["motivo"] == "Indicador malicioso em evento não bloqueado"


def test_triagem_relata_evento_invalido_como_aviso_sem_quebrar():
    resposta = cliente.post("/triagem", json={"eventos": [{"origem": "satelite", "event_id": "1"}]})
    corpo = resposta.json()

    assert resposta.status_code == 200
    assert corpo["fila"] == []
    assert len(corpo["avisos"]) == 1


@pytest.mark.parametrize(
    "corpo",
    [
        [FIREWALL],
        {"eventos": "nao-e-lista"},
        {"eventos": [1, "texto"]},
        {"eventos": [FIREWALL], "maliciosos": "203.0.113.7"},
        {},
    ],
)
def test_triagem_rejeita_corpo_fora_do_contrato_com_422(corpo):
    resposta = cliente.post("/triagem", json=corpo)

    assert resposta.status_code == 422


def test_triagem_rejeita_json_malformado_com_422():
    resposta = cliente.post(
        "/triagem", content=b"{invalido", headers={"content-type": "application/json"}
    )

    assert resposta.status_code == 422


def test_triagem_rejeita_lote_acima_do_limite():
    resposta = cliente.post("/triagem", json={"eventos": [FIREWALL] * (LIMITE_DE_EVENTOS + 1)})

    assert resposta.status_code == 422


def test_triagem_registra_decisoes_e_rejeicoes_com_o_mesmo_id(logs_sentinela):
    eventos = [FIREWALL, EMAIL, {"origem": "satelite"}]

    corpo = cliente.post("/triagem", json={"eventos": eventos}).json()

    assert [linha["evento"] for linha in logs_sentinela].count("alerta_triado") == 2
    assert [linha["evento"] for linha in logs_sentinela].count("evento_rejeitado") == 1
    assert {linha["id_triagem"] for linha in logs_sentinela} == {corpo["id_triagem"]}


def test_cada_requisicao_recebe_um_id_de_triagem_diferente():
    primeira = cliente.post("/triagem", json={"eventos": []}).json()
    segunda = cliente.post("/triagem", json={"eventos": []}).json()

    assert primeira["id_triagem"] != segunda["id_triagem"]
