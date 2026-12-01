from pathlib import Path

import pytest
from scripts.docs import (
    ErroDocumentacao,
    LinkDeCodigo,
    erro_do_link,
    linha_do_simbolo,
    links_em,
    main,
    permalink,
    substituir_por_permalinks,
)


def escrever(caminho: Path, conteudo: str) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def test_links_em_extrai_caminho_e_simbolo(tmp_path):
    arquivo_md = escrever(
        tmp_path / "docs" / "6-gof.md",
        "Veja [CadeiaDeRegras](../src/sentinela/triagem.py#CadeiaDeRegras).",
    )

    links = list(links_em(arquivo_md))

    assert links == [
        LinkDeCodigo(arquivo_md, "CadeiaDeRegras", "../src/sentinela/triagem.py", "CadeiaDeRegras")
    ]


def test_linha_do_simbolo_encontra_funcao_e_classe(tmp_path):
    arquivo_py = escrever(
        tmp_path / "modulo.py",
        "def minha_funcao():\n    pass\n\n\nclass MinhaClasse:\n    pass\n",
    )

    assert linha_do_simbolo(arquivo_py, "minha_funcao") == 1
    assert linha_do_simbolo(arquivo_py, "MinhaClasse") == 5


def test_linha_do_simbolo_rejeita_simbolo_inexistente(tmp_path):
    arquivo_py = escrever(tmp_path / "modulo.py", "x = 1\n")

    with pytest.raises(ErroDocumentacao):
        linha_do_simbolo(arquivo_py, "NaoExiste")


def test_linha_do_simbolo_encontra_constante_anotada(tmp_path):
    arquivo_py = escrever(
        tmp_path / "modulo.py",
        "LIMITE: int = 10\n\n\n_ADAPTADORES: dict[str, int] = {}\n",
    )

    assert linha_do_simbolo(arquivo_py, "LIMITE") == 1
    assert linha_do_simbolo(arquivo_py, "_ADAPTADORES") == 4


def test_erro_do_link_aceita_link_valido(tmp_path):
    escrever(tmp_path / "src" / "modulo.py", "class Alvo:\n    pass\n")
    arquivo_md = escrever(tmp_path / "docs" / "arquivo.md", "[Alvo](../src/modulo.py#Alvo)")
    link = next(links_em(arquivo_md))

    assert erro_do_link(link) is None


def test_erro_do_link_rejeita_arquivo_inexistente(tmp_path):
    arquivo_md = escrever(tmp_path / "docs" / "arquivo.md", "[Alvo](../src/nao_existe.py#Alvo)")
    link = next(links_em(arquivo_md))

    assert erro_do_link(link) is not None


def test_erro_do_link_rejeita_simbolo_inexistente(tmp_path):
    escrever(tmp_path / "src" / "modulo.py", "class Outro:\n    pass\n")
    arquivo_md = escrever(tmp_path / "docs" / "arquivo.md", "[Alvo](../src/modulo.py#Alvo)")
    link = next(links_em(arquivo_md))

    assert erro_do_link(link) is not None


def test_permalink_monta_url_com_repo_sha_caminho_e_linha(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.docs.RAIZ", tmp_path)
    arquivo_py = escrever(tmp_path / "src" / "modulo.py", "")

    url = permalink("dono/repo", "abc123", arquivo_py, 7)

    assert url == "https://github.com/dono/repo/blob/abc123/src/modulo.py#L7"


def test_substituir_por_permalinks_reescreve_o_arquivo_md(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.docs.RAIZ", tmp_path)
    escrever(tmp_path / "src" / "modulo.py", "class Alvo:\n    pass\n")
    arquivo_md = escrever(
        tmp_path / "docs" / "arquivo.md", "Veja [Alvo](../src/modulo.py#Alvo) aqui."
    )

    substituir_por_permalinks("dono/repo", "abc123")

    conteudo = arquivo_md.read_text(encoding="utf-8")
    assert conteudo == (
        "Veja [Alvo](https://github.com/dono/repo/blob/abc123/src/modulo.py#L1) aqui."
    )


def test_main_permalinks_com_link_quebrado_nao_lanca_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("scripts.docs.RAIZ", tmp_path)
    escrever(tmp_path / "src" / "modulo.py", "class Outro:\n    pass\n")
    escrever(tmp_path / "docs" / "arquivo.md", "[Alvo](../src/modulo.py#Alvo)")

    codigo = main(["permalinks", "--repo", "dono/repo", "--sha", "abc123"])

    assert codigo == 1
    assert "Alvo" in capsys.readouterr().err
