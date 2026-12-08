"""Inclusão de um repositório no corpus: clone seguido de registro."""

import tempfile
from pathlib import Path

from . import git
from .cadastro import Cadastro, ErroCadastro, Repositorio, interpretar_url


def adicionar(cadastro: Cadastro, url: str, clonar=git.clonar) -> Repositorio:
    """Clona em uma área temporária e só registra se tudo der certo.

    Em caso de falha, o cadastro e os clones existentes ficam como estavam.
    """
    identificador, url_canonica = interpretar_url(url)
    if cadastro.obter(identificador):
        raise ErroCadastro(f"repositório já cadastrado: {identificador}")

    cadastro.repos.mkdir(parents=True, exist_ok=True)
    nome_diretorio = identificador.replace("/", "__").lower()
    destino = cadastro.repos / nome_diretorio
    temporario = Path(tempfile.mkdtemp(prefix=".clonando-", dir=cadastro.repos))
    try:
        clonar(url_canonica, temporario / "clone")
        commit = git.commit_atual(temporario / "clone")
        # Sobra de uma execução interrompida: não consta no cadastro.
        git.remover_diretorio(destino)
        (temporario / "clone").rename(destino)
        repositorio = Repositorio(identificador, url_canonica, nome_diretorio, commit)
        cadastro.registrar(repositorio)
        return repositorio
    except (git.ErroGit, OSError) as erro:
        raise ErroCadastro(f"falha ao obter {url_canonica}: {erro}") from erro
    finally:
        git.remover_diretorio(temporario)
