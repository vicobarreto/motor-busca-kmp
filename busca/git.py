"""Execução de comandos Git. Nenhum código dos repositórios coletados é executado."""

import os
import shutil
import stat
import subprocess
from pathlib import Path

# autocrlf desligado: o mesmo commit produz o mesmo texto em qualquer sistema.
_CONFIGURACAO = [
    "-c", "core.autocrlf=false",
    "-c", "core.eol=lf",
    "-c", "core.longpaths=true",
    "-c", "core.symlinks=false",
    "-c", f"core.hooksPath={os.devnull}",
]


class ErroGit(Exception):
    pass


def _executar(*argumentos, em: Path = None) -> bytes:
    ambiente = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    try:
        processo = subprocess.run(
            ["git", *_CONFIGURACAO, *argumentos],
            cwd=em,
            env=ambiente,
            capture_output=True,
        )
    except OSError as erro:
        raise ErroGit(f"não foi possível executar o git: {erro}") from erro
    if processo.returncode != 0:
        raise ErroGit(processo.stderr.decode("utf-8", errors="replace").strip())
    return processo.stdout


def clonar(url: str, destino: Path):
    """Clone raso (profundidade 1) do branch padrão."""
    _executar("clone", "--depth", "1", "--no-tags", "--", url, str(destino))


def obter_commit(url: str, commit: str, destino: Path):
    """Obtém exatamente um commit; usado para reconstruir o corpus dos experimentos."""
    destino.mkdir(parents=True)
    _executar("init", "--quiet", em=destino)
    _executar("fetch", "--depth", "1", "--no-tags", "--", url, commit, em=destino)
    _executar("checkout", "--quiet", "--detach", "FETCH_HEAD", em=destino)


def commit_atual(repositorio: Path) -> str:
    return _executar("rev-parse", "HEAD", em=repositorio).decode("ascii").strip()


def listar_versionados(repositorio: Path):
    """Pares (modo, caminho) dos itens versionados, via ``git ls-files``."""
    saida = _executar("ls-files", "--stage", "-z", em=repositorio)
    itens = []
    for registro in saida.split(b"\0"):
        if not registro:
            continue
        metadados, caminho = registro.split(b"\t", 1)
        modo = metadados.split(b" ", 1)[0].decode("ascii")
        itens.append((modo, os.fsdecode(caminho)))
    return itens


def remover_diretorio(caminho: Path):
    """Remove um clone; no Windows os objetos do Git são somente leitura."""

    def liberar(funcao, alvo, _):
        os.chmod(alvo, stat.S_IWRITE)
        funcao(alvo)

    if caminho.exists():
        shutil.rmtree(caminho, onerror=liberar)
