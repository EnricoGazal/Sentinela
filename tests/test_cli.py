import json

import pytest

from sentinela.dominio import ErroEntrada
from sentinela.entrada.cli import (
    formatar_fila,
    ler_eventos,
    ler_indicadores_maliciosos,
    main,
    normalizar_todos,
)


def escrever(tmp_path, nome, conteudo):
    caminho = tmp_path / nome
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def test_normaliza_eventos_mistos_e_acumula_erros():
    eventos = [
        {"origem": "firewall", "event_id": "1", "action": "deny", "src_ip": "203.0.113.7"},
        {
            "origem": "email",
            "message_id": "2",
            "verdict": "suspicious",
            "sender_domain": "evil.example",
        },
        {"origem": "satelite", "event_id": "3"},
    ]

    alertas, erros = normalizar_todos(eventos)

    assert len(alertas) == 2
    assert len(erros) == 1
    assert "Evento 2" in erros[0]


def test_ler_eventos_rejeita_json_que_nao_e_lista(tmp_path):
    caminho = escrever(tmp_path, "eventos.json", json.dumps({"nao": "lista"}))

    with pytest.raises(ErroEntrada, match="lista JSON"):
        ler_eventos(caminho)


def test_ler_eventos_rejeita_json_invalido(tmp_path):
    caminho = escrever(tmp_path, "eventos.json", "{invalido")

    with pytest.raises(ErroEntrada, match="JSON inválido"):
        ler_eventos(caminho)


def test_ler_indicadores_maliciosos_ignora_linhas_vazias(tmp_path):
    caminho = escrever(tmp_path, "maliciosos.txt", "evil.example\n\n  \nruim.example\n")

    assert ler_indicadores_maliciosos(caminho) == ["evil.example", "ruim.example"]


def test_ler_indicadores_maliciosos_sem_arquivo_devolve_vazio():
    assert ler_indicadores_maliciosos(None) == []


def test_formatar_fila_vazia():
    assert formatar_fila([]) == "Nenhum alerta para investigar."


def test_main_ordena_e_imprime_fila(tmp_path, capsys):
    eventos = [
        {"origem": "firewall", "event_id": "fw-1", "action": "allow", "src_ip": "203.0.113.7"},
        {
            "origem": "email",
            "message_id": "em-1",
            "verdict": "suspicious",
            "sender_domain": "normal.example",
        },
    ]
    caminho = escrever(tmp_path, "eventos.json", json.dumps(eventos))

    codigo = main([str(caminho)])
    saida = capsys.readouterr().out

    assert codigo == 0
    assert saida.index("em-1") < saida.index("fw-1")


def test_main_usa_lista_de_maliciosos(tmp_path, capsys):
    eventos = [
        {"origem": "firewall", "event_id": "fw-1", "action": "allow", "src_ip": "203.0.113.7"},
    ]
    caminho_eventos = escrever(tmp_path, "eventos.json", json.dumps(eventos))
    caminho_maliciosos = escrever(tmp_path, "maliciosos.txt", "203.0.113.7\n")

    codigo = main([str(caminho_eventos), "--maliciosos", str(caminho_maliciosos)])
    saida = capsys.readouterr().out

    assert codigo == 0
    assert "[ALTA]" in saida


def test_main_relata_erro_de_arquivo_inexistente(tmp_path, capsys):
    codigo = main([str(tmp_path / "nao-existe.json")])

    assert codigo == 1
    assert "Erro" in capsys.readouterr().err


def test_main_relata_eventos_invalidos_como_aviso(tmp_path, capsys):
    eventos = [{"origem": "satelite", "event_id": "1"}]
    caminho = escrever(tmp_path, "eventos.json", json.dumps(eventos))

    codigo = main([str(caminho)])
    saida = capsys.readouterr()

    assert codigo == 0
    assert "Aviso" in saida.err
    assert saida.out.strip() == "Nenhum alerta para investigar."


def test_main_registra_decisoes_em_log_sem_alterar_a_saida_da_fila(
    tmp_path, capsys, logs_sentinela
):
    eventos = [
        {"origem": "firewall", "event_id": "fw-1", "action": "allow", "src_ip": "203.0.113.7"},
        {"origem": "satelite", "event_id": "2"},
    ]
    caminho = escrever(tmp_path, "eventos.json", json.dumps(eventos))

    codigo = main([str(caminho)])
    saida = capsys.readouterr().out

    assert codigo == 0
    assert saida.strip().startswith("1. [BAIXA] firewall:fw-1")
    assert [linha["evento"] for linha in logs_sentinela] == ["evento_rejeitado", "alerta_triado"]
    assert len({linha["id_triagem"] for linha in logs_sentinela}) == 1


def test_ler_eventos_rejeita_arquivo_fora_de_utf8(tmp_path):
    caminho = tmp_path / "eventos.json"
    caminho.write_bytes(b"\xff\xfe[]")

    with pytest.raises(ErroEntrada, match="UTF-8"):
        ler_eventos(caminho)


def test_ler_indicadores_maliciosos_rejeita_arquivo_inexistente(tmp_path):
    with pytest.raises(ErroEntrada, match="Não foi possível ler"):
        ler_indicadores_maliciosos(tmp_path / "nao-existe.txt")


def test_ler_indicadores_maliciosos_rejeita_arquivo_fora_de_utf8(tmp_path):
    caminho = tmp_path / "maliciosos.txt"
    caminho.write_bytes(b"evil\xff\n")

    with pytest.raises(ErroEntrada, match="UTF-8"):
        ler_indicadores_maliciosos(caminho)


def test_normaliza_item_que_nao_e_objeto_como_erro_do_evento():
    eventos = [1, "texto", None, ["lista"]]

    alertas, erros = normalizar_todos(eventos)

    assert alertas == []
    assert len(erros) == 4
    assert all("objeto JSON" in erro for erro in erros)


@pytest.mark.parametrize("nome_maliciosos", ["nao-existe.txt", "."])
def test_main_relata_erro_de_arquivo_de_maliciosos_sem_traceback(tmp_path, capsys, nome_maliciosos):
    eventos = [{"origem": "firewall", "event_id": "1", "action": "deny", "src_ip": "10.0.0.1"}]
    caminho = escrever(tmp_path, "eventos.json", json.dumps(eventos))

    codigo = main([str(caminho), "--maliciosos", str(tmp_path / nome_maliciosos)])
    saida = capsys.readouterr()

    assert codigo == 1
    assert saida.err.startswith("Erro: ")
    assert saida.out == ""


def test_main_relata_item_que_nao_e_objeto_como_aviso(tmp_path, capsys):
    eventos = [
        7,
        {"origem": "firewall", "event_id": "fw-1", "action": "deny", "src_ip": "10.0.0.1"},
    ]
    caminho = escrever(tmp_path, "eventos.json", json.dumps(eventos))

    codigo = main([str(caminho)])
    saida = capsys.readouterr()

    assert codigo == 0
    assert "Aviso: Evento 0: O evento deve ser um objeto JSON" in saida.err
    assert "fw-1" in saida.out
