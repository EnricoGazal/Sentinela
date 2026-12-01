import argparse
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from sentinela.dominio import Alerta, ErroEntrada, Origem
from sentinela.fila import AlertaTriado, FilaDeInvestigacao
from sentinela.ingestao import EmailAdapter, FirewallAdapter, Normalizador, texto
from sentinela.observabilidade import (
    ClassificadorObservado,
    configurar_logging,
    novo_id_triagem,
    registrar_rejeicoes,
)
from sentinela.triagem import (
    CadeiaDeRegras,
    Classificador,
    ClassificadorComReputacao,
    EmailSuspeitoNaCaixa,
    EntregaMaliciosa,
    EventoSuspeito,
    ReputacaoLocal,
)

_ADAPTADORES: dict[Origem, Normalizador] = {
    Origem.FIREWALL: FirewallAdapter(),
    Origem.EMAIL: EmailAdapter(),
}


def _ler_texto(caminho: Path) -> str:
    try:
        return caminho.read_text(encoding="utf-8")
    except OSError as erro:
        raise ErroEntrada(f"Não foi possível ler {caminho}: {erro}") from erro
    except UnicodeDecodeError as erro:
        raise ErroEntrada(f"{caminho} não está em UTF-8: {erro}") from erro


def ler_eventos(caminho: Path) -> list[object]:
    try:
        conteudo = json.loads(_ler_texto(caminho))
    except json.JSONDecodeError as erro:
        raise ErroEntrada(f"JSON inválido em {caminho}: {erro}") from erro
    if not isinstance(conteudo, list):
        raise ErroEntrada("O arquivo de eventos deve conter uma lista JSON")
    return conteudo


def normalizar_evento(evento: object) -> Alerta:
    if not isinstance(evento, Mapping):
        raise ErroEntrada("O evento deve ser um objeto JSON")
    valor = texto(evento, "origem")
    try:
        origem = Origem(valor)
    except ValueError as erro:
        raise ErroEntrada(f"Campo origem desconhecido: {valor}") from erro
    return _ADAPTADORES[origem].normalizar(evento)


def normalizar_todos(
    eventos: Iterable[object],
) -> tuple[list[Alerta], list[str]]:
    alertas: list[Alerta] = []
    erros: list[str] = []
    for indice, evento in enumerate(eventos):
        try:
            alertas.append(normalizar_evento(evento))
        except ErroEntrada as erro:
            erros.append(f"Evento {indice}: {erro}")
    return alertas, erros


def ler_indicadores_maliciosos(caminho: Path | None) -> list[str]:
    if caminho is None:
        return []
    linhas = _ler_texto(caminho).splitlines()
    return [linha.strip() for linha in linhas if linha.strip()]


def montar_classificador(indicadores_maliciosos: Iterable[str]) -> Classificador:
    cadeia = CadeiaDeRegras((EntregaMaliciosa(), EmailSuspeitoNaCaixa(), EventoSuspeito()))
    reputacao = ReputacaoLocal(indicadores_maliciosos)
    return ClassificadorComReputacao(cadeia, reputacao)


def formatar_fila(triados: Sequence[AlertaTriado]) -> str:
    if not triados:
        return "Nenhum alerta para investigar."
    linhas = [
        f"{indice}. [{triado.decisao.prioridade.value.upper()}] "
        f"{triado.alerta.origem.value}:{triado.alerta.identificador} "
        f"({triado.alerta.indicador}) - {triado.decisao.motivo}"
        for indice, triado in enumerate(triados, start=1)
    ]
    return "\n".join(linhas)


def _analisador() -> argparse.ArgumentParser:
    analisador = argparse.ArgumentParser(
        prog="sentinela",
        description="Triagem automatizada de alertas de segurança.",
    )
    analisador.add_argument(
        "eventos",
        type=Path,
        help="Arquivo JSON com a lista de eventos de firewall e e-mail a triar",
    )
    analisador.add_argument(
        "--maliciosos",
        type=Path,
        default=None,
        help="Arquivo com um indicador (IP ou domínio) malicioso conhecido por linha",
    )
    return analisador


def main(argv: Sequence[str] | None = None) -> int:
    args = _analisador().parse_args(argv)
    logger = configurar_logging()

    try:
        eventos = ler_eventos(args.eventos)
        maliciosos = ler_indicadores_maliciosos(args.maliciosos)
    except ErroEntrada as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    alertas, avisos = normalizar_todos(eventos)
    for aviso in avisos:
        print(f"Aviso: {aviso}", file=sys.stderr)

    id_triagem = novo_id_triagem()
    registrar_rejeicoes(logger, avisos, id_triagem=id_triagem)
    classificador = ClassificadorObservado(montar_classificador(maliciosos), logger, id_triagem)
    fila = FilaDeInvestigacao(classificador).ordenar(alertas)
    print(formatar_fila(fila))
    return 0


if __name__ == "__main__":
    sys.exit(main())
