from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Protocol

from sentinela.dominio import Alerta, Decisao, Origem, Prioridade, Sinal


@dataclass(frozen=True, slots=True)
class ContextoTriagem:
    alerta: Alerta
    malicioso: bool = False


class Classificador(Protocol):
    def classificar(self, contexto: ContextoTriagem) -> Decisao: ...


class Regra(Protocol):
    def avaliar(self, contexto: ContextoTriagem) -> Decisao | None: ...


class EntregaMaliciosa:
    def avaliar(self, contexto: ContextoTriagem) -> Decisao | None:
        if contexto.malicioso and contexto.alerta.sinal in (Sinal.ENTREGUE, Sinal.REGULAR):
            return Decisao(Prioridade.ALTA, "Indicador malicioso em evento não bloqueado")
        return None


class EmailSuspeitoNaCaixa:
    def avaliar(self, contexto: ContextoTriagem) -> Decisao | None:
        alerta = contexto.alerta
        if alerta.origem is Origem.EMAIL and alerta.sinal is Sinal.SUSPEITO:
            return Decisao(Prioridade.ALTA, "E-mail suspeito que chegou à caixa de entrada")
        return None


class EventoSuspeito:
    def avaliar(self, contexto: ContextoTriagem) -> Decisao | None:
        if contexto.malicioso or contexto.alerta.sinal is Sinal.SUSPEITO:
            return Decisao(Prioridade.MEDIA, "Evento suspeito ou ameaça já contida")
        return None


class CadeiaDeRegras:
    def __init__(self, regras: Iterable[Regra]) -> None:
        self._regras = tuple(regras)

    def classificar(self, contexto: ContextoTriagem) -> Decisao:
        for regra in self._regras:
            decisao = regra.avaliar(contexto)
            if decisao is not None:
                return decisao
        return Decisao(Prioridade.BAIXA, "Sem sinais que justifiquem prioridade maior")


class Reputacao(Protocol):
    def e_malicioso(self, indicador: str) -> bool: ...


class ReputacaoLocal:
    def __init__(self, indicadores: Iterable[str]) -> None:
        self._indicadores = frozenset(indicadores)

    def e_malicioso(self, indicador: str) -> bool:
        return indicador in self._indicadores


class ClassificadorComReputacao:
    def __init__(self, classificador: Classificador, reputacao: Reputacao) -> None:
        self._classificador = classificador
        self._reputacao = reputacao

    def classificar(self, contexto: ContextoTriagem) -> Decisao:
        malicioso = contexto.malicioso or self._reputacao.e_malicioso(contexto.alerta.indicador)
        return self._classificador.classificar(replace(contexto, malicioso=malicioso))
