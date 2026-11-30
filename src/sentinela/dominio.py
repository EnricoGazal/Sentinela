from dataclasses import dataclass
from enum import StrEnum


class Origem(StrEnum):
    FIREWALL = "firewall"
    EMAIL = "email"


class Sinal(StrEnum):
    BLOQUEADO = "bloqueado"
    ENTREGUE = "entregue"
    SUSPEITO = "suspeito"
    REGULAR = "regular"


class Prioridade(StrEnum):
    ALTA = "alta"
    MEDIA = "media"
    BAIXA = "baixa"


class ErroEntrada(ValueError):
    """O evento recebido não segue o contrato da fonte."""


class ErroConflito(ValueError):
    """A mesma chave de evento foi usada para outro conteúdo."""


@dataclass(frozen=True, slots=True)
class Alerta:
    origem: Origem
    identificador: str
    sinal: Sinal
    indicador: str


@dataclass(frozen=True, slots=True)
class Decisao:
    prioridade: Prioridade
    motivo: str
