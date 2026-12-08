"""Seleção e leitura dos arquivos de um clone local (sem acesso à Internet)."""

import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from . import git

BINARIO = "binário"
NAO_UTF8 = "não é UTF-8"
ERRO_LEITURA = "erro de leitura"
LINK_SIMBOLICO = "link simbólico"

_MODOS_REGULARES = ("100644", "100755")
_MODO_LINK = "120000"


@dataclass(frozen=True)
class Arquivo:
    """Um arquivo do corpus: ``texto`` quando pesquisável, ``ignorado`` caso contrário."""

    caminho: str
    texto: Optional[str] = None
    ignorado: Optional[str] = None


def ler_arquivo(raiz: Path, caminho: str) -> Arquivo:
    completo = raiz / caminho
    try:
        if not stat.S_ISREG(completo.lstat().st_mode):
            return Arquivo(caminho, ignorado=LINK_SIMBOLICO)
        # Um diretório intermediário trocado por link não pode levar para fora do clone.
        if not completo.resolve().is_relative_to(raiz.resolve()):
            return Arquivo(caminho, ignorado=LINK_SIMBOLICO)
        dados = completo.read_bytes()
    except OSError:
        return Arquivo(caminho, ignorado=ERRO_LEITURA)

    if b"\0" in dados:
        return Arquivo(caminho, ignorado=BINARIO)
    try:
        # utf-8-sig descarta o BOM, que não faz parte da primeira coluna.
        return Arquivo(caminho, texto=dados.decode("utf-8-sig"))
    except UnicodeDecodeError:
        return Arquivo(caminho, ignorado=NAO_UTF8)


def arquivos_versionados(raiz: Path) -> Iterator[Arquivo]:
    """Arquivos regulares versionados, em ordem de caminho. A pasta .git nunca aparece."""
    # Sem esta verificação, o git procuraria um repositório nos diretórios acima.
    if not (raiz / ".git").is_dir():
        raise git.ErroGit(f"clone local ausente ou incompleto: {raiz}")
    for modo, caminho in git.listar_versionados(raiz):
        if modo == _MODO_LINK:
            yield Arquivo(caminho, ignorado=LINK_SIMBOLICO)
        elif modo in _MODOS_REGULARES:
            yield ler_arquivo(raiz, caminho)
        # modo 160000 (submódulo) não é um arquivo.
