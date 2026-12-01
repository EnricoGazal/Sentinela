import json
import logging

from sentinela.dominio import Alerta, Decisao, Origem, Prioridade, Sinal
from sentinela.observabilidade import (
    ClassificadorObservado,
    FormatadorJSON,
    novo_id_triagem,
    registrar_decisao,
    registrar_rejeicoes,
)
from sentinela.triagem import ContextoTriagem


def montar_logger_de_teste() -> tuple[logging.Logger, logging.Handler, list[str]]:
    linhas: list[str] = []

    class _ManipuladorDeLista(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            linhas.append(self.format(record))

    manipulador = _ManipuladorDeLista()
    manipulador.setFormatter(FormatadorJSON())
    logger = logging.getLogger("sentinela.teste")
    logger.handlers.clear()
    logger.addHandler(manipulador)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, manipulador, linhas


class _ClassificadorFixo:
    def __init__(self, decisao: Decisao) -> None:
        self.decisao = decisao
        self.contextos: list[ContextoTriagem] = []

    def classificar(self, contexto: ContextoTriagem) -> Decisao:
        self.contextos.append(contexto)
        return self.decisao


ALERTA = Alerta(Origem.EMAIL, "email-01", Sinal.SUSPEITO, "evil.example")
DECISAO = Decisao(Prioridade.ALTA, "E-mail suspeito que chegou à caixa de entrada")


def test_registrar_decisao_gera_uma_linha_json_com_os_dados_do_alerta():
    logger, _, linhas = montar_logger_de_teste()

    registrar_decisao(logger, ALERTA, DECISAO, id_triagem="lote-1")

    assert len(linhas) == 1
    entrada = json.loads(linhas[0])
    assert entrada["evento"] == "alerta_triado"
    assert entrada["id_triagem"] == "lote-1"
    assert entrada["origem"] == "email"
    assert entrada["identificador"] == "email-01"
    assert entrada["indicador"] == "evil.example"
    assert entrada["prioridade"] == "alta"
    assert entrada["motivo"] == DECISAO.motivo
    assert "timestamp" in entrada
    assert entrada["nivel"] == "INFO"


def test_registrar_rejeicoes_gera_um_aviso_por_evento_rejeitado():
    logger, _, linhas = montar_logger_de_teste()

    registrar_rejeicoes(logger, ["Evento 0: erro", "Evento 3: erro"], id_triagem="lote-1")

    entradas = [json.loads(linha) for linha in linhas]
    assert [entrada["evento"] for entrada in entradas] == ["evento_rejeitado"] * 2
    assert [entrada["nivel"] for entrada in entradas] == ["WARNING"] * 2
    assert entradas[1]["motivo"] == "Evento 3: erro"
    assert entradas[1]["id_triagem"] == "lote-1"


def test_classificador_observado_devolve_a_decisao_do_decorado_e_a_registra():
    logger, _, linhas = montar_logger_de_teste()
    decorado = _ClassificadorFixo(DECISAO)
    contexto = ContextoTriagem(ALERTA)

    decisao = ClassificadorObservado(decorado, logger, "lote-7").classificar(contexto)

    assert decisao is DECISAO
    assert decorado.contextos == [contexto]
    entrada = json.loads(linhas[0])
    assert entrada["id_triagem"] == "lote-7"
    assert entrada["identificador"] == "email-01"
    assert entrada["prioridade"] == "alta"


def test_novo_id_triagem_e_unico_por_execucao():
    assert novo_id_triagem() != novo_id_triagem()
