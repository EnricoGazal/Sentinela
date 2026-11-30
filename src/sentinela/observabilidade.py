import json
import logging
import sys
from datetime import UTC, datetime

from sentinela.dominio import Alerta, Decisao

NOME_LOGGER = "sentinela"


class FormatadorJSON(logging.Formatter):
    """Formata cada registro de log como uma linha JSON, para consumo por ferramentas externas."""

    def format(self, record: logging.LogRecord) -> str:
        entrada = {
            "timestamp": datetime.now(UTC).isoformat(),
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


def registrar_decisao(logger: logging.Logger, alerta: Alerta, decisao: Decisao) -> None:
    logger.info(
        "alerta_triado",
        extra={
            "dados": {
                "origem": alerta.origem.value,
                "identificador": alerta.identificador,
                "indicador": alerta.indicador,
                "prioridade": decisao.prioridade.value,
                "motivo": decisao.motivo,
            }
        },
    )
