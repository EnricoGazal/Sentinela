from fastapi import FastAPI
from pydantic import BaseModel, Field

from sentinela.entrada.cli import montar_classificador, normalizar_todos
from sentinela.fila import FilaDeInvestigacao
from sentinela.observabilidade import (
    ClassificadorObservado,
    configurar_logging,
    novo_id_triagem,
    registrar_rejeicoes,
)

LIMITE_DE_EVENTOS = 1000

app = FastAPI(
    title="Sentinela",
    description="Triagem automatizada de alertas de segurança.",
)
_logger = configurar_logging()


class RequisicaoTriagem(BaseModel):
    eventos: list[dict[str, object]] = Field(max_length=LIMITE_DE_EVENTOS)
    maliciosos: list[str] = Field(default_factory=list)


class AlertaTriadoResposta(BaseModel):
    origem: str
    identificador: str
    indicador: str
    prioridade: str
    motivo: str


class RespostaTriagem(BaseModel):
    id_triagem: str
    fila: list[AlertaTriadoResposta]
    avisos: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/triagem", response_model=RespostaTriagem)
def triar(requisicao: RequisicaoTriagem) -> RespostaTriagem:
    id_triagem = novo_id_triagem()
    alertas, avisos = normalizar_todos(requisicao.eventos)
    registrar_rejeicoes(_logger, avisos, id_triagem=id_triagem)

    classificador = ClassificadorObservado(
        montar_classificador(requisicao.maliciosos), _logger, id_triagem
    )
    fila = FilaDeInvestigacao(classificador).ordenar(alertas)

    resposta = [
        AlertaTriadoResposta(
            origem=triado.alerta.origem.value,
            identificador=triado.alerta.identificador,
            indicador=triado.alerta.indicador,
            prioridade=triado.decisao.prioridade.value,
            motivo=triado.decisao.motivo,
        )
        for triado in fila
    ]
    return RespostaTriagem(id_triagem=id_triagem, fila=resposta, avisos=avisos)
