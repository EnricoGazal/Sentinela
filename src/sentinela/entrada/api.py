from fastapi import FastAPI
from pydantic import BaseModel

from sentinela.entrada.cli import montar_classificador, normalizar_todos
from sentinela.fila import FilaDeInvestigacao
from sentinela.observabilidade import configurar_logging, registrar_decisao

app = FastAPI(
    title="Sentinela",
    description="Triagem automatizada de alertas de segurança.",
)
_logger = configurar_logging()


class AlertaTriadoResposta(BaseModel):
    origem: str
    identificador: str
    indicador: str
    prioridade: str
    motivo: str


class RespostaTriagem(BaseModel):
    fila: list[AlertaTriadoResposta]
    avisos: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/triagem", response_model=RespostaTriagem)
def triar(eventos: list[dict[str, object]]) -> RespostaTriagem:
    alertas, avisos = normalizar_todos(eventos)
    classificador = montar_classificador(())
    fila = FilaDeInvestigacao(classificador).ordenar(alertas)

    for triado in fila:
        registrar_decisao(_logger, triado.alerta, triado.decisao)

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
    return RespostaTriagem(fila=resposta, avisos=avisos)
