"""Ferramenta de apoio à documentação.

`verificar`: confere se cada link de código citado em docs/ e adrs/ aponta
para um arquivo e um símbolo (classe, função ou constante) que realmente
existem — a regra de ouro é que toda afirmação da documentação prova o que
diz apontando pro código.

`permalinks`: troca esses links relativos (usados durante o desenvolvimento,
quando o código ainda muda de lugar) pelos links permanentes do GitHub com o
hash do commit, para a entrega final.
"""

import argparse
import ast
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTAS_DOCUMENTACAO = ("docs", "adrs")
PADRAO_LINK = re.compile(r"\[([^\]]+)\]\((\.\./[^)\s]+\.py)#([A-Za-z_][A-Za-z0-9_]*)\)")


class ErroDocumentacao(ValueError):
    """Um link de código na documentação não pôde ser resolvido."""


@dataclass(frozen=True, slots=True)
class LinkDeCodigo:
    arquivo_md: Path
    texto: str
    caminho_relativo: str
    simbolo: str


def arquivos_de_documentacao() -> Iterator[Path]:
    for pasta in PASTAS_DOCUMENTACAO:
        yield from sorted((RAIZ / pasta).rglob("*.md"))


def links_em(arquivo_md: Path) -> Iterator[LinkDeCodigo]:
    conteudo = arquivo_md.read_text(encoding="utf-8")
    for casamento in PADRAO_LINK.finditer(conteudo):
        texto, caminho_relativo, simbolo = casamento.groups()
        yield LinkDeCodigo(arquivo_md, texto, caminho_relativo, simbolo)


def resolver_arquivo_py(arquivo_md: Path, caminho_relativo: str) -> Path:
    return (arquivo_md.parent / caminho_relativo).resolve()


def no_define_simbolo(no: ast.AST, simbolo: str) -> bool:
    if isinstance(no, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
        return no.name == simbolo
    if isinstance(no, ast.Assign):
        return any(isinstance(alvo, ast.Name) and alvo.id == simbolo for alvo in no.targets)
    if isinstance(no, ast.AnnAssign):
        return isinstance(no.target, ast.Name) and no.target.id == simbolo
    return False


def linha_do_simbolo(arquivo_py: Path, simbolo: str) -> int:
    arvore = ast.parse(arquivo_py.read_text(encoding="utf-8"), filename=str(arquivo_py))
    for no in ast.walk(arvore):
        if no_define_simbolo(no, simbolo):
            return no.lineno
    raise ErroDocumentacao(f"símbolo '{simbolo}' não encontrado em {arquivo_py}")


def erro_do_link(link: LinkDeCodigo) -> str | None:
    arquivo_py = resolver_arquivo_py(link.arquivo_md, link.caminho_relativo)
    if not arquivo_py.is_file():
        return f"{link.arquivo_md}: arquivo não encontrado: {link.caminho_relativo}"
    try:
        linha_do_simbolo(arquivo_py, link.simbolo)
    except ErroDocumentacao:
        return f"{link.arquivo_md}: símbolo '{link.simbolo}' não existe em {link.caminho_relativo}"
    return None


def verificar() -> list[str]:
    erros = []
    for arquivo_md in arquivos_de_documentacao():
        for link in links_em(arquivo_md):
            erro = erro_do_link(link)
            if erro is not None:
                erros.append(erro)
    return erros


def permalink(repo: str, sha: str, arquivo_py: Path, linha: int) -> str:
    caminho_no_repo = arquivo_py.relative_to(RAIZ)
    return f"https://github.com/{repo}/blob/{sha}/{caminho_no_repo}#L{linha}"


def substituir_por_permalinks(repo: str, sha: str) -> None:
    for arquivo_md in arquivos_de_documentacao():
        conteudo = arquivo_md.read_text(encoding="utf-8")

        def substituicao(casamento: re.Match[str], arquivo_md: Path = arquivo_md) -> str:
            texto, caminho_relativo, simbolo = casamento.groups()
            arquivo_py = resolver_arquivo_py(arquivo_md, caminho_relativo)
            linha = linha_do_simbolo(arquivo_py, simbolo)
            return f"[{texto}]({permalink(repo, sha, arquivo_py, linha)})"

        novo_conteudo = PADRAO_LINK.sub(substituicao, conteudo)
        if novo_conteudo != conteudo:
            arquivo_md.write_text(novo_conteudo, encoding="utf-8")


def _analisador() -> argparse.ArgumentParser:
    analisador = argparse.ArgumentParser(prog="scripts/docs.py")
    subcomandos = analisador.add_subparsers(dest="comando", required=True)
    subcomandos.add_parser("verificar", help="confere os links de código na documentação")
    comando_permalinks = subcomandos.add_parser(
        "permalinks", help="troca links relativos por permalinks do GitHub"
    )
    comando_permalinks.add_argument("--repo", required=True, help="ex.: EnricoGazal/Sentinela")
    comando_permalinks.add_argument("--sha", required=True, help="hash do commit da entrega")
    return analisador


def main(argv: Sequence[str] | None = None) -> int:
    args = _analisador().parse_args(argv)

    if args.comando == "verificar":
        erros = verificar()
        for erro in erros:
            print(erro, file=sys.stderr)
        if erros:
            print(f"\n{len(erros)} link(s) de código quebrado(s).", file=sys.stderr)
            return 1
        print("Todos os links de código na documentação são válidos.")
        return 0

    try:
        substituir_por_permalinks(args.repo, args.sha)
    except ErroDocumentacao as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        print(
            "Rode 'python scripts/docs.py verificar' primeiro para achar todos os links quebrados.",
            file=sys.stderr,
        )
        return 1
    print("Links convertidos em permalinks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
