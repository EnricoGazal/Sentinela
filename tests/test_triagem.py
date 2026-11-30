import pytest

from sentinela.dominio import Alerta, ErroEntrada, Origem, Prioridade, Sinal
from sentinela.ingestao import EmailAdapter, FirewallAdapter
from sentinela.triagem import (
    CadeiaDeRegras,
    ClassificadorComReputacao,
    ContextoTriagem,
    EntregaMaliciosa,
    EventoSuspeito,
    ReputacaoLocal,
)


@pytest.mark.parametrize(
    ("sinal", "indicador", "prioridade"),
    [
        (Sinal.ENTREGUE, "suspeito.example", Prioridade.ALTA),
        (Sinal.BLOQUEADO, "suspeito.example", Prioridade.MEDIA),
        (Sinal.SUSPEITO, "normal.example", Prioridade.MEDIA),
        (Sinal.REGULAR, "normal.example", Prioridade.BAIXA),
    ],
)
def test_classifica_com_precedencia(sinal, indicador, prioridade):
    cadeia = CadeiaDeRegras((EntregaMaliciosa(), EventoSuspeito()))
    reputacao = ReputacaoLocal(("suspeito.example",))
    classificador = ClassificadorComReputacao(cadeia, reputacao)
    alerta = Alerta(Origem.EMAIL, "email-01", sinal, indicador)

    contexto = ContextoTriagem(alerta)
    assert classificador.classificar(contexto).prioridade is prioridade
    assert contexto.malicioso is False


def test_adaptadores_entregam_o_mesmo_contrato():
    firewall = FirewallAdapter().normalizar(
        {"event_id": "01", "action": "deny", "src_ip": "2001:0db8::1"}
    )
    email = EmailAdapter().normalizar(
        {"message_id": "01", "verdict": "quarantined", "sender_domain": "EXAMPLE.NET."}
    )

    assert firewall == Alerta(Origem.FIREWALL, "01", Sinal.BLOQUEADO, "2001:db8::1")
    assert email == Alerta(Origem.EMAIL, "01", Sinal.BLOQUEADO, "example.net")


def test_acao_desconhecida_e_rejeitada():
    with pytest.raises(ErroEntrada, match="Ação de firewall desconhecida"):
        FirewallAdapter().normalizar({"event_id": "01", "action": "other", "src_ip": "::1"})
