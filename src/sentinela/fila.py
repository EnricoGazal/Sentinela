from collections.abc import Iterable
from dataclasses import dataclass

from sentinela.dominio import Alerta, Decisao, Prioridade
from sentinela.triagem import Classificador, ContextoTriagem

_ORDEM_DE_INVESTIGACAO: dict[Prioridade, int] = {
    Prioridade.ALTA: 0,
    Prioridade.MEDIA: 1,
    Prioridade.BAIXA: 2,
}


@dataclass(frozen=True, slots=True)
class AlertaTriado:
    alerta: Alerta
    decisao: Decisao


def _urgencia(triado: AlertaTriado) -> int:
    return _ORDEM_DE_INVESTIGACAO[triado.decisao.prioridade]


class FilaDeInvestigacao:
    """Classifica cada alerta e devolve a lista na ordem em que deve ser investigada."""

    def __init__(self, classificador: Classificador) -> None:
        self._classificador = classificador

    def ordenar(self, alertas: Iterable[Alerta]) -> list[AlertaTriado]:
        triados = [
            AlertaTriado(alerta, self._classificador.classificar(ContextoTriagem(alerta)))
            for alerta in alertas
        ]
        return sorted(triados, key=_urgencia)
