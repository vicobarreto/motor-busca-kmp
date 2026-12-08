"""Interface de linha de comando."""

import argparse
import os
import sys
from pathlib import Path

from .algoritmos import ALGORITMOS
from .apresentacao import imprimir_arquivo, imprimir_resumo
from .aquisicao import adicionar
from .cadastro import Cadastro, ErroCadastro, diretorio_padrao
from .contrato import PadraoInvalido
from .corpus import arquivos_versionados
from .motor import pesquisar


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="busca",
        description="Busca literal em código-fonte de múltiplos repositórios do GitHub.",
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=None,
        help="diretório de dados (padrão: $BUSCA_HOME ou ~/.busca-codigo)",
    )
    comandos = parser.add_subparsers(dest="comando", required=True)

    inclusao = comandos.add_parser("add", help="cadastra e clona um repositório")
    inclusao.add_argument("url")

    comandos.add_parser("list", help="lista os repositórios cadastrados")

    busca = comandos.add_parser("search", help="pesquisa um padrão no corpus local")
    busca.add_argument("padrao")
    busca.add_argument("--algorithm", choices=tuple(ALGORITMOS), default="kmp")

    return parser


def configurar_saida():
    """Garante UTF-8 mesmo quando a saída é redirecionada no Windows."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")


def comando_add(cadastro: Cadastro, url: str) -> int:
    repositorio = adicionar(cadastro, url)
    print(f"Cadastrado: {repositorio.identificador} ({repositorio.commit[:12]})")
    return 0


def comando_list(cadastro: Cadastro) -> int:
    repositorios = cadastro.listar()
    if not repositorios:
        print("Nenhum repositório cadastrado.")
    for repositorio in repositorios:
        print(f"{repositorio.identificador}  {repositorio.commit[:12]}  {repositorio.url}")
    return 0


def comando_search(cadastro: Cadastro, padrao: str, nome_algoritmo: str) -> int:
    # Construído uma única vez por consulta: é aqui que o KMP calcula a tabela.
    algoritmo = ALGORITMOS[nome_algoritmo](padrao)
    repositorios = cadastro.listar()
    if not repositorios:
        print("Nenhum repositório cadastrado.", file=sys.stderr)
    corpus = (
        (r.identificador, arquivos_versionados(cadastro.caminho(r))) for r in repositorios
    )
    resumo = pesquisar(algoritmo, corpus, imprimir_arquivo)
    imprimir_resumo(resumo, algoritmo.nome)
    return 1 if any(r.erro for r in resumo.repositorios) else 0


def main(argv=None) -> int:
    configurar_saida()
    argumentos = criar_parser().parse_args(argv)
    cadastro = Cadastro(argumentos.home or diretorio_padrao())
    try:
        if argumentos.comando == "add":
            return comando_add(cadastro, argumentos.url)
        if argumentos.comando == "list":
            return comando_list(cadastro)
        return comando_search(cadastro, argumentos.padrao, argumentos.algorithm)
    except (ErroCadastro, PadraoInvalido) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    except BrokenPipeError:  # saída encadeada em um comando como `head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
