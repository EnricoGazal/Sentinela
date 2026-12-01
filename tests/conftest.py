import json
import logging

import pytest

from sentinela.observabilidade import NOME_LOGGER, FormatadorJSON


class _ManipuladorDeLista(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.linhas: list[dict[str, object]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.linhas.append(json.loads(self.format(record)))


@pytest.fixture
def logs_sentinela():
    """Captura, já decodificadas, as linhas JSON emitidas pelo logger da aplicação."""
    logger = logging.getLogger(NOME_LOGGER)
    manipulador = _ManipuladorDeLista()
    manipulador.setFormatter(FormatadorJSON())
    logger.addHandler(manipulador)
    yield manipulador.linhas
    logger.removeHandler(manipulador)
