import json
import logging

from sentinela.dominio import Alerta, Decisao, Origem, Prioridade, Sinal
from sentinela.observabilidade import FormatadorJSON, registrar_decisao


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


def test_registrar_decisao_gera_uma_linha_json_com_os_dados_do_alerta():
    logger, _, linhas = montar_logger_de_teste()
    alerta = Alerta(Origem.EMAIL, "email-01", Sinal.SUSPEITO, "evil.example")
    decisao = Decisao(Prioridade.ALTA, "E-mail suspeito que chegou à caixa de entrada")

    registrar_decisao(logger, alerta, decisao)

    assert len(linhas) == 1
    entrada = json.loads(linhas[0])
    assert entrada["evento"] == "alerta_triado"
    assert entrada["origem"] == "email"
    assert entrada["identificador"] == "email-01"
    assert entrada["prioridade"] == "alta"
    assert entrada["motivo"] == decisao.motivo
    assert "timestamp" in entrada
    assert entrada["nivel"] == "INFO"
