"""Interface de linha de comando."""

import argparse
import sys
from pathlib import Path

from .aquisicao import adicionar
from .cadastro import Cadastro, ErroCadastro, diretorio_padrao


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

    adicionar = comandos.add_parser("add", help="cadastra e clona um repositório")
    adicionar.add_argument("url")

    comandos.add_parser("list", help="lista os repositórios cadastrados")

    pesquisar = comandos.add_parser("search", help="pesquisa um padrão no corpus local")
    pesquisar.add_argument("padrao")
    pesquisar.add_argument("--algorithm", choices=("kmp", "naive"), default="kmp")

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


def main(argv=None) -> int:
    configurar_saida()
    argumentos = criar_parser().parse_args(argv)
    cadastro = Cadastro(argumentos.home or diretorio_padrao())
    try:
        if argumentos.comando == "add":
            return comando_add(cadastro, argumentos.url)
        if argumentos.comando == "list":
            return comando_list(cadastro)
        print(f"comando ainda não implementado: {argumentos.comando}", file=sys.stderr)
        return 2
    except ErroCadastro as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
