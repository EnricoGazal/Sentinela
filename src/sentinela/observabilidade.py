import json
import logging
import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from uuid import uuid4

from sentinela.dominio import Alerta, Decisao
from sentinela.triagem import Classificador, ContextoTriagem

NOME_LOGGER = "sentinela"


class FormatadorJSON(logging.Formatter):
    """Formata cada registro de log como uma linha JSON, para consumo por ferramentas externas."""

    def format(self, record: logging.LogRecord) -> str:
        entrada = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "nivel": record.levelname,
            "evento": record.getMessage(),
        }
        dados = getattr(record, "dados", None)
        if dados is not None:
            entrada.update(dados)
        return json.dumps(entrada, ensure_ascii=False)


def configurar_logging(nivel: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(NOME_LOGGER)
    if not logger.handlers:
        manipulador = logging.StreamHandler(sys.stderr)
        manipulador.setFormatter(FormatadorJSON())
        logger.addHandler(manipulador)
    logger.setLevel(nivel)
    logger.propagate = False
    return logger


def novo_id_triagem() -> str:
    """Identifica uma execução de triagem para correlacionar as linhas de log que ela gera."""
    return uuid4().hex


def registrar_decisao(
    logger: logging.Logger, alerta: Alerta, decisao: Decisao, *, id_triagem: str
) -> None:
    logger.info(
        "alerta_triado",
        extra={
            "dados": {
                "id_triagem": id_triagem,
                "origem": alerta.origem.value,
                "identificador": alerta.identificador,
                "indicador": alerta.indicador,
                "prioridade": decisao.prioridade.value,
                "motivo": decisao.motivo,
            }
        },
    )


def registrar_rejeicoes(logger: logging.Logger, avisos: Iterable[str], *, id_triagem: str) -> None:
    for aviso in avisos:
        logger.warning(
            "evento_rejeitado",
            extra={"dados": {"id_triagem": id_triagem, "motivo": aviso}},
        )


class ClassificadorObservado:
    """Decorator: registra cada decisão do classificador decorado sem alterar as regras (OCP)."""

    def __init__(
        self, classificador: Classificador, logger: logging.Logger, id_triagem: str
    ) -> None:
        self._classificador = classificador
        self._logger = logger
        self._id_triagem = id_triagem

    def classificar(self, contexto: ContextoTriagem) -> Decisao:
        decisao = self._classificador.classificar(contexto)
        registrar_decisao(self._logger, contexto.alerta, decisao, id_triagem=self._id_triagem)
        return decisao
