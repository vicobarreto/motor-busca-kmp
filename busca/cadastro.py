"""Cadastro persistente dos repositórios.

O cadastro é um arquivo JSON dentro do diretório de dados (``~/.busca-codigo`` ou o
valor de ``BUSCA_HOME``). A gravação é atômica: uma falha no meio da escrita preserva
a versão anterior.
"""

import json
import os
import string
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

_CARACTERES_VALIDOS = set(string.ascii_letters + string.digits + "-_.")


class ErroCadastro(Exception):
    """Erro esperado de uso do cadastro, apresentado ao usuário sem traceback."""


@dataclass(frozen=True)
class Repositorio:
    identificador: str  # proprietario/nome
    url: str
    diretorio: str  # relativo a <dados>/repos
    commit: str


def diretorio_padrao() -> Path:
    return Path(os.environ.get("BUSCA_HOME") or Path.home() / ".busca-codigo")


def interpretar_url(url: str):
    """Valida a URL de um repositório do GitHub e devolve (identificador, url canônica)."""
    partes = urlsplit(url.strip())
    if partes.scheme != "https" or partes.netloc.lower() not in ("github.com", "www.github.com"):
        raise ErroCadastro(f"URL inválida (esperado https://github.com/proprietario/nome): {url}")

    segmentos = partes.path.strip("/").split("/")
    if len(segmentos) != 2 or partes.query or partes.fragment:
        raise ErroCadastro(f"URL inválida (esperado https://github.com/proprietario/nome): {url}")

    proprietario, nome = segmentos
    nome = nome.removesuffix(".git")
    for segmento in (proprietario, nome):
        if segmento in ("", ".", "..") or not set(segmento) <= _CARACTERES_VALIDOS:
            raise ErroCadastro(f"proprietário ou nome inválido na URL: {url}")

    return f"{proprietario}/{nome}", f"https://github.com/{proprietario}/{nome}"


class Cadastro:
    def __init__(self, dados: Path):
        self.dados = Path(dados)
        self.arquivo = self.dados / "repositorios.json"
        self.repos = self.dados / "repos"

    def listar(self):
        if not self.arquivo.exists():
            return []
        try:
            conteudo = json.loads(self.arquivo.read_text(encoding="utf-8"))
            return [Repositorio(**item) for item in conteudo["repositorios"]]
        except (OSError, ValueError, KeyError, TypeError) as erro:
            raise ErroCadastro(f"não foi possível ler o cadastro {self.arquivo}: {erro}") from erro

    def obter(self, identificador: str):
        """Busca pelo identificador sem distinguir caixa, como faz o GitHub."""
        alvo = identificador.casefold()
        return next((r for r in self.listar() if r.identificador.casefold() == alvo), None)

    def registrar(self, repositorio: Repositorio):
        atuais = self.listar()
        atuais.append(repositorio)
        self.dados.mkdir(parents=True, exist_ok=True)
        descritor, temporario = tempfile.mkstemp(dir=self.dados, suffix=".tmp")
        try:
            with os.fdopen(descritor, "w", encoding="utf-8") as saida:
                json.dump({"repositorios": [asdict(r) for r in atuais]}, saida, indent=2)
            os.replace(temporario, self.arquivo)
        finally:
            if os.path.exists(temporario):
                os.remove(temporario)

    def caminho(self, repositorio: Repositorio) -> Path:
        return self.repos / repositorio.diretorio
