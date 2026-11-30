from collections.abc import Mapping
from ipaddress import ip_address
from typing import ClassVar, Protocol

from sentinela.dominio import Alerta, ErroEntrada, Origem, Sinal


class Normalizador(Protocol):
    def normalizar(self, evento: Mapping[str, object]) -> Alerta: ...


def texto(evento: Mapping[str, object], campo: str) -> str:
    valor = evento.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ErroEntrada(f"Campo obrigatório inválido: {campo}")
    return valor.strip()


class FirewallAdapter:
    _sinais: ClassVar[dict[str, Sinal]] = {
        "deny": Sinal.BLOQUEADO,
        "allow": Sinal.REGULAR,
        "flag": Sinal.SUSPEITO,
    }

    def normalizar(self, evento: Mapping[str, object]) -> Alerta:
        identificador = texto(evento, "event_id")
        acao = texto(evento, "action").lower()
        endereco = texto(evento, "src_ip")
        sinal = self._sinais.get(acao)
        if sinal is None:
            raise ErroEntrada(f"Ação de firewall desconhecida: {acao}")
        try:
            indicador = ip_address(endereco).compressed
        except ValueError as erro:
            raise ErroEntrada("Campo src_ip deve conter um endereço IP válido") from erro
        return Alerta(Origem.FIREWALL, identificador, sinal, indicador)


class EmailAdapter:
    _sinais: ClassVar[dict[str, Sinal]] = {
        "quarantined": Sinal.BLOQUEADO,
        "delivered": Sinal.ENTREGUE,
        "suspicious": Sinal.SUSPEITO,
        "clean": Sinal.REGULAR,
    }

    def normalizar(self, evento: Mapping[str, object]) -> Alerta:
        identificador = texto(evento, "message_id")
        veredito = texto(evento, "verdict").lower()
        indicador = texto(evento, "sender_domain").lower().rstrip(".")
        sinal = self._sinais.get(veredito)
        if sinal is None:
            raise ErroEntrada(f"Veredito de e-mail desconhecido: {veredito}")
        if not indicador or "@" in indicador or any(letra.isspace() for letra in indicador):
            raise ErroEntrada("Campo sender_domain deve conter somente o domínio")
        return Alerta(Origem.EMAIL, identificador, sinal, indicador)
