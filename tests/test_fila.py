from sentinela.dominio import Alerta, Origem, Prioridade, Sinal
from sentinela.fila import FilaDeInvestigacao
from sentinela.triagem import (
    CadeiaDeRegras,
    ClassificadorComReputacao,
    EmailSuspeitoNaCaixa,
    EntregaMaliciosa,
    EventoSuspeito,
    ReputacaoLocal,
)


def montar_fila() -> FilaDeInvestigacao:
    cadeia = CadeiaDeRegras((EntregaMaliciosa(), EmailSuspeitoNaCaixa(), EventoSuspeito()))
    reputacao = ReputacaoLocal(("malicioso.example",))
    return FilaDeInvestigacao(ClassificadorComReputacao(cadeia, reputacao))


def test_ordena_do_mais_urgente_para_o_menos_urgente():
    rotina = Alerta(Origem.FIREWALL, "fw-02", Sinal.REGULAR, "198.51.100.7")
    ameaca_bloqueada = Alerta(Origem.FIREWALL, "fw-01", Sinal.BLOQUEADO, "malicioso.example")
    email_suspeito = Alerta(Origem.EMAIL, "email-01", Sinal.SUSPEITO, "normal.example")

    fila = montar_fila().ordenar([rotina, ameaca_bloqueada, email_suspeito])

    assert [triado.alerta.identificador for triado in fila] == ["email-01", "fw-01", "fw-02"]
    assert [triado.decisao.prioridade for triado in fila] == [
        Prioridade.ALTA,
        Prioridade.MEDIA,
        Prioridade.BAIXA,
    ]


def test_mesma_prioridade_mantem_a_ordem_de_chegada():
    primeiro = Alerta(Origem.FIREWALL, "fw-01", Sinal.REGULAR, "198.51.100.1")
    segundo = Alerta(Origem.FIREWALL, "fw-02", Sinal.REGULAR, "198.51.100.2")

    fila = montar_fila().ordenar([primeiro, segundo])

    assert [triado.alerta.identificador for triado in fila] == ["fw-01", "fw-02"]


def test_sem_alertas_devolve_fila_vazia():
    assert montar_fila().ordenar([]) == []
